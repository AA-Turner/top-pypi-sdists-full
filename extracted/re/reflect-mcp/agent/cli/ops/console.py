# @scry.entry
# id: code.cli-ops-console~2ea99891
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:reflect-console"
#   - "reflect-console"
#   - "topic:cli"
#   - "cli"
#   - "topic:dashboard"
#   - "dashboard"
#   - "scope:reflect-mcp"
#   - "reflect-mcp"
# summary: >
#   Ops module for `reflect console` — manages the live reflect-dash web
#   dashboard. When the reflect-dash systemd unit is installed it delegates
#   to systemctl. Otherwise it manages the process directly (pid file at
#   agent/runtime/dash.pid, log at agent/runtime/logs/dash.log). Functions:
#   console_status, console_start, console_stop, console_restart, console_url.
#   XDG_RUNTIME_DIR is derived from the current uid (not hardcoded 1000).
#   console_url() returns public: None when no tunnel secret is configured —
#   no fallback public URL. Also: reflect-dash, reflect-dash-tunnel, systemd,
#   XDG_RUNTIME_DIR, dashboard service, console ops, start stop restart url
#   status, non-systemd, pid file, dash.pid, local mode, --no-login.
# rationale: >
#   Single shared ops layer keeps CLI and MCP behavior identical.
#   Non-systemd path lets reflect console start work after pip/uv install
#   on any machine (Linux or macOS) without a systemd service installed.
# applies: >
#   starting/stopping/restarting reflect-dash, checking dashboard status,
#   getting dashboard URLs, adding console CLI or MCP commands,
#   non-systemd environments, macOS installs
# seeded_questions:
#   - "How do I restart the reflect web dashboard?"
#   - "reflect console ops start stop restart"
#   - "XDG_RUNTIME_DIR systemctl user reflect-dash"
#   - "reflect dashboard service management"
#   - "reflect console without systemd"
#   - "reflect-dash pid file"
#   - "reflect console start macOS"
# implements:
#   - design.reflect-console~6db668c7
# @scry.entry.end
"""Ops module for `reflect console` — web dashboard service management.

Shared by [agent/cli/main.py](/agent/cli/main.py) (CLI) and
[agent/mcp/server.py](/agent/mcp/server.py) (MCP).

When the ``reflect-dash`` systemd user unit is present, all operations
delegate to systemctl. When it is absent (e.g. a fresh ``pip install``
on macOS or on a Linux box without the service installed), operations
manage the ``reflect-dash`` process directly using a pid file at
``agent/runtime/dash.pid`` and a log at ``agent/runtime/logs/dash.log``.

XDG_RUNTIME_DIR is derived from the current uid (``os.getuid()``) so
the same code works for any user, not just uid 1000.
"""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace

from agent.lib.root import resolve_project_root

# ── Constants ─────────────────────────────────────────────────────────────────

_LIVE_UNIT = "reflect-dash"
_TUNNEL_UNIT = "reflect-dash-tunnel"
_LOCAL_URL = "http://127.0.0.1:8790"
_DEFAULT_HOST = "127.0.0.1"
_DEFAULT_PORT = 8790
_START_TIMEOUT = 10   # seconds to wait for port to accept connections
_STOP_TIMEOUT = 10    # seconds to wait for SIGTERM


# ── XDG / environment helpers ─────────────────────────────────────────────────


def _env_with_xdg() -> dict:
    """Return subprocess env with XDG_RUNTIME_DIR set if absent.

    Uses the current uid so this works for any user, not just uid 1000.
    """
    env = os.environ.copy()
    if not env.get("XDG_RUNTIME_DIR"):
        try:
            uid = os.getuid()
        except AttributeError:
            uid = 1000  # Windows fallback; systemd not available anyway
        env["XDG_RUNTIME_DIR"] = f"/run/user/{uid}"
    return env


# ── systemd helpers ───────────────────────────────────────────────────────────


def _systemd_unit_present(unit: str) -> bool:
    """Return True when systemctl exists and the user unit is installed."""
    try:
        r = subprocess.run(
            ["systemctl", "--user", "cat", unit],
            capture_output=True,
            timeout=10,
            env=_env_with_xdg(),
        )
        return r.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


