# @scry.entry
# id: code.dashboard-api-load-gate~ee6dcb3c
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:load-gate", "load-gate",
#        "topic:settings", "settings", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET and PUT /api/v1/load-gate-settings: the load gate's five numbers
#   with their value in effect and source (setting, env, default), the
#   core count, the load now, whether new wakes are held, and the last
#   24 hours of load samples. PUT saves a number, or resets it with null;
#   a refused change is a 422 with a plain message and nothing is
#   written. Also: load gate api, hold pause resume knobs.
# rationale: >
#   The Settings page's Load gate section reads and writes through it.
# applies: >
#   changing the Load gate section's data, adding a load gate knob
# seeded_questions:
#   - "GET /api/v1/load-gate-settings"
#   - "How does the Settings page save a load threshold?"
# @scry.entry.end
# @scry.bind load-gate-api~8c015c98 code.dispatch-load-settings~f4ef91fb
"""/api/v1/load-gate-settings: the dispatcher's load gate numbers."""
from __future__ import annotations

import os
import time
from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError
from agent.dashboard.core.paths import PATHS
from agent.runtime.lib import load_gate, load_history
from agent.runtime.lib import load_settings as ls

Key = Literal["hold", "pause", "resume", "pause_ticks", "max_pause_minutes"]
# A state older than this was written by a dispatcher that has stopped.
STALE_AFTER_S = 180
HISTORY_TTL_S = 60
_history: dict = {"at": 0.0, "samples": []}


class LoadKnob(BaseModel):
    key: Key
    value: float | None = None  # in effect; null: pausing is off
    source: Literal["setting", "env", "default"]
    default: float
    set_value: float | None = None  # the saved number, if any


class LoadGateSettings(BaseModel):
    knobs: list[LoadKnob]
    cores: int
    load: float | None = None
    held: bool
    samples: list[float]  # ldavg-1 of the last 24 hours (sysstat)


class LoadGateChange(BaseModel):
    values: dict[Key, float | None]


def _env(root) -> dict:
    """The env overrides the dispatcher saw on its last tick (cron's);
    this process's own when the dispatcher has not recorded any."""
    state = load_gate.read_state(root)
    env = state.get("env")
    return env if isinstance(env, dict) else ls.env_overrides()


def _samples(now: float) -> list[float]:
    if now - _history["at"] > HISTORY_TTL_S:
        _history.update(at=now, samples=load_history.last_day(now))
    return _history["samples"]


def read(root, now: float | None = None) -> LoadGateSettings:
    now = time.time() if now is None else now
    env, cores = _env(root), os.cpu_count() or 1
    saved = ls.read(root)
    knobs = ls.resolve(root, cores, env)
    plain = ls.resolve(None, cores, {})
    try:
        load = round(os.getloadavg()[0], 2)
    except (OSError, AttributeError):
        load = None
    state = load_gate.read_state(root)
    at = state.get("at")
    fresh = isinstance(at, (int, float)) and now - at <= STALE_AFTER_S
    return LoadGateSettings(
        knobs=[LoadKnob(key=k, value=knobs[k].value, source=knobs[k].source,
                        default=plain[k].value, set_value=saved.get(k))
               for k in ls.KEYS],
        cores=cores, load=load, held=bool(fresh and state.get("held")),
        samples=_samples(now))


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/load-gate-settings", response_model=LoadGateSettings,
                operation_id="get_load_gate_settings")
    def get_load_gate_settings(_email: str = Depends(require_user)):
        return read(PATHS.root)

    @router.put("/load-gate-settings", response_model=LoadGateSettings,
                operation_id="update_load_gate_settings")
    def update_load_gate_settings(body: LoadGateChange, request: Request,
                                  email: str = Depends(require_user)):
        root = PATHS.root
        try:
            ls.save(root, dict(body.values), by=email,
                    cpu_count=os.cpu_count(), env=_env(root))
        except ls.Invalid as exc:
            raise ApiError(422, "invalid_value", str(exc))
        return read(root)

    return router
