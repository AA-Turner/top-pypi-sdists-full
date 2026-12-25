"""The loop that runs on a machine: say hello, poll the hub, do the work.

Started by ``agntspace machine run`` (in the foreground) or by the per-user
autostart entry ``agntspace machine install-service`` writes. Every call goes
machine → hub over HTTP(S) with the machine's token; the machine never listens
on a port.

Each poll carries the heartbeat (CPU, memory, GPUs, the runners and their state) and
waits up to the hub's poll window for work. A job is one of the hub's closed
kinds; anything else is refused and reported as failed.

``command`` jobs: one argv list, no shell, run in the machine's work folder,
output streamed back about once a second, stopped on cancel or timeout.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agntspace.agent_runs.machine import MachineProbe
from agntspace.infra.process_flags import no_window_kwargs
from agntspace.machines.runners import RunnerError, RunnerSupervisor

log = logging.getLogger(__name__)

_FLUSH_SECONDS = 1.0
_FLUSH_BYTES = 8192
_BACKOFF = (2, 5, 15, 30, 60)  # arch:deterministic — reconnect back-off while the hub is unreachable
_WSL_REFRESH_S = 300  # arch:deterministic — how often the WSL distribution list is re-read
_SCRUB = ("AGNTSPACE_MASTER_KEY", "AGNTSPACE_MASTER_KEY_FILE", "GITHUB_TOKEN", "GH_TOKEN")  # arch:deterministic — secrets a command must not inherit


class HubRefused(RuntimeError):
    """The hub answered 401/403: this machine's token is no longer valid."""


class InsecureHub(ValueError):
    """The hub is on another computer and not reached over HTTPS."""


def check_hub_transport(hub_url: str) -> None:
    """A machine runs what its hub's answers tell it to, so those answers must
    come from the hub: over the network that means HTTPS (the hub's CA pinned
    when pairing supplied it). Plain HTTP is accepted only to the machine's own
    computer (loopback), where nothing is on the path. Without this, anyone on
    the network path could answer a poll with a job of their own and run it as
    this user (Vercel security review, PR #188)."""
    from urllib.parse import urlsplit  # noqa: PLC0415

    from agntspace.infra.bind import is_loopback_host  # noqa: PLC0415

    parts = urlsplit(hub_url)
    if parts.scheme == "https":
        return
    if parts.scheme == "http" and is_loopback_host(parts.hostname or ""):
        return
    raise InsecureHub(
        f"{hub_url} is not HTTPS. A machine only takes jobs from a hub on another computer over HTTPS: "
        "on the hub, set up HTTPS for other devices (Settings → Security → Remote access → HTTPS names, "
        "or `agntspace tls` there) and create a new join code."
    )


