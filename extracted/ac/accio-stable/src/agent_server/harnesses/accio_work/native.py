"""Run a single Work Turn and own its loopback services and subprocesses."""

from __future__ import annotations

import argparse
import asyncio
import ctypes
import json
import math
import os
import signal
import sys
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from pathlib import Path
from tempfile import TemporaryFile
from typing import BinaryIO
from urllib.parse import urlsplit

import httpx
from packaging.specifiers import SpecifierSet
from packaging.version import InvalidVersion, Version

from model_proxy.diagnostics import format_traceback, sanitize

from agent_server.harnesses.accio_work.gateway import AccioWorkGateway
from agent_server.harnesses.accio_work.harness import AccioWorkHarness
from agent_server.harnesses.accio_work.session_history import restore_conversation
from agent_server.harnesses.accio_work.plugins import bind_plugins, install_plugins, local_plugins, verify_plugins
from agent_server.harnesses.accio_work.websocket import invoke_with_images
from agent_server.types.harness import ACCIO_WORK_START_DAEMON_TIMEOUT
from agent_server.utils.process import find_free_port, merge_environment
from agent_server.utils.replies import reply_events


@dataclass
class _DaemonStartup:
    timeout_seconds: float
    started: float = field(default_factory=time.monotonic)
    registry_seen_seconds: float | None = None
    first_health_seconds: float | None = None
    ready_seconds: float | None = None
    auth_status: str | None = None
    last_health_status: int | None = None
    last_transport_error: str | None = None

    def elapsed(self) -> float:
        return time.monotonic() - self.started

    def report(self, outcome: str, exit_code: int | None, failure: BaseException | None) -> None:
        # Only supervisor-owned facts: no registry credentials, response bodies or exception text.
        event = json.dumps({
            "event": "accio_work_daemon_startup", "outcome": outcome,
            "elapsed_seconds": self.elapsed(), "timeout_seconds": self.timeout_seconds,
            "registry_seen_seconds": self.registry_seen_seconds,
            "first_health_seconds": self.first_health_seconds, "ready_seconds": self.ready_seconds,
            "last_health_status": self.last_health_status, "last_transport_error": self.last_transport_error,
            "auth_status": self.auth_status, "exit_code": exit_code,
        })
        if failure is not None:
            failure.add_note(event)
        print(event, file=sys.stderr, flush=True)


async def _group_members(pgid: int) -> set[int]:
    if sys.platform == "linux":
        supervisor = os.getpid()
        members = set()
        for entry in Path("/proc").iterdir():
            if not entry.name.isdecimal():
                continue
            try:
                # comm may contain spaces or parentheses; pgrp follows state and ppid.
                fields = (entry / "stat").read_bytes().rsplit(b")", 1)[1].split()
            except (FileNotFoundError, ProcessLookupError):
                # A process can exit before stat is opened (ENOENT) or read (ESRCH).
                continue
            # Tools may start a new session. Once adopted they have our PPID.
            if int(fields[2]) == pgid or int(fields[1]) == supervisor:
                members.add(int(entry.name))
        return members - {supervisor}
    inspector = await asyncio.create_subprocess_exec(
        "ps", "-eo", "pid=,pgid=", stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    output, error = await inspector.communicate()
    if inspector.returncode:
        raise RuntimeError(f"Could not inspect Accio Work process group: {error.decode(errors='replace')}")
    return {int(pid) for pid, group in (line.split() for line in output.splitlines())
            if int(group) == pgid} - {os.getpid(), inspector.pid}


async def _drain_process_group(pgid: int) -> None:
    deadline = asyncio.get_running_loop().time() + 2
    terminated = set()
    while members := await _group_members(pgid):
        sig = signal.SIGTERM if asyncio.get_running_loop().time() < deadline else signal.SIGKILL
        for pid in members:
            # _child has waited for the asyncio children. We are now the only
            # waiter, so an unreaped child's PID cannot be reused.
            try:
                if os.waitpid(pid, os.WNOHANG)[0]:
                    terminated.discard(pid)
                    continue
            except ChildProcessError:
                # Linux subreapers can wait for adoption on a subsequent scan.
                if sys.platform == "linux":
                    continue
            try:
                if sys.platform != "linux" and os.getpgid(pid) != pgid:
                    continue
                if sig == signal.SIGKILL or pid not in terminated:
                    os.kill(pid, sig)
                    terminated.add(pid)
            except ProcessLookupError:
                pass
        await asyncio.sleep(0.05)


@asynccontextmanager
async def _owned_process_group():
    pgid = os.getpgrp()
    if pgid != os.getpid():
        raise RuntimeError("Accio Work supervisor must own its process group")
    if sys.platform == "linux":
        # Reap orphaned tool workers even when the container's PID 1 does not.
        if ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0) != 0:  # PR_SET_CHILD_SUBREAPER
            error = ctypes.get_errno()
            raise OSError(error, os.strerror(error))
    try:
        yield
    finally:
        await _finish_cleanup(_drain_process_group(pgid))


