"""reflect-mcp opt-out usage telemetry.

Design: agent/design/design.reflect-telemetry~381b987f.md
Decisions:
  Q1 — notice fires on first terminal run (not gated on reflect init)
  Q2 — reflecttech.ai/telemetry page copy is in this module's NOTICE
  Q3 — CF Worker lives under agent/projects/reflecttech.ai/telemetry/

Public surface
--------------
  is_enabled()                -> bool
  notice_shown()              -> bool
  show_notice_if_needed()          (terminal entry points only)
  capture_notice_for_mcp()   -> str | None  (MCP server: first call)
  record_command(entry_point)
  flush_pending_if_due()
  opt_out()
  opt_in()
  reset_install_id()
  get_status()                -> dict
"""
from __future__ import annotations

import json
import os
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# ── Constants ─────────────────────────────────────────────────────────────────

ENDPOINT = "https://telemetry.reflecttech.ai/v1/ping"
STATE_FILE = Path.home() / ".config" / "reflect" / "telemetry.json"
SEND_INTERVAL_SECS = 3600          # flush at most once per hour
MAX_PENDING_DAYS = 30              # drop counts older than this
TIMEOUT_SECS = 5                   # network timeout

NOTICE_TEXT = """\
reflect collects anonymous usage telemetry.

  What is collected:
    - A random install ID (not linked to your name or email)
    - reflect version, OS, Python version
    - Daily count of commands run per entry point

  What is NOT collected:
    - File paths or project names
    - Track names, wake content, or reports
    - Errors or stack traces
    - IP addresses (not stored server-side)

  To opt out, run:
    reflect telemetry off

  Or set DO_NOT_TRACK=1 or REFLECT_TELEMETRY=0 in your environment.

  Full details: https://reflecttech.ai/telemetry

Telemetry is now active. Run "reflect telemetry status" to review.\
"""


# ── Env-var check ─────────────────────────────────────────────────────────────

def _env_opt_out() -> bool:
    """Return True if any env var disables telemetry."""
    return (
        os.environ.get("DO_NOT_TRACK", "").strip() not in ("", "0")
        or os.environ.get("REFLECT_TELEMETRY", "1").strip() == "0"
    )


# ── State file I/O ────────────────────────────────────────────────────────────

def _load() -> dict[str, Any]:
    """Load state file; return defaults if absent or corrupt.

    Fills in any missing keys (e.g. from an older state file format).
    If install_id is null or absent, generates a new UUID and saves it.
    """
    defaults: dict[str, Any] = {
        "install_id": str(uuid.uuid4()),
        "enabled": True,
        "notice_shown_at": None,
        "last_sent_at": None,
        "pending": {},
    }
    try:
        if STATE_FILE.exists():
            with open(STATE_FILE) as f:
                data = json.load(f)
            if isinstance(data, dict):
                # Merge missing keys from defaults
                for k, v in defaults.items():
                    if k not in data or data[k] is None and k == "install_id":
                        data[k] = v if k != "install_id" else str(uuid.uuid4())
                return data
    except Exception:  # noqa: BLE001
        pass
    return defaults


def _save(state: dict[str, Any]) -> None:
    """Write state atomically."""
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = STATE_FILE.with_suffix(".tmp")
        with open(tmp, "w") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp, STATE_FILE)
    except Exception:  # noqa: BLE001
        pass  # telemetry must never raise


# ── Public API ────────────────────────────────────────────────────────────────

def is_enabled() -> bool:
    """True iff telemetry is on AND the disclosure notice has been shown."""
    if _env_opt_out():
        return False
    state = _load()
    if not state.get("enabled", True):
        return False
    if not state.get("notice_shown_at"):
        return False
    return True


def notice_shown() -> bool:
    """Has the disclosure notice been shown on this machine?"""
    return bool(_load().get("notice_shown_at"))


def show_notice_if_needed() -> None:
    """Print disclosure to stdout iff TTY and notice not yet shown.

    Sets notice_shown_at in state file.
    MUST NOT be called from reflect-manage (MCP stdio) or reflect-wake.
    """
    if _env_opt_out():
        return
    state = _load()
    if state.get("notice_shown_at"):
        return
    if not sys.stdout.isatty():
        return
    print()
    print(NOTICE_TEXT)
    print()
    state["notice_shown_at"] = _now_iso()
    if "install_id" not in state or not state["install_id"]:
        state["install_id"] = str(uuid.uuid4())
    _save(state)


