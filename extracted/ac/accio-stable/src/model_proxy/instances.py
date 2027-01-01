"""Private POSIX instance registry and authenticated local process control."""

from __future__ import annotations

import contextlib
import errno
import fcntl
import hashlib
import json
import os
import re
import select
import socket
import subprocess
import sys
import time
import tempfile
from pathlib import Path
from uuid import uuid4

from model_proxy.types.config import _display_upstream_url
from model_proxy.types.telemetry import new_instance_id, validate_instance_name


def private_directory(path: Path) -> Path:
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or path.stat().st_uid != os.getuid():
        raise ValueError("Model Proxy state directory must be privately owned.")
    path.chmod(0o700)
    return path


def state_home() -> Path:
    return private_directory(Path.home() / ".model-proxy")


def write_private(path: Path, value: dict) -> None:
    temporary = path.with_suffix(".new")
    descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        json.dump(value, output, allow_nan=False)
    temporary.replace(path)


@contextlib.contextmanager
def registry_lock(home: Path):
    descriptor = os.open(home / "registry.lock", os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def control(state: dict, action: str, *, timeout: float = 2) -> dict | None:
    """Never signal a PID from disk: prove ownership over an instance-secret socket."""
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
        client.settimeout(timeout)
        try:
            client.connect(state["socket"])
            client.sendall(json.dumps({"token": state["token"], "action": action}).encode() + b"\n")
            payload = b""
            while b"\n" not in payload and len(payload) < 65536:
                chunk = client.recv(4096)
                if not chunk:
                    raise ValueError("Instance control closed before proving ownership.")
                payload += chunk
            response = json.loads(payload)
        except OSError as exc:
            if exc.errno in {errno.ENOENT, errno.ECONNREFUSED}:
                return None
            raise ValueError("Unable to confirm instance ownership; state was retained.") from exc
        except (ValueError, KeyError) as exc:
            raise ValueError("Invalid instance ownership response; state was retained.") from exc
    if response.get("instance_id") != state.get("instance_id"):
        raise ValueError("Instance ownership mismatch; state was retained.")
    return response


def _state_path(home: Path, name: str) -> Path:
    return home / "instances" / f"{name}.json"


def read_states(home: Path):
    folder = private_directory(home / "instances")
    for path in sorted(folder.glob("*.json")):
        if path.is_symlink():
            raise ValueError("Unsafe instance state file.")
        try:
            yield path, json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise ValueError("Unable to read instance state.") from exc


def start_instance(config: dict, name: str | None) -> str:
    home = state_home()
    instance_id = new_instance_id(name or "proxy")
    name = name if name is not None else instance_id
    validate_instance_name(name)
    fingerprint = hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest()
    private_directory(home / "instances")
    private_directory(home / "run")
    with registry_lock(home):
        path = _state_path(home, name)
        if path.exists():
            if path.is_symlink():
                raise ValueError("Unsafe instance state file.")
            previous = json.loads(path.read_text(encoding="utf-8"))
            status = control(previous, "status")
            if status is not None:
                if status.get("status") != "running":
                    raise ValueError("Instance is stopping; retry after shutdown.")
                if previous["config_hash"] != fingerprint:
                    raise ValueError("A running instance has this name with different configuration.")
                _show_langfuse(config, previous, status)
                return previous["url"]
            path.unlink()
        state: dict = {"instance_name": name, "instance_id": instance_id, "config_hash": fingerprint,
                 "socket": str(home / "run" / f"{uuid4().hex}.sock"), "token": uuid4().hex,
                 "upstream": _display_upstream_url(config["url"])}
        url = _launch(config, state, home)
        state["url"] = url
        if config.get("langfuse"):
            status = control(state, "status") or {}
            state["langfuse_url"] = status.get("langfuse_url")
            _show_langfuse(config, state, status)
        try:
            write_private(path, state)
        except BaseException:
            response = control(state, "stop", timeout=12)
            if response is None or response.get("status") != "stopped":
                raise ValueError("Instance registration and rollback failed.") from None
            _wait_exit(state)
            raise
        return url


def _show_langfuse(config, state, status):
    if config.get("langfuse"):
        print(f"Instance: {state['instance_id']}", file=sys.stderr)
        print(f"Langfuse: {status.get('langfuse_url') or 'enabled (project link unavailable)'}", file=sys.stderr)
        if status.get("langfuse_error"):
            print(f"Langfuse export: {status['langfuse_error']}", file=sys.stderr)


def _launch(config: dict, state: dict, home: Path) -> str:
    error_log = tempfile.TemporaryFile()
    try:
        process = subprocess.Popen(
            [sys.executable, "-m", "model_proxy._daemon"], stdin=subprocess.PIPE,
            stdout=subprocess.PIPE, stderr=error_log, start_new_session=True)
    except BaseException:
        error_log.close()
        raise
    assert process.stdin is not None and process.stdout is not None
    try:
        process.stdin.write(json.dumps({"config": config, "state": state, "home": str(home)}).encode())
        process.stdin.close()
        if not select.select([process.stdout], [], [], 15)[0]:
            raise ValueError("Timed out waiting for Model Proxy readiness.")
        line = process.stdout.readline(4096).decode().strip()
        host = config.get("host", "127.0.0.1")
        connect_host = "127.0.0.1" if host == "0.0.0.0" else host
        if not re.fullmatch(r"http://" + re.escape(connect_host) + r":[0-9]+", line):
            error_log.seek(0)
            detail = error_log.read().decode("utf-8", errors="replace")
            raise ValueError("Model Proxy startup failed: " + detail)
        state["pid"] = process.pid
        return line
    except BaseException:
        process.terminate()
        try:
            process.wait(timeout=7)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=3)
        raise
    finally:
        process.stdout.close()
        error_log.close()