async def _finish_cleanup(cleanup) -> None:
    # Repeated stop signals must not abandon a child or race its asyncio watcher.
    failure = sys.exception()
    task = asyncio.create_task(cleanup)
    cancelled = False
    while True:
        try:
            await asyncio.shield(task)
            break
        except asyncio.CancelledError:
            if task.cancelled():
                raise
            cancelled = True
        except Exception as exc:
            if failure is not None:
                errors = getattr(failure, "_accio_work_cleanup_errors", [])
                errors.append(format_traceback(exc))
                setattr(failure, "_accio_work_cleanup_errors", errors)
                return
            raise
    if cancelled and failure is None:
        raise asyncio.CancelledError


@asynccontextmanager
async def _child(*command: str, env: dict[str, str], output: BinaryIO | None = None):
    start = asyncio.create_task(asyncio.create_subprocess_exec(
        *command,
        env=env,
        stdin=asyncio.subprocess.PIPE if output is not None else asyncio.subprocess.DEVNULL,
        stdout=output if output is not None else asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.DEVNULL,
    ))
    try:
        yield await asyncio.shield(start)
    finally:
        await _finish_cleanup(_stop_child(start))


async def _wait_for_child_exit(process: asyncio.subprocess.Process) -> None:
    # Process.wait()/communicate() may also wait for EOF from inherited pipes.
    # returncode is set by asyncio's watcher only after it has reaped this PID.
    while process.returncode is None:
        await asyncio.sleep(0.05)


async def _stop_child(start: asyncio.Task[asyncio.subprocess.Process]) -> None:
    # Cancellation can arrive before the launch task publishes its process handle.
    await asyncio.wait({start})
    if start.cancelled() or start.exception() is not None:
        return
    process = start.result()
    if process.returncode is None:
        try:
            process.terminate()
        except ProcessLookupError:
            pass
        try:
            await asyncio.wait_for(_wait_for_child_exit(process), timeout=2)
        except TimeoutError:
            try:
                process.kill()
            except ProcessLookupError:
                pass
            await _wait_for_child_exit(process)


async def _auth_status(client: httpx.AsyncClient) -> str:
    # app_ready also covers the interactive login screen. Only AW can confirm a failed login.
    try:
        response = await client.get("/auth/status")
        if not response.is_success:
            return "unavailable"
        status = response.json()
    except (httpx.RequestError, ValueError, RecursionError):
        return "unavailable"
    if not isinstance(status, dict) or type(status.get("authenticated")) is not bool:
        return "unavailable"
    if status["authenticated"]:
        return "authenticated"
    failure = status.get("loginFailure")
    if isinstance(failure, dict) and any(
        isinstance(failure.get(key), str) and failure[key].strip() for key in ("reason", "errorCode", "errorMessage")
    ):
        return "failed"
    return "unconfirmed"


async def _probe_daemon(client: httpx.AsyncClient, registry: Path, startup: _DaemonStartup) -> str:
    while True:
        await asyncio.sleep(0.1)
        if not registry.is_file():
            continue
        if startup.registry_seen_seconds is None:
            startup.registry_seen_seconds = startup.elapsed()
        try:
            health = await client.get("/health", timeout=3)
        except httpx.TransportError as exc:
            startup.last_transport_error = type(exc).__name__
            continue  # The loopback listener is not yet ready.
        startup.last_health_status = health.status_code
        if startup.first_health_seconds is None:
            startup.first_health_seconds = startup.elapsed()
        if health.is_success:
            info = health.json()
            if info.get("healthy") is True:
                _check_daemon_version(info.get("appVersion"))
                # During auth_ready HTTP health already succeeds but the WS route can still return 404.
                if info.get("bootPhase") and info["bootPhase"] != "app_ready":
                    continue
                client.auth = _daemon_auth(registry, str(client.base_url).rstrip("/"))
                startup.auth_status = await _auth_status(client)
                if startup.auth_status == "failed":
                    raise RuntimeError("Accio Work authentication failed: /auth/status reported loginFailure")
                startup.ready_seconds = startup.elapsed()
                return info["appVersion"]


