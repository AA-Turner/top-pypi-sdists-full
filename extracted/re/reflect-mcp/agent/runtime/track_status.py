"""Canonical track-status writer module.

Spec FR5 (spec.track-status-surface~3f9fe56b) names this module
`agent.runtime.track_status` as the single permitted writer of the
focus/plan/blocked_on fields on per-track status.yaml files.

The implementation lives in agent.lib.status (kept there to avoid
breaking existing imports from agent/runtime/wake.py). This module
re-exports the public surface under the spec-named path so CLI, MCP,
and dashboard callers import from the canonical location.

Usage:
    from agent.runtime.track_status import (
        set_focus, set_plan, set_blocked_on,
        clear_focus, clear_plan, clear_blocked_on,
        set_status, clear_track_status,
    )
"""
from agent.lib.status import (  # noqa: F401
    SCHEMA_VERSION,
    FIELD_MAX_LEN,
    FIELD_MAX_LENS,
    TRACK_DECLARED_FIELDS,
    write_status,
    set_focus,
    set_plan,
    set_blocked_on,
    clear_focus,
    clear_plan,
    clear_blocked_on,
    set_status,
    get_status,
    get_all_statuses,
    clear_track_status,
    mark_running,
    mark_idle,
    mark_paused,
    mark_resumed,
    mark_unhealthy,
    update_progress,
    StatusSnapshot,
    TrackNotFoundError,
    InvalidStatusValueError,
    _UNSET,
)

__all__ = [
    "SCHEMA_VERSION",
    "FIELD_MAX_LEN",
    "FIELD_MAX_LENS",
    "TRACK_DECLARED_FIELDS",
    "write_status",
    "set_focus",
    "set_plan",
    "set_blocked_on",
    "clear_focus",
    "clear_plan",
    "clear_blocked_on",
    "set_status",
    "get_status",
    "get_all_statuses",
    "clear_track_status",
    "mark_running",
    "mark_idle",
    "mark_paused",
    "mark_resumed",
    "mark_unhealthy",
    "update_progress",
    "StatusSnapshot",
    "TrackNotFoundError",
    "InvalidStatusValueError",
    "_UNSET",
]
