from __future__ import annotations

import asyncio
import contextlib
import json
import os
import shutil
import signal
import socket
from pathlib import Path
from typing import Any, Mapping, Optional

import json5

from agent_server.types import harness as HarnessType
from agent_server.types.errors import HarnessError, HarnessTransportError


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def resolve_executable(config: HarnessType.HarnessConfig, default: str) -> str:
    raw = config.executor or default
    if os.path.sep in raw:
        path = Path(raw).expanduser().resolve()
        if not path.is_file():
            raise HarnessError("Harness executable does not exist: %s" % path)
        return str(path)
    resolved = shutil.which(raw)
    if resolved is None:
        raise HarnessError("Harness executable was not found: %s" % raw)
    return resolved


def merge_environment(*overlays: Mapping[str, str]) -> dict[str, str]:
    """Merge environment overlays onto the current process environment.

    Overlays are applied from left to right, so later mappings take precedence.
    """
    env = dict(os.environ)
    for overlay in overlays:
        env.update(overlay)
    return env


def deep_merge(base: dict[str, Any], overlay: Mapping[str, Any]) -> dict[str, Any]:
    result = dict(base)
    for key, value in overlay.items():
        if isinstance(value, Mapping) and isinstance(result.get(key), Mapping):
            result[key] = deep_merge(dict(result[key]), value)
        else:
            result[key] = value
    return result


def read_settings(path: Path) -> dict[str, Any]:
    try:
        value = json5.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise HarnessError("Cannot read Harness settings file %s: %s" % (path, exc)) from exc
    if not isinstance(value, dict):
        raise HarnessError("Harness settings file must contain an object: %s" % path)
    return value


def write_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def materialize_skills(config: HarnessType.HarnessConfig, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    for root in config.skills:
        candidates = [root] if (root / "SKILL.md").is_file() else []
        if root.is_dir() and not candidates:
            candidates = sorted(
                child for child in root.iterdir() if child.is_dir() and (child / "SKILL.md").is_file()
            )
        for source in candidates:
            if source.name in seen:
                continue
            seen.add(source.name)
            target = destination / source.name
            if target.exists():
                continue
            shutil.copytree(source, target)


class HarnessServiceProcess:
    """Own the local service subprocess started by a Harness adapter.

    Claweval uses this helper because its native integration runs as a long-lived
    local HTTP service.  The adapter creates one
    instance during construction, starts the service during ``initialize()``,
    checks ``process`` while waiting for HTTP readiness, and calls ``terminate()``
    from ``close()``.

    Keeping this ownership in a dedicated object makes process and log cleanup a
    single lifecycle operation.  ``spawn()`` starts a new process group and owns
    the stdout/stderr file handles; ``terminate()`` stops that group, escalates
    from SIGTERM to SIGKILL when necessary, and closes the handles.  For example,
    it owns the Claweval HTTP server process launched for one Harness instance.

    This object only manages the operating-system service process and its log
    streams.  It does not own the Harness HTTP client, backend Session, Turn task,
    readiness policy, configuration files, or Agent Server state.  The adapter
    remains responsible for coordinating those resources and for deciding when
    the service should start or stop.
    """

    def __init__(self) -> None:
        self.process: Optional[asyncio.subprocess.Process] = None
        self.stdout_handle = None
        self.stderr_handle = None

    async def spawn(
        self,
        command: list[str],
        *,
        cwd: Path,
        env: Mapping[str, str],
        stdout_path: Path,
        stderr_path: Path,
    ) -> None:
        stdout_path.parent.mkdir(parents=True, exist_ok=True)
        stderr_path.parent.mkdir(parents=True, exist_ok=True)
        self.stdout_handle = stdout_path.open("ab")
        self.stderr_handle = stderr_path.open("ab")
        try:
            self.process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(cwd),
                env=dict(env),
                stdout=self.stdout_handle,
                stderr=self.stderr_handle,
                start_new_session=True,
            )
        except OSError as exc:
            self._close_logs()
            raise HarnessTransportError("Cannot start Harness: %s" % exc) from exc

    async def terminate(self, timeout: float = 5.0) -> bool:
        process = self.process
        if process is None:
            self._close_logs()
            return True
        if process.returncode is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGTERM)
            try:
                await asyncio.wait_for(process.wait(), timeout)
            except asyncio.TimeoutError:
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                await process.wait()
        self.process = None
        self._close_logs()
        return True

    def _close_logs(self) -> None:
        for name in ("stdout_handle", "stderr_handle"):
            handle = getattr(self, name)
            if handle is not None:
                with contextlib.suppress(Exception):
                    handle.close()
                setattr(self, name, None)