def _run_systemctl(verb: str, units: list[str], timeout: int = 30) -> dict:
    """Run ``systemctl --user <verb> <units>``.

    Returns::

        {
            "ok": bool,
            "exit_code": int,
            "stdout": str,
            "stderr": str,
            "units": list[str],
            "verb": str,
        }
    """
    cmd = ["systemctl", "--user", verb] + units
    try:
        r = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_env_with_xdg(),
        )
        return {
            "ok": r.returncode == 0,
            "exit_code": r.returncode,
            "stdout": r.stdout.strip(),
            "stderr": r.stderr.strip(),
            "units": units,
            "verb": verb,
        }
    except subprocess.TimeoutExpired:
        return {
            "ok": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": f"timeout after {timeout}s",
            "units": units,
            "verb": verb,
        }
    except FileNotFoundError:
        return {
            "ok": False,
            "exit_code": -1,
            "stdout": "",
            "stderr": "systemctl not found",
            "units": units,
            "verb": verb,
        }


def _target_units(with_tunnel: bool) -> list[str]:
    units = [_LIVE_UNIT]
    if with_tunnel:
        units.append(_TUNNEL_UNIT)
    return units


# ── Process-managed (non-systemd) helpers ─────────────────────────────────────


def _pid_file() -> Path:
    return resolve_project_root() / "agent" / "runtime" / "dash.pid"


def _log_file() -> Path:
    return resolve_project_root() / "agent" / "runtime" / "logs" / "dash.log"


def _read_pid() -> int | None:
    """Read the pid from dash.pid. Return None if absent or stale."""
    p = _pid_file()
    try:
        pid = int(p.read_text().strip())
    except (OSError, ValueError):
        return None
    # Verify process exists
    try:
        os.kill(pid, 0)
        return pid
    except (ProcessLookupError, PermissionError):
        # Stale pid file — clean it up
        try:
            p.unlink()
        except OSError:
            pass
        return None


