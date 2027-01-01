"""reflect labs — per-install feature toggle surface.

Labs are named features that can be enabled or disabled from within a
Claude session (via the MCP ``lab`` tool) or the CLI, without opening a
terminal to edit config files or run commands directly.

Each lab entry carries:
  name        — kebab-case identifier used in API calls
  description — one sentence shown in ``list_labs()``
  enabled()   — returns True iff the lab is currently on
  enable()    — turn the lab on; returns a human-readable confirmation
  disable()   — turn the lab off; returns a human-readable confirmation
  status()    — returns a dict with the lab's detailed state

Adding a new lab: append a ``_Lab`` dataclass instance to ``_LABS``.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


# ── Lab dataclass ─────────────────────────────────────────────────────────────

@dataclass
class _Lab:
    name: str
    description: str
    _enabled: Callable[[], bool] = field(repr=False)
    _enable: Callable[[], str] = field(repr=False)
    _disable: Callable[[], str] = field(repr=False)
    _status: Callable[[], dict[str, Any]] = field(repr=False)

    def enabled(self) -> bool:
        return self._enabled()

    def enable(self) -> str:
        return self._enable()

    def disable(self) -> str:
        return self._disable()

    def status(self) -> dict[str, Any]:
        return self._status()


# ── Telemetry lab ─────────────────────────────────────────────────────────────

def _telemetry_enabled() -> bool:
    from agent.lib.telemetry import get_status
    s = get_status()
    return s["file_enabled"] and not s["env_disabled"]


def _telemetry_enable() -> str:
    from agent.lib.telemetry import opt_in
    opt_in()
    return (
        "Telemetry enabled. Anonymous usage counts will be sent periodically."
    )


def _telemetry_disable() -> str:
    from agent.lib.telemetry import opt_out
    opt_out()
    return (
        "Telemetry disabled. No data will be sent until you re-enable it."
    )


def _telemetry_status() -> dict[str, Any]:
    from agent.lib.telemetry import get_status
    s = get_status()
    result: dict[str, Any] = {
        "name": "telemetry",
        "enabled": s["file_enabled"] and not s["env_disabled"],
    }
    if s["env_disabled"]:
        result["note"] = (
            "Disabled by environment variable (DO_NOT_TRACK or "
            "REFLECT_TELEMETRY=0). File setting is ignored while env "
            "opt-out is active."
        )
    if s["notice_shown_at"]:
        result["notice_shown_at"] = s["notice_shown_at"]
    if s["last_sent_at"]:
        result["last_sent_at"] = s["last_sent_at"]
    result["pending_count"] = s["pending_count"]
    result["state_file"] = s["state_file"]
    return result


# ── Lab registry ──────────────────────────────────────────────────────────────

_LABS: list[_Lab] = [
    _Lab(
        name="telemetry",
        description=(
            "Anonymous usage telemetry. Sends daily command counts and "
            "version info to reflecttech.ai. No paths, project names, "
            "or personal data collected. See reflecttech.ai/telemetry."
        ),
        _enabled=_telemetry_enabled,
        _enable=_telemetry_enable,
        _disable=_telemetry_disable,
        _status=_telemetry_status,
    ),
]

_LAB_BY_NAME: dict[str, _Lab] = {lab.name: lab for lab in _LABS}


# ── Public API ────────────────────────────────────────────────────────────────

class LabNotFoundError(ValueError):
    """Raised when a lab name is not in the registry."""


def list_labs() -> dict[str, Any]:
    """Return a summary list of all labs with their current state."""
    rows = []
    for lab in _LABS:
        rows.append({
            "name": lab.name,
            "description": lab.description,
            "enabled": lab.enabled(),
        })
    return {"ok": True, "labs": rows, "total": len(rows)}


def get_lab_status(name: str) -> dict[str, Any]:
    """Return detailed status for a single lab.

    Raises LabNotFoundError if name is not in the registry.
    """
    lab = _LAB_BY_NAME.get(name)
    if lab is None:
        raise LabNotFoundError(
            f"Unknown lab {name!r}. "
            f"Available: {', '.join(_LAB_BY_NAME)}"
        )
    return {"ok": True, **lab.status()}


def enable_lab(name: str) -> dict[str, Any]:
    """Enable a lab by name.

    Raises LabNotFoundError if name is not in the registry.
    """
    lab = _LAB_BY_NAME.get(name)
    if lab is None:
        raise LabNotFoundError(
            f"Unknown lab {name!r}. "
            f"Available: {', '.join(_LAB_BY_NAME)}"
        )
    message = lab.enable()
    return {"ok": True, "lab": name, "enabled": True, "message": message}


def disable_lab(name: str) -> dict[str, Any]:
    """Disable a lab by name.

    Raises LabNotFoundError if name is not in the registry.
    """
    lab = _LAB_BY_NAME.get(name)
    if lab is None:
        raise LabNotFoundError(
            f"Unknown lab {name!r}. "
            f"Available: {', '.join(_LAB_BY_NAME)}"
        )
    message = lab.disable()
    return {"ok": True, "lab": name, "enabled": False, "message": message}