def _write_cli_log(stream, chunk, artifacts):
    try:
        stream.write(chunk)
        stream.flush()
        return stream
    except OSError as exc:
        artifacts.fail(exc)
        stream.close()
        return None


async def _write_cli_input(process, input_bytes):
    if input_bytes is None:
        return
    try:
        process.stdin.write(input_bytes)
        await process.stdin.drain()
    except (BrokenPipeError, ConnectionResetError):
        pass
    finally:
        process.stdin.close()


async def capture_cli_output(process, artifacts, *, turn_id, command, cwd, input_bytes=None, stdout_file=None):
    """Drain CLI pipes into run logs and return short diagnostic tails."""
    offsets, complete = {}, {}
    # The collector outlives a cancelled waiter. Own a descriptor until its final drain.
    output = os.fdopen(os.dup(stdout_file.fileno()), "wb") if stdout_file is not None else None
    capture_error = None

    async def pump(reader, name):
        nonlocal capture_error
        tail, stream = bytearray(), None
        path = artifacts.root / "logs" / name if artifacts is not None else None
        start = path.stat().st_size if path is not None and path.exists() else 0
        offsets[name], complete[name] = {"start": start, "end": start}, True
        try:
            try:
                stream = path.open("ab") if path is not None else None
            except OSError as exc:
                complete[name] = False
                artifacts.fail(exc)
            while chunk := await reader.read(64 * 1024):
                if name == "agent.stdout.log" and output is not None and capture_error is None:
                    try:
                        output.write(chunk)
                        output.flush()
                    except OSError as exc:
                        capture_error = exc
                tail.extend(chunk)
                # Error previews use 4,000 characters. Retain one extra UTF-8
                # character (up to four bytes each) to detect truncation.
                del tail[:-(4001 * 4)]
                if stream is not None:
                    stream = _write_cli_log(stream, chunk, artifacts)
                    complete[name] = stream is not None
                    offsets[name]["end"] += len(chunk) if stream is not None else 0
        finally:
            if stream is not None:
                stream.close()
        return bytes(tail)

    async def collect():
        nonlocal capture_error
        stdout = asyncio.create_task(pump(process.stdout, "agent.stdout.log"))
        stderr = asyncio.create_task(pump(process.stderr, "agent.stderr.log"))
        try:
            await _write_cli_input(process, input_bytes)
            await process.wait()
            result = await asyncio.gather(stdout, stderr)
            if artifacts is not None:
                artifacts.event("agent_process_finished", turn_id=turn_id, pid=process.pid,
                                exit_code=process.returncode, offsets=offsets, complete=complete)
            return tuple(result)
        finally:
            await asyncio.gather(stdout, stderr, return_exceptions=True)
            if output is not None:
                try:
                    output.close()
                except OSError as exc:
                    capture_error = capture_error or exc
            if capture_error is not None:
                raise capture_error

    if artifacts is not None:
        artifacts.event("agent_process_started", turn_id=turn_id, pid=process.pid, command=command, cwd=str(cwd))
    # Cancellation belongs to Harness.stop; readers keep draining until that owner
    # terminates the process, including the final stderr emitted during shutdown.
    owner = asyncio.create_task(collect())
    return await asyncio.shield(owner)