async def _wait_for_daemon(
    process: asyncio.subprocess.Process, client: httpx.AsyncClient, registry: Path,
    start_daemon_timeout: float = ACCIO_WORK_START_DAEMON_TIMEOUT,
) -> str:
    startup = _DaemonStartup(start_daemon_timeout)
    deadline = asyncio.timeout(start_daemon_timeout)
    readiness = asyncio.create_task(_probe_daemon(client, registry, startup))
    exited = asyncio.create_task(process.wait())
    outcome, failure = "ready", None
    try:
        async with deadline:
            # Exit must interrupt even a pending health request, not wait for its probe timeout.
            done, _pending = await asyncio.wait({readiness, exited}, return_when=asyncio.FIRST_COMPLETED)
            if exited in done:
                raise RuntimeError(f"Accio Work daemon exited before becoming ready (code {process.returncode})")
            return await readiness
    except (Exception, asyncio.CancelledError) as exc:
        failure = exc
        outcome = ("timeout" if deadline.expired() else
                   "cancelled" if isinstance(exc, asyncio.CancelledError) else "failed")
        raise
    finally:
        startup.report(outcome, process.returncode, failure)
        await _finish_cleanup(_cancel_startup_tasks(readiness, exited))


async def _cancel_startup_tasks(*tasks: asyncio.Task) -> None:
    for task in tasks:
        task.cancel()
    await asyncio.gather(*tasks, return_exceptions=True)


def _check_daemon_version(app_version: object) -> None:
    requirement = AccioWorkHarness.harness_registration.version
    if requirement is None:
        return
    if not isinstance(app_version, str):
        raise RuntimeError("Accio Work daemon did not report a valid appVersion")
    try:
        actual = Version(app_version)
    except InvalidVersion as exc:
        raise RuntimeError("Accio Work daemon did not report a valid appVersion") from exc
    if not SpecifierSet(requirement).contains(actual, prereleases=True):
        raise RuntimeError(f"Accio Work daemon version {actual} does not satisfy {requirement}")


async def _create_agent(client: httpx.AsyncClient, model: str) -> str:
    response = await client.post("/agents", json={
        "name": "stable-work",
        "runtime": "local",
        "model": {"provider": "accio", "name": model},
        "toolPreset": "developer",
        "localMemoryIndex": False,
        "memoryWriterEnabled": False,
        "skillHarvestMode": "manual",
    })
    response.raise_for_status()
    agent_id = response.json()["data"]["id"]
    if not isinstance(agent_id, str) or not agent_id:
        raise ValueError("Accio Work daemon did not create an agent")
    return agent_id


def _completion(output: BinaryIO, agent_id: str, previous: str | None) -> tuple[str, list[dict]]:
    finished = False
    conversation = None
    events = list(reply_events(output, "Accio Work", error_type=ValueError))
    for event in events:
        event_type = event.get("type")
        if event_type in ("error", "timeout"):
            raise RuntimeError(f"Accio Work reported {event_type}: {str(event.get('message', ''))[:4000]}")
        if event.get("agentId", agent_id) != agent_id:
            continue
        native_id = event.get("conversationId")
        if event_type in ("start", "append", "finished") and isinstance(native_id, str) and native_id:
            if conversation is not None and native_id != conversation:
                raise ValueError("Accio Work reported multiple conversations")
            conversation = native_id
        if event_type == "finished":
            finished = True
            break
    if not finished or not conversation or (previous and previous != conversation):
        raise RuntimeError("Accio Work did not confirm completion of the requested conversation")
    return conversation, events