def _wait_for_port(host: str, port: int, timeout: float) -> bool:
    """Return True when the port accepts connections within timeout seconds."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with socket.create_connection((host, port), timeout=0.5):
                return True
        except (ConnectionRefusedError, OSError):
            time.sleep(0.3)
    return False


def _proc_start(
    host: str = _DEFAULT_HOST,
    port: int = _DEFAULT_PORT,
    no_login: bool = False,
    timeout: int = _START_TIMEOUT,
) -> dict:
    """Spawn reflect-dash as a detached process.

    Writes the pid to ``agent/runtime/dash.pid`` and stdout/stderr to
    ``agent/runtime/logs/dash.log``. Waits up to ``timeout`` seconds for
    the port to accept connections.
    """
    root = resolve_project_root()
    log_path = _log_file()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    pid_path = _pid_file()

    cmd = [
        "reflect-dash",
        "--host", host,
        "--port", str(port),
        "--root", str(root),
    ]
    if no_login:
        cmd.append("--no-login")

    with open(log_path, "ab") as log_fh:
        proc = subprocess.Popen(
            cmd,
            stdout=log_fh,
            stderr=log_fh,
            start_new_session=True,
        )

    pid_path.write_text(str(proc.pid))

    if _wait_for_port(host, port, float(timeout)):
        return {
            "ok": True,
            "exit_code": 0,
            "stdout": f"reflect-dash started (pid {proc.pid}) on http://{host}:{port}",
            "stderr": "",
            "units": [_LIVE_UNIT],
            "verb": "start",
        }
    else:
        return {
            "ok": False,
            "exit_code": 1,
            "stdout": "",
            "stderr": (
                f"reflect-dash (pid {proc.pid}) did not accept connections on "
                f"http://{host}:{port} within {timeout}s. "
                f"Check {log_path} for errors."
            ),
            "units": [_LIVE_UNIT],
            "verb": "start",
        }


def _proc_stop(timeout: int = _STOP_TIMEOUT) -> dict:
    """Stop the process-managed reflect-dash via SIGTERM."""
    pid = _read_pid()
    if pid is None:
        return {
            "ok": True,
            "exit_code": 3,
            "stdout": "reflect-dash is not running (no pid file or stale pid).",
            "stderr": "",
            "units": [_LIVE_UNIT],
            "verb": "stop",
        }
    try:
        os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        pid_path = _pid_file()
        try:
            pid_path.unlink()
        except OSError:
            pass
        return {
            "ok": True,
            "exit_code": 0,
            "stdout": f"reflect-dash (pid {pid}) already gone.",
            "stderr": "",
            "units": [_LIVE_UNIT],
            "verb": "stop",
        }
    # Wait for process to exit
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
            time.sleep(0.3)
        except ProcessLookupError:
            break
    pid_path = _pid_file()
    try:
        pid_path.unlink()
    except OSError:
        pass
    return {
        "ok": True,
        "exit_code": 0,
        "stdout": f"reflect-dash stopped (pid {pid}).",
        "stderr": "",
        "units": [_LIVE_UNIT],
        "verb": "stop",
    }


def _proc_status() -> dict:
    """Return status dict for the process-managed reflect-dash."""
    pid = _read_pid()
    if pid is not None:
        return {
            "ok": True,
            "exit_code": 0,
            "stdout": f"reflect-dash running (pid {pid}) at {_LOCAL_URL}",
            "stderr": "",
            "units": [_LIVE_UNIT],
            "verb": "status",
        }
    return {
        "ok": True,
        "exit_code": 3,
        "stdout": "reflect-dash is not running.",
        "stderr": "",
        "units": [_LIVE_UNIT],
        "verb": "status",
    }


# ── Core ops ──────────────────────────────────────────────────────────────────


def console_status(with_tunnel: bool = False, timeout: int = 30) -> dict:
    """Return status for reflect-dash (and optionally the tunnel unit).

    When the systemd unit is installed, delegates to systemctl.
    Otherwise reads the pid file.
    """
    if _systemd_unit_present(_LIVE_UNIT):
        return _run_systemctl("status", _target_units(with_tunnel), timeout=timeout)
    result = _proc_status()
    if with_tunnel and not _systemd_unit_present(_TUNNEL_UNIT):
        result = dict(result)
        result["stdout"] = (
            result.get("stdout", "")
            + f"\nNote: {_TUNNEL_UNIT} unit is not installed."
        )
    return result


def console_start(
    with_tunnel: bool = False,
    timeout: int = 30,
    host: str = _DEFAULT_HOST,
) -> dict:
    """Start reflect-dash (and optionally the tunnel).

    When the systemd unit is installed, delegates to systemctl.
    Otherwise spawns reflect-dash directly.

    ``host`` is used only for the non-systemd path. When ``host`` is the
    default ``127.0.0.1``, ``--no-login`` is passed automatically.
    """
    if with_tunnel and not _systemd_unit_present(_TUNNEL_UNIT):
        return {
            "ok": False,
            "exit_code": 1,
            "stdout": "",
            "stderr": (
                f"{_TUNNEL_UNIT} unit is not installed. "
                "Install the Cloudflare tunnel service before using --tunnel."
            ),
            "units": [_TUNNEL_UNIT],
            "verb": "start",
        }

    if _systemd_unit_present(_LIVE_UNIT):
        return _run_systemctl("start", _target_units(with_tunnel), timeout=timeout)

    no_login = (host == _DEFAULT_HOST)
    return _proc_start(host=host, no_login=no_login, timeout=timeout)


def console_stop(with_tunnel: bool = False, timeout: int = 30) -> dict:
    """Stop reflect-dash (and optionally the tunnel)."""
    if _systemd_unit_present(_LIVE_UNIT):
        result = _run_systemctl("stop", _target_units(with_tunnel), timeout=timeout)
    else:
        result = _proc_stop(timeout=timeout)
    if with_tunnel and not _systemd_unit_present(_TUNNEL_UNIT):
        result = dict(result)
        result["stdout"] = (
            (result.get("stdout") or "")
            + f"\nNote: {_TUNNEL_UNIT} unit is not installed — no tunnel to stop."
        )
    return result


def console_restart(
    with_tunnel: bool = False,
    timeout: int = 30,
    host: str = _DEFAULT_HOST,
) -> dict:
    """Restart reflect-dash (and optionally the tunnel)."""
    if with_tunnel and not _systemd_unit_present(_TUNNEL_UNIT):
        return {
            "ok": False,
            "exit_code": 1,
            "stdout": "",
            "stderr": (
                f"{_TUNNEL_UNIT} unit is not installed. "
                "Install the Cloudflare tunnel service before using --tunnel."
            ),
            "units": [_TUNNEL_UNIT],
            "verb": "restart",
        }

    if _systemd_unit_present(_LIVE_UNIT):
        return _run_systemctl("restart", _target_units(with_tunnel), timeout=timeout)

    # Non-systemd: stop then start
    _proc_stop(timeout=timeout)
    no_login = (host == _DEFAULT_HOST)
    return _proc_start(host=host, no_login=no_login, timeout=timeout)


def console_url() -> dict:
    """Return dashboard URLs.

    Returns::

        {
            "ok": True,
            "public": str | None,  # from agent/secrets/cloudflare.tunnel.url,
                                   # or None when the tunnel is not configured
            "local": str,          # http://127.0.0.1:8790
            "ssh": str | None,     # ssh tunnel one-liner (only when public != None)
        }
    """
    root = resolve_project_root()
    secret_path = root / "agent" / "secrets" / "cloudflare.tunnel.url"
    if secret_path.exists():
        public_url: str | None = secret_path.read_text(encoding="utf-8").strip() or None
    else:
        public_url = None
    return {
        "ok": True,
        "public": public_url,
        "local": _LOCAL_URL,
        "ssh": f"ssh -N -L 8790:localhost:8790 <devbox>" if public_url else None,
    }


# ── check login (live checks) ────────────────────────────────────────────────


def console_check_session(user: str | None = None, ttl: int | None = None) -> dict:
    """Issue a session cookie for the dashboard's check user.

    The one login a wake may hold on the running dashboard
    (agent/dashboard/check_login.py). Returns::

        {"ok": True, "user": str, "name": "rds", "value": str,
         "cookie": "rds=<value>", "expires_at": int, "url": str}

    or ``{"ok": False, "error": str}`` when the session is refused: any
    user but the check user, a lifetime over an hour, the check user not
    in users.yaml with `login`, or no session secret on this box.
    """
    from agent.dashboard import check_login

    try:
        s = check_login.issue(
            resolve_project_root(),
            user=user or check_login.CHECK_EMAIL,
            ttl_s=check_login.MAX_TTL_S if ttl is None else ttl,
        )
    except check_login.CheckLoginRefused as exc:
        return {"ok": False, "error": str(exc)}
    return {"ok": True, "user": s.user, "name": s.name, "value": s.value,
            "cookie": s.cookie, "expires_at": s.expires_at, "url": _LOCAL_URL}


def console_check_reset() -> dict:
    """Remove everything the dashboard stores under the check user."""
    from agent.dashboard import check_login

    removed = check_login.reset_state(resolve_project_root())
    return {"ok": True, "user": check_login.CHECK_EMAIL, "removed": removed}


# ── CLI cmd_ wrappers ─────────────────────────────────────────────────────────


def _print_service_result(result: dict, *, verb: str) -> None:
    """Format a service op result for the terminal."""
    import sys

    if result["ok"]:
        units_str = " + ".join(result.get("units", []))
        print(f"{verb}: {units_str}")
        if result.get("stdout"):
            print(result["stdout"])
    else:
        units_str = " + ".join(result.get("units", []))
        print(
            f"FAILED ({verb}: {units_str}, exit {result['exit_code']})",
            file=sys.stderr,
        )
        if result.get("stderr"):
            print(result["stderr"], file=sys.stderr)
        if result.get("stdout"):
            print(result["stdout"])
        sys.exit(1)


def cmd_console_status(args: SimpleNamespace) -> None:
    import json

    result = console_status(with_tunnel=args.with_tunnel, timeout=args.timeout)
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    # For status the stdout IS the useful output regardless of exit code.
    if result.get("stdout"):
        print(result["stdout"])
    if result.get("stderr"):
        import sys
        print(result["stderr"], file=sys.stderr)


def cmd_console_start(args: SimpleNamespace) -> None:
    import json

    host = getattr(args, "host", _DEFAULT_HOST)
    result = console_start(
        with_tunnel=args.with_tunnel,
        timeout=args.timeout,
        host=host,
    )
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    _print_service_result(result, verb="start")


def cmd_console_stop(args: SimpleNamespace) -> None:
    import json

    result = console_stop(with_tunnel=args.with_tunnel, timeout=args.timeout)
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    _print_service_result(result, verb="stop")


def cmd_console_restart(args: SimpleNamespace) -> None:
    import json

    host = getattr(args, "host", _DEFAULT_HOST)
    result = console_restart(
        with_tunnel=args.with_tunnel,
        timeout=args.timeout,
        host=host,
    )
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    _print_service_result(result, verb="restart")


def cmd_console_url(args: SimpleNamespace) -> None:
    import json

    result = console_url()
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    print("Live dashboard")
    print(f"  Public :  {result['public'] or 'none (no tunnel configured)'}")
    print(f"  Local  :  {result['local']}")
    if result.get("ssh"):
        print(f"  SSH    :  {result['ssh']}")


def cmd_console_check_session(args: SimpleNamespace) -> None:
    import json
    import sys

    result = console_check_session(user=getattr(args, "user", None),
                                   ttl=getattr(args, "ttl", None))
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
    elif result["ok"]:
        # The cookie alone on stdout, so `curl -b "$(...)"` works.
        print(result["cookie"])
    else:
        print(f"refused: {result['error']}", file=sys.stderr)
    if not result["ok"]:
        sys.exit(2)


def cmd_console_check_reset(args: SimpleNamespace) -> None:
    import json

    result = console_check_reset()
    if getattr(args, "output", "human") == "json":
        print(json.dumps(result, indent=2))
        return
    held = [k for k, v in result["removed"].items() if v]
    if held:
        print(f"removed {result['user']} from: {', '.join(held)}")
    else:
        print(f"nothing stored for {result['user']}")
