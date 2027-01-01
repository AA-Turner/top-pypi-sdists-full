# @scry.entry
# id: code.dashboard-api-dispatch-load~0a918a9c
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:dispatch",
#        "dispatch", "topic:load-gate", "load-gate", "scope:reflect-mcp"]
# summary: >
#   GET /api/v1/dispatch-load: whether the dispatcher is holding new wakes
#   because the 1-minute load is over its threshold. Returns {held, load,
#   threshold, since, at}, read from agent/runtime/state/dispatch-load-hold.json
#   that each cron dispatcher tick rewrites (code.dispatch-load-gate~3c93af1a).
#   held is false when the file is missing or older than 3 minutes (a
#   stopped dispatcher is not a held one). The Wakes and Tracks pages show
#   a one-line banner when held. Also returns paused: the wakes the load
#   pause has stopped (code.dispatch-load-pause~8288430c). Login
#   required; conditional GET. Also: paused wakes,
#   dispatch load api, holding new wakes, load hold banner endpoint,
#   get_dispatch_load.
# rationale: >
#   The originator asked on 2026-12-24 to see on the dashboard when dispatch
#   is held for load, so a track that has mail and does not start is not
#   mistaken for a broken track.
# applies: >
#   changing the load-hold banner, adding a field to the dispatch state,
#   debugging why the banner does not show
# seeded_questions:
#   - "Where does the dashboard show that dispatch is held for load?"
#   - "GET /api/v1/dispatch-load"
# @scry.entry.end
# @scry.bind load-pause-gate~8c015c98 code.dispatch-load-pause~8288430c
"""GET /api/v1/dispatch-load: is the dispatcher holding new wakes for load?"""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.dashboard.api.http import conditional_json
from agent.dashboard.core.paths import PATHS
from agent.runtime.lib import load_gate, load_pause, wake_cap

# A state older than this was written by a dispatcher that has stopped.
STALE_AFTER_S = 180


class PausedWake(BaseModel):
    track: str
    instance: int
    since: int


class DispatchLoad(BaseModel):
    held: bool
    load: float | None = None
    threshold: float | None = None
    since: int | None = None
    at: int | None = None
    paused: list[PausedWake] = []
    # The wake cap: held while the box runs as many wakes as it may.
    wake_cap_held: bool = False
    running: int | None = None
    max_wakes: int | None = None
    wake_cap_since: int | None = None


def _cap_fields(root, now: float) -> dict:
    st = wake_cap.held_now(root, now)
    if not st:
        return {}
    return {"wake_cap_held": True, "running": st.get("running"),
            "max_wakes": st.get("cap"), "wake_cap_since": st.get("since")}


def paused_wakes(root) -> list[dict]:
    """The wakes whose test and build processes are stopped for load.
    Listed even when the state is old: a dead dispatcher does not resume."""
    return [{"track": r["track"], "instance": r["instance"],
             "since": int(r["since"])}
            for r in load_pause.read_state(root).get("paused", [])]


def read(root, now: float | None = None) -> DispatchLoad:
    now = time.time() if now is None else now
    st = load_gate.read_state(root)
    at = st.get("at")
    paused = paused_wakes(root)
    cap = _cap_fields(root, now)
    if not st or not isinstance(at, int) or now - at > STALE_AFTER_S:
        return DispatchLoad(held=False, paused=paused, **cap)
    return DispatchLoad(
        held=bool(st.get("held")), load=st.get("load"), threshold=st.get("threshold"),
        since=st.get("since"), at=at, paused=paused, **cap,
    )


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/dispatch-load", response_model=DispatchLoad, operation_id="get_dispatch_load",
                responses={304: {"description": "Not modified"}})
    def get_dispatch_load(request: Request, _email: str = Depends(require_user)):
        data = read(PATHS.root)
        parts = ["dispatch-load", str(data.held), str(data.at), str(data.paused),
                 str(data.wake_cap_held), str(data.running), str(data.max_wakes)]
        return conditional_json(request, parts, lambda: data)

    return router