def _work_environment(home: Path, daemon_url: str, gateway: AccioWorkGateway) -> dict[str, str]:
    # The native CLI resolves its registry and conversation storage from its user home.
    return merge_environment({
        "HOME": str(home),
        "XDG_CONFIG_HOME": str(home / ".config"),
        "XDG_CACHE_HOME": str(home / ".cache"),
        "XDG_DATA_HOME": str(home / ".local" / "share"),
        "GATEWAY_HOST": "127.0.0.1",
        "GATEWAY_PORT": daemon_url.rsplit(":", 1)[1],
        "VITE_GATEWAY_PORT": daemon_url.rsplit(":", 1)[1],
        "ACCIO_LOCAL_GATEWAY_URL": daemon_url,
        "ACCIO_GATEWAY_URL": daemon_url,
        "PHOENIX_REMOTE_CLIENT_TYPE": "desktop",
        "PHOENIX_SKIP_UPDATE": "true",
        "PHOENIX_LOG_INCLUDE_USER_CONTENT": "false",
        "PHOENIX_LOG_INCLUDE_TOOL_DETAILS": "false",
        "PHOENIX_LOCAL_LLM_CONTENT_DEBUG": "false",
        "PHOENIX_SLS_ENABLED": "false",
        "GATEWAY_BASE_URL": gateway.url,
        "ACCIO_ACCESS_TOKEN": (os.environ.get("ACCIO_ACCESS_TOKEN", gateway.token)
                               if os.environ.get("GATEWAY_BASE_URL") is not None else gateway.token),
        "ACCIO_AUTH_STORAGE_MODE": "plaintext",
    })


async def _invoke_cli(
    executable: str, prompt: bytes, env: dict[str, str], agent_id: str, model: str, previous: str | None,
) -> tuple[str, list[dict]]:
    args = [
        executable, "--agent", agent_id, "--model", model,
        "--workspace", os.getcwd(), "--output-format", "stream-json",
        "--no-auto-restart",
    ]
    if previous:
        args.extend(("--resume", previous))
    # A tool worker may inherit stdout beyond CLI exit. An anonymous file keeps
    # the complete CLI output without requiring that worker to close a pipe first.
    with TemporaryFile() as output:
        async with _child(*args, "--print", env=env, output=output) as cli:
            await cli.communicate(prompt)
            if cli.returncode != 0:
                raise RuntimeError(f"Accio Work CLI exited with code {cli.returncode}")
        output.seek(0)
        return _completion(output, agent_id, previous)


def _save_state(path: Path, state: dict) -> None:
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(state), encoding="utf-8")
    pending.replace(path)