def list_instances() -> list[dict]:
    home = state_home()
    with registry_lock(home):
        rows = []
        for _, state in read_states(home):
            status = control(state, "status")
            rows.append({"name": state["instance_name"], "url": state["url"], "upstream": state["upstream"],
                         "status": status["status"] if status is not None else "stale",
                         "instance_id": state["instance_id"],
                         "langfuse_url": (status or state).get("langfuse_url"),
                         "langfuse_error": (status or {}).get("langfuse_error")})
        return rows


def _wait_exit(state):
    deadline = time.monotonic() + 3
    while time.monotonic() < deadline:
        try:
            exited, _ = os.waitpid(state["pid"], os.WNOHANG)
            if exited == state["pid"]:
                return
        except ChildProcessError:
            pass
        try:
            os.kill(state["pid"], 0)
        except ProcessLookupError:
            return
        # Linux containers may have a PID 1 that delays reaping an exited orphan.
        process_state = Path(f"/proc/{state['pid']}/stat")
        try:
            if process_state.read_text().rsplit(")", 1)[1].lstrip().startswith("Z"):
                return
        except (FileNotFoundError, ProcessLookupError):
            # Linux procfs can return ESRCH if the process exits after open().
            if sys.platform.startswith("linux"):
                return
        time.sleep(0.05)
    raise ValueError("Unable to confirm daemon exit; state was retained.")


def stop_instance(target: str) -> None:
    home = state_home()
    with registry_lock(home):
        matches = [(path, state) for path, state in read_states(home)
                   if target in {state.get("instance_name"), state.get("url")}]
        if len(matches) != 1:
            raise ValueError("Unknown Model Proxy instance.")
        path, state = matches[0]
        if control(state, "status") is None:
            path.unlink()
            raise ValueError("Instance is stale; no foreign process was signalled.")
        response = control(state, "stop", timeout=12)
        if response is None or response.get("status") != "stopped":
            raise ValueError("Unable to confirm instance shutdown.")
        _wait_exit(state)
        path.unlink(missing_ok=True)