class MachineAgent:
    def __init__(
        self,
        *,
        hub_url: str,
        token: str,
        info: dict[str, Any],
        work_dir: Path,
        runners_dir: Path,
        ca_pem: str = "",
        client_factory: Callable[[], Any] | None = None,
        supervisor: RunnerSupervisor | None = None,
        still_joined: Callable[[], bool] | None = None,
        over_channel: bool = False,
    ) -> None:
        # Over a channel (machines/channel.py) the hub opened a TLS connection
        # pinned to the certificate exchanged at pairing, so the hub's URL is a
        # label, not where the calls go.
        if not over_channel:
            check_hub_transport(hub_url)
        # Leaving clears this computer's state; the agent then stops instead of
        # polling a hub it no longer belongs to (an uninstalled autostart entry
        # does not stop the process it already started).
        self._still_joined = still_joined
        self.hub = hub_url.rstrip("/")
        self.token = token
        self.info = info
        self.work_dir = work_dir
        self.supervisor = supervisor or RunnerSupervisor(runners_dir)
        self._ca_pem = ca_pem
        self._client_factory = client_factory or self._default_client
        self._probe = MachineProbe()
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._procs: dict[str, asyncio.subprocess.Process] = {}
        self._cancelled: set[str] = set()
        self._config: dict[str, Any] = {"command_timeout_seconds": 1800, "output_max_bytes": 262144}
        self._inference: dict[str, Any] = {}
        self._wsl: dict[str, Any] = {}
        self._wsl_read_at = 0.0
        self.machine: dict[str, Any] = {}
        self._stop = asyncio.Event()

    # ── HTTP ────────────────────────────────────────────────────────
    def _default_client(self) -> Any:
        import httpx  # noqa: PLC0415

        verify: Any = True
        if self._ca_pem:
            from agntspace.security.pairing_client import ssl_context_for_ca  # noqa: PLC0415

            verify = ssl_context_for_ca(self._ca_pem)
        return httpx.AsyncClient(verify=verify, timeout=httpx.Timeout(90.0, connect=15.0))

    async def _post(self, client: Any, path: str, body: dict[str, Any]) -> dict[str, Any]:
        resp = await client.post(f"{self.hub}/api/machine-agent/{path}", json=body, headers={"Authorization": f"Bearer {self.token}"})
        if resp.status_code in (401, 403):
            raise HubRefused(_detail(resp))
        if resp.status_code >= 400:
            raise RuntimeError(f"hub answered {resp.status_code}: {_detail(resp)}")
        return resp.json() if resp.content else {}

    # ── the loop ────────────────────────────────────────────────────
    def heartbeat(self, sample: dict[str, Any] | None = None) -> dict[str, Any]:
        """``sample`` is a probe reading taken off the event loop (the GPU
        driver's first start takes a second or more); without one the probe
        is read here."""
        if sample is None:
            sample = self._probe.sample()
        used, total = sample.get("memory_used_mb"), sample.get("memory_total_mb")
        return {
            "cpu_percent": sample.get("cpu_percent"),
            "memory_used": int(used * 1024 * 1024) if used is not None else None,
            "memory_total": int(total * 1024 * 1024) if total is not None else None,
            "cpu_count": os.cpu_count(),
            "gpus": sample.get("gpus") or [],
            "form": sample.get("form") or "",
            "runners": self.supervisor.status(),
            "running_jobs": sorted(self._tasks),
            "inference": self._inference,
            "wsl": self._wsl,
        }

    async def _refresh_wsl(self) -> None:
        """Which WSL distributions could hold a Linux runner (Windows only),
        re-read every few minutes: listing them starts no distribution."""
        now = time.monotonic()
        if self._wsl_read_at and now - self._wsl_read_at < _WSL_REFRESH_S:
            return
        self._wsl_read_at = now
        from agntspace.machines.local import wsl_distros  # noqa: PLC0415

        try:
            self._wsl = await asyncio.to_thread(wsl_distros)
        except Exception:  # noqa: BLE001 — a failed read keeps the last one
            log.debug("machine agent: could not list WSL distributions", exc_info=True)

    async def hello(self, client: Any) -> dict[str, Any]:
        self.machine = (await self._post(client, "hello", {"info": self.info})).get("machine", {})
        return self.machine

    async def poll_once(self, client: Any, *, wait: float | None = None) -> dict[str, Any]:
        await self._refresh_inference()
        await self._refresh_wsl()
        sample = await asyncio.to_thread(self._probe.sample)
        body: dict[str, Any] = {"heartbeat": self.heartbeat(sample)}
        if wait is not None:
            body["wait"] = wait
        answer = await self._post(client, "poll", body)
        self._config.update({k: v for k, v in (answer.get("config") or {}).items() if isinstance(v, int)})
        for job_id in answer.get("cancel") or []:
            await self._cancel(job_id)
        for job in answer.get("jobs") or []:
            if job.get("id") and job["id"] not in self._tasks:
                self._tasks[job["id"]] = asyncio.create_task(self._run_job(client, job))
        await self.supervisor.tick()
        return answer

    async def run_forever(self) -> None:
        attempt = 0
        async with self._client_factory() as client:
            while not self._stop.is_set():
                if self._still_joined is not None and not self._still_joined():
                    log.info("machine agent: this computer left its hub; stopping")
                    break
                try:
                    if not self.machine:
                        await self.hello(client)
                        log.info("machine agent: connected to %s as %s", self.hub, self.machine.get("name"))
                    await self.poll_once(client)
                    attempt = 0
                except HubRefused:
                    raise
                except Exception as exc:  # noqa: BLE001 — the hub may be asleep or restarting; keep trying
                    delay = _BACKOFF[min(attempt, len(_BACKOFF) - 1)]
                    attempt += 1
                    log.warning("machine agent: hub unreachable (%s); retrying in %ss", exc, delay)
                    self.machine = {} if attempt > 3 else self.machine
                    with contextlib.suppress(TimeoutError):
                        await asyncio.wait_for(self._stop.wait(), timeout=delay)
        await self.shutdown()

    def stop(self) -> None:
        self._stop.set()

    async def shutdown(self) -> None:
        for job_id in list(self._tasks):
            await self._cancel(job_id)
        await self.supervisor.stop_all()

    # ── jobs ────────────────────────────────────────────────────────
    async def _run_job(self, client: Any, job: dict[str, Any]) -> None:
        job_id, kind, payload = job["id"], job.get("kind"), job.get("payload") or {}
        try:
            if kind == "command":
                await self._run_command(client, job_id, payload)
            elif kind == "inference":
                await self._run_inference(client, job_id, payload)
            elif kind in ("runner_install", "runner_remove"):
                await self._run_runner_job(client, job_id, kind, payload)
            else:
                await self._finish(client, job_id, "failed", error=f"this machine does not run {kind!r} jobs")
        except HubRefused:
            self.stop()
        except Exception as exc:  # noqa: BLE001 — a job's failure is reported, never fatal to the agent
            log.exception("machine job %s failed", job_id)
            with contextlib.suppress(Exception):
                await self._finish(client, job_id, "failed", error=str(exc)[:500])
        finally:
            self._tasks.pop(job_id, None)
            self._procs.pop(job_id, None)
            self._cancelled.discard(job_id)

    async def _refresh_inference(self) -> None:
        """Observe only an Ollama endpoint on this machine's loopback."""
        from datetime import UTC, datetime  # noqa: PLC0415

        observed_at = datetime.now(UTC).isoformat()
        try:
            import httpx  # noqa: PLC0415

            async with httpx.AsyncClient(timeout=2.0, trust_env=False) as local:
                response = await local.get("http://127.0.0.1:11434/api/tags")
                response.raise_for_status()
                rows = response.json().get("models") or []
            models = sorted({str(row.get("name") or "").strip() for row in rows if isinstance(row, dict) and row.get("name")})[:100]
            self._inference = {
                "schema_version": 1,
                "provider": "ollama",
                "endpoint": "127.0.0.1:11434",
                "models": models,
                "observed_at": observed_at,
                "error": "" if models else "no_models_installed",
            }
        except Exception:
            self._inference = {
                "schema_version": 1,
                "provider": "ollama",
                "endpoint": "127.0.0.1:11434",
                "models": [],
                "observed_at": observed_at,
                "error": "ollama_unavailable",
            }

    async def _run_inference(self, client: Any, job_id: str, payload: dict[str, Any]) -> None:
        """Run one bounded chat request against this machine's loopback Ollama."""
        model = str(payload.get("model") or "").strip()
        installed = set(self._inference.get("models") or [])
        if not model or model not in installed:
            await self._finish(client, job_id, "failed", error="the selected model is not installed on this inference node")
            return
        try:
            messages = json.loads(str(payload.get("messages_json") or "[]"))
            tools = json.loads(str(payload.get("tools_json") or "[]"))
        except ValueError:
            await self._finish(client, job_id, "failed", error="the inference payload was malformed")
            return
        if not isinstance(messages, list) or not messages or len(messages) > 200:
            await self._finish(client, job_id, "failed", error="the inference payload has no bounded message list")
            return
        request_body: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": float(payload.get("temperature", 0.7)),
                "num_predict": max(1, min(int(payload.get("max_tokens", 4096)), 32768)),
            },
        }
        if isinstance(tools, list) and tools:
            request_body["tools"] = tools[:200]
        response_schema = payload.get("response_schema_json")
        if response_schema:
            try:
                parsed_schema = json.loads(str(response_schema))
                if isinstance(parsed_schema, dict):
                    request_body["format"] = parsed_schema
            except ValueError:
                await self._finish(client, job_id, "failed", error="the response schema was malformed")
                return
        await self._post_output(client, job_id, "")
        try:
            import httpx  # noqa: PLC0415

            async with httpx.AsyncClient(timeout=300.0, trust_env=False) as local:
                response = await local.post("http://127.0.0.1:11434/api/chat", json=request_body)
                response.raise_for_status()
                body = response.json()
        except Exception as exc:
            await self._finish(client, job_id, "failed", error=f"local inference failed: {type(exc).__name__}")
            return
        message = body.get("message") if isinstance(body.get("message"), dict) else {}
        result = {
            "schema_version": 1,
            "model": str(body.get("model") or model),
            "content": str(message.get("content") or ""),
            "tool_calls": message.get("tool_calls") if isinstance(message.get("tool_calls"), list) else [],
            "input_tokens": int(body.get("prompt_eval_count") or 0),
            "output_tokens": int(body.get("eval_count") or 0),
            "stop_reason": str(body.get("done_reason") or "stop"),
        }
        await self._post_output(client, job_id, json.dumps(result, ensure_ascii=False, separators=(",", ":")))
        await self._finish(client, job_id, "succeeded", exit_code=0)

    async def _run_command(self, client: Any, job_id: str, payload: dict[str, Any]) -> None:
        argv = payload.get("argv")
        if not isinstance(argv, list) or not argv or not all(isinstance(a, str) for a in argv):
            await self._finish(client, job_id, "failed", error="a command job needs an argv list of strings")
            return
        exe = shutil.which(argv[0]) or argv[0]
        self.work_dir.mkdir(parents=True, exist_ok=True)
        env = {k: v for k, v in os.environ.items() if k not in _SCRUB}
        try:
            proc = await asyncio.create_subprocess_exec(
                exe, *argv[1:], cwd=str(self.work_dir), env=env, stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT, **no_window_kwargs(),
            )
        except OSError as exc:
            await self._post_output(client, job_id, f"Could not start {argv[0]}: {exc}\n")
            await self._finish(client, job_id, "failed", error=f"could not start {argv[0]}: {exc}")
            return
        self._procs[job_id] = proc
        await self._post_output(client, job_id, "")  # mark running
        timeout = float(self._config.get("command_timeout_seconds", 1800))
        timed_out = False
        try:
            await asyncio.wait_for(self._pump(client, job_id, proc), timeout=timeout)
        except TimeoutError:
            timed_out = True
            await self._kill(proc)
        code = await proc.wait()
        if job_id in self._cancelled:
            await self._finish(client, job_id, "cancelled", exit_code=code, error="stopped from the hub")
        elif timed_out:
            await self._finish(client, job_id, "failed", exit_code=code, error=f"stopped after the {int(timeout)} s time limit")
        else:
            await self._finish(client, job_id, "succeeded" if code == 0 else "failed", exit_code=code)

    async def _pump(self, client: Any, job_id: str, proc: asyncio.subprocess.Process) -> None:
        assert proc.stdout is not None
        buf = bytearray()
        last = time.monotonic()
        while True:
            try:
                chunk = await asyncio.wait_for(proc.stdout.read(4096), timeout=_FLUSH_SECONDS)
            except TimeoutError:
                chunk = None
            if chunk:
                buf.extend(chunk)
            ended = chunk == b""
            if buf and (ended or chunk is None or len(buf) >= _FLUSH_BYTES or time.monotonic() - last >= _FLUSH_SECONDS):
                answer = await self._post_output(client, job_id, buf.decode("utf-8", "replace"))
                buf.clear()
                last = time.monotonic()
                if answer.get("cancel"):
                    await self._cancel(job_id)
            if ended:  # flushed above: the tail of a short command is most of its output
                break

    async def _run_runner_job(self, client: Any, job_id: str, kind: str, payload: dict[str, Any]) -> None:
        async def log_line(line: str) -> None:
            await self._post_output(client, job_id, line + "\n")

        await self._post_output(client, job_id, "")
        try:
            if kind == "runner_install":
                await self.supervisor.install(
                    repo=str(payload.get("repo") or ""), token=str(payload.get("token") or ""), name=str(payload.get("name") or ""),
                    labels=[str(x) for x in payload.get("labels") or []], asset=payload.get("asset") or {}, log_line=log_line,
                    where=str(payload.get("where") or "native"), distro=str(payload.get("distro") or ""),
                )
            else:
                await self.supervisor.remove(name=str(payload.get("name") or ""), token=str(payload.get("token") or ""), log_line=log_line)
        except RunnerError as exc:
            await log_line(str(exc))
            await self._finish(client, job_id, "failed", error=str(exc)[:500])
            return
        await self._finish(client, job_id, "succeeded", exit_code=0)

    async def _post_output(self, client: Any, job_id: str, text: str) -> dict[str, Any]:
        return await self._post(client, f"jobs/{job_id}/output", {"output": text})

    async def _finish(self, client: Any, job_id: str, status: str, *, exit_code: int | None = None, error: str = "") -> None:
        await self._post(client, f"jobs/{job_id}/finish", {"status": status, "exit_code": exit_code, "error": error})

    async def _cancel(self, job_id: str) -> None:
        self._cancelled.add(job_id)
        proc = self._procs.get(job_id)
        if proc is not None and proc.returncode is None:
            await self._kill(proc)

    @staticmethod
    async def _kill(proc: asyncio.subprocess.Process) -> None:
        with contextlib.suppress(ProcessLookupError):
            proc.terminate()
        try:
            await asyncio.wait_for(proc.wait(), timeout=10)
        except TimeoutError:
            with contextlib.suppress(ProcessLookupError):
                proc.kill()


def _detail(resp: Any) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"])
    except ValueError:
        pass
    return str(getattr(resp, "text", "") or "")[:300]
