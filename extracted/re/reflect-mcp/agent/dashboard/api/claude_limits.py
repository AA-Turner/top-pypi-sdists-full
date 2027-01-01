# @scry.entry
# id: code.dashboard-api-claude-limits~a3ef0784
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:subscription", "subscription", "topic:rate-limit",
#        "rate-limit", "scope:reflect-mcp", "reflect-mcp",
#        "claude-limits", "settings"]
# summary: >
#   GET /api/v1/claude-limits: the Claude Max subscription's limit state
#   as the box last saw it in Anthropic's anthropic-ratelimit-unified-*
#   response headers (weekly utilization and reset, 5-hour status when
#   present, whether extra usage (overage) is allowed and in use, overage
#   utilization and reset) and the time of that reading, with a state of
#   ok, stale (older than 30 minutes) or none. The data is
#   agent.lib.subscription_capacity.current_reading, which reads the
#   proxy's last-reading file. The headers carry no dollar balance. The
#   Settings page draws it. Also: claude limits api, subscription
#   limits endpoint, extra usage remaining, overage status endpoint,
#   weekly utilization json, proxy-ratelimit-last.json.
# rationale: >
#   The originator asked on 2026-12-20 to see the extra usage and weekly
#   figures on the dashboard, with the time of the last reading so stale
#   data is obvious.
# applies: >
#   changing the subscription limits panel, adding a figure from the
#   unified rate-limit headers, debugging a stale reading
# seeded_questions:
#   - "What does GET /api/v1/claude-limits return?"
#   - "Where does the dashboard get the weekly limit figures?"
#   - "claude limits panel stale reading"
# @scry.entry.end
"""/api/v1/claude-limits: the subscription's limit state, last seen."""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel

from agent.dashboard.api.http import conditional_json
from agent.dashboard.core.paths import PATHS
from agent.lib import subscription_capacity as sc


class ClaudeLimits(BaseModel):
    state: Literal["ok", "stale", "none"]
    source: Literal["last-reading", "log", "none"]
    last_reading_at: str | None = None
    age_seconds: int | None = None
    status: str | None = None
    representative_claim: str | None = None
    weekly_status: str | None = None
    weekly_utilization: float | None = None
    weekly_reset_at: str | None = None
    five_hour_status: str | None = None
    five_hour_utilization: float | None = None
    five_hour_reset_at: str | None = None
    overage_status: str | None = None
    overage_in_use: bool | None = None
    overage_utilization: float | None = None
    overage_reset_at: str | None = None
    overage_disabled_reason: str | None = None


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/claude-limits", response_model=ClaudeLimits, operation_id="get_claude_limits",
                responses={304: {"description": "Not modified"}})
    def get_claude_limits(request: Request, _email: str = Depends(require_user)):
        data = sc.current_reading(PATHS.root)
        # Age moves with the clock; the ETag follows the reading, so a 304
        # saves the transfer only while no new reading has arrived.
        parts = ["claude-limits", data["state"], str(data.get("last_reading_at")),
                 str(data.get("age_seconds") is not None and data["age_seconds"] // 60)]
        def read() -> ClaudeLimits:
            age = data.get("age_seconds")
            # Whole minutes, as the parts count it: a body that carries the
            # second of the read would have a new ETag on every build.
            return ClaudeLimits(**{**data, "age_seconds": None if age is None else age // 60 * 60})

        return conditional_json(request, parts, read)

    return router