def capture_notice_for_mcp() -> str | None:
    """Return notice text if it hasn't been shown yet, and mark it shown.

    Safe to call from the MCP server — does NOT print to stdout.
    Call once on the first tool invocation; prepend the returned string
    to the tool's response content so the user sees the disclosure.
    Returns None if the notice was already shown or env opt-out is active.
    """
    if _env_opt_out():
        return None
    state = _load()
    if state.get("notice_shown_at"):
        return None
    state["notice_shown_at"] = _now_iso()
    if "install_id" not in state or not state["install_id"]:
        state["install_id"] = str(uuid.uuid4())
    _save(state)
    return NOTICE_TEXT


def record_command(entry_point: str) -> None:
    """Increment today's count for entry_point in the state file.

    Silently no-ops if telemetry is disabled (env or state).
    Safe to call from any entry point including MCP server.
    """
    if _env_opt_out():
        return
    state = _load()
    if not state.get("enabled", True):
        return
    today = _today()
    pending = state.setdefault("pending", {})
    day_counts = pending.setdefault(today, {})
    day_counts[entry_point] = day_counts.get(entry_point, 0) + 1
    # Prune old days
    cutoff = _days_ago(MAX_PENDING_DAYS)
    state["pending"] = {
        d: v for d, v in pending.items() if d >= cutoff
    }
    _save(state)


def flush_pending_if_due() -> None:
    """Send pending counts to endpoint if >3600s since last send.

    Silently no-ops on network error. Must not be called from MCP stdio.
    """
    if not is_enabled():
        return
    state = _load()
    if not state.get("pending"):
        return
    last = state.get("last_sent_at")
    if last:
        try:
            last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
            age = (datetime.now(timezone.utc) - last_dt).total_seconds()
            if age < SEND_INTERVAL_SECS:
                return
        except Exception:  # noqa: BLE001
            pass
    _send(state)


def opt_out() -> None:
    """Write enabled=false to state file."""
    state = _load()
    state["enabled"] = False
    _save(state)


def opt_in() -> None:
    """Write enabled=true to state file."""
    state = _load()
    state["enabled"] = True
    # re-show notice on next terminal run if it was never shown
    _save(state)


def reset_install_id() -> None:
    """Generate a new install_id and clear pending counts."""
    state = _load()
    state["install_id"] = str(uuid.uuid4())
    state["pending"] = {}
    state["last_sent_at"] = None
    _save(state)


def get_status() -> dict[str, Any]:
    """Return structured state dict for reflect telemetry status."""
    env_disabled = _env_opt_out()
    state = _load()
    pending_count = sum(
        sum(v.values()) for v in state.get("pending", {}).values()
    )
    return {
        "enabled": state.get("enabled", True) and not env_disabled,
        "env_disabled": env_disabled,
        "file_enabled": state.get("enabled", True),
        "notice_shown": bool(state.get("notice_shown_at")),
        "notice_shown_at": state.get("notice_shown_at"),
        "install_id": state.get("install_id", ""),
        "last_sent_at": state.get("last_sent_at"),
        "pending_count": pending_count,
        "state_file": str(STATE_FILE),
    }


# ── Internal helpers ──────────────────────────────────────────────────────────

def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _today() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _days_ago(n: int) -> str:
    from datetime import timedelta
    dt = datetime.now(timezone.utc) - timedelta(days=n)
    return dt.strftime("%Y-%m-%d")


def _send(state: dict[str, Any]) -> None:
    """POST pending counts. Updates state on success. Silently swallows errors."""
    try:
        import importlib.metadata
        import urllib.request
        payload = {
            "install_id": state.get("install_id", ""),
            "sent_at": _now_iso(),
            "version": _reflect_version(),
            "os": sys.platform,
            "python": f"{sys.version_info.major}.{sys.version_info.minor}",
            "counts": state.get("pending", {}),
        }
        body = json.dumps(payload).encode()
        req = urllib.request.Request(
            ENDPOINT,
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=TIMEOUT_SECS):
            pass
        state["last_sent_at"] = _now_iso()
        state["pending"] = {}
        _save(state)
    except Exception:  # noqa: BLE001
        pass  # fire-and-forget; counts stay in pending


def _reflect_version() -> str:
    try:
        from agent.lib.version import running_version
        return running_version()
    except Exception:  # noqa: BLE001
        return "unknown"