def _daemon_auth(registry: Path, daemon_url: str) -> httpx.BasicAuth | None:
    try:
        info = json.loads(registry.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError("Accio Work daemon registry must contain valid JSON") from exc
    if not isinstance(info, dict):
        raise RuntimeError("Accio Work daemon registry must contain a JSON object")
    if info.get("baseUrl") not in (daemon_url, daemon_url + "/"):
        raise RuntimeError("Accio Work daemon registry baseUrl must match its loopback address")
    if "gatewayToken" not in info:
        return None
    token = info["gatewayToken"]
    if not isinstance(token, str) or not token.strip():
        raise RuntimeError("Accio Work daemon registry gatewayToken must be a non-empty string")
    return httpx.BasicAuth("phoenix", token)


@asynccontextmanager
async def _daemon(
    executable: str, home: Path, gateway: AccioWorkGateway,
    start_daemon_timeout: float = ACCIO_WORK_START_DAEMON_TIMEOUT,
):
    port = find_free_port()
    daemon_url = f"http://127.0.0.1:{port}"
    registry = home / ".accio" / "cli" / f"running-instance-{port}.json"
    registry.unlink(missing_ok=True)
    env = _work_environment(home, daemon_url, gateway)
    try:
        # The parent initializer or Turn owns the complete business request budget.
        async with httpx.AsyncClient(base_url=daemon_url, timeout=httpx.Timeout(None, connect=5),
                                     trust_env=False, follow_redirects=False) as client:
            async with _child(executable, env=env) as daemon:
                version = await _wait_for_daemon(daemon, client, registry, start_daemon_timeout)
                yield client, env, version
    finally:
        registry.unlink(missing_ok=True)


async def _run_daemon(
    executable: str, packet: bytes, home: Path, gateway: AccioWorkGateway, args,
) -> tuple[dict, list[dict]]:
    state_file = home / "conversation.json"
    if args.prepare_plugins or args.load_trajectory:
        payload = json.loads(packet)
        plugins = local_plugins(payload if args.prepare_plugins else payload["plugins"])
        async with _daemon(executable, home, gateway, args.start_daemon_timeout) as (client, _, version):
            if not args.prepare_plugins and "version" in payload and payload["version"] != version:
                raise ValueError("Accio Work native history version mismatch")
            installed = await install_plugins(client, plugins) if plugins else {}
            agent_id = await _create_agent(client, gateway.cli_model)
            state = {"agent_id": agent_id}
            if installed:
                await bind_plugins(client, agent_id, installed)
                state["plugins"] = installed
            if not args.prepare_plugins:
                state["conversation_id"] = await restore_conversation(
                    client, agent_id, gateway.cli_model, payload["messages"], home,
                )
        return state, []

    state = json.loads(state_file.read_text()) if state_file.exists() else {}
    if args.require_resume and not all(isinstance(state.get(key), str) and state[key].strip()
                                       for key in ("agent_id", "conversation_id")):
        raise RuntimeError("Accio Work conversation state for the loaded trajectory is missing")
    async with _daemon(executable, home, gateway, args.start_daemon_timeout) as (client, env, version):
        agent_id = state.get("agent_id")
        if args.use_plugins:
            if not agent_id or not state.get("plugins"):
                raise RuntimeError("Accio Work Session plugin state is missing")
            await verify_plugins(client, agent_id, state["plugins"])
        agent_id = agent_id or await _create_agent(client, gateway.cli_model)
        gateway.agent_id = agent_id
        if args.attachments:
            state["conversation_id"], events = await invoke_with_images(
                client, packet, agent_id, gateway.cli_model, state.get("conversation_id"),
            )
        else:
            state["conversation_id"], events = await _invoke_cli(
                executable, packet, env, agent_id, gateway.cli_model, state.get("conversation_id"),
            )
        state["agent_id"] = agent_id
        state["version"] = version
    return state, events


async def _main(args, packet: bytes) -> None:
    home = Path(os.environ["ACCIO_WORK_HOME"]) / ("native-" + os.environ["ACCIO_WORK_SESSION_ID"])
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    proxy_url = None
    if not args.prepare_plugins and not args.load_trajectory:
        endpoint = urlsplit(os.environ["ACCIO_WORK_MODEL_PROXY_ENDPOINT"])
        proxy_url = f"{endpoint.scheme}://{endpoint.netloc}"
    gateway = AccioWorkGateway(
        proxy_url, os.environ["ACCIO_WORK_MODEL_ID"], business_url=os.environ.get("GATEWAY_BASE_URL"),
    )
    task = asyncio.current_task()
    assert task is not None
    # BaseHarness signals the whole group. Keep this supervisor alive to reap its children.
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
    try:
        # Spawn in BaseHarness's group for its hard-stop fallback. Drain any
        # adopted tools that left the group before the supervisor exits.
        async with _owned_process_group():
            try:
                await gateway.start()
                state, events = await _run_daemon(args.executable, packet, home, gateway, args)
            finally:
                await gateway.close()
        # A cancellation during cleanup must not publish a new conversation for the next Turn.
        _save_state(home / "conversation.json", state)
        # On failure the parent includes stdout in diagnostics and cannot mask the local gateway token.
        for event in events:
            print(json.dumps(event), flush=True)
    except (httpx.HTTPError, OSError, ValueError, KeyError, RuntimeError, asyncio.CancelledError) as exc:
        cleanup_errors = getattr(exc, "_accio_work_cleanup_errors", ())
        if isinstance(exc, asyncio.CancelledError) and not cleanup_errors:
            raise
        detail = format_traceback(exc)
        for error in cleanup_errors:
            detail += f"\nAccio Work cleanup failed:\n{error}"
        secrets = tuple(value for value in (gateway.token, os.environ.get("ACCIO_ACCESS_TOKEN")) if value)
        raise SystemExit(f"Accio Work runtime failed:\n{sanitize(detail, secrets)}") from None


def _start_daemon_timeout(value: str) -> float:
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise argparse.ArgumentTypeError("start-daemon-timeout must be finite positive seconds")
    return seconds


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("executable")
    parser.add_argument("--start-daemon-timeout", type=_start_daemon_timeout,
                        default=ACCIO_WORK_START_DAEMON_TIMEOUT)
    parser.add_argument("--attachments", action="store_true")
    parser.add_argument("--require-resume", action="store_true")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prepare-plugins", action="store_true")
    modes.add_argument("--load-trajectory", action="store_true")
    modes.add_argument("--use-plugins", action="store_true")
    try:
        asyncio.run(_main(parser.parse_args(), sys.stdin.buffer.read()))
    except asyncio.CancelledError:
        sys.exit(143)
    except (httpx.HTTPError, OSError, ValueError, KeyError, RuntimeError) as exc:
        # Native HTTP bodies and CLI output can contain prompts or the loopback token.
        detail = f": {exc}" if type(exc) is RuntimeError else ""
        sys.exit(f"Accio Work runtime failed ({type(exc).__name__}){detail}")
