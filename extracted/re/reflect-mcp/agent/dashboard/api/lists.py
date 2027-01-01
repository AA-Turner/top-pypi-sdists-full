# @scry.entry
# id: code.dashboard-api-list-prefs~71535902
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:preview", "preview", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   What the All tracks lists (GET /wakes, /followups, /reports) share
#   in the /api/v1 API (request b7fb899f): PUT /prefs/list-preview sets
#   one list's preview size cookie ({list: wakes|commitments|reports,
#   value: off|sm|md|lg}, one year), as PUT /prefs/inbox-preview does
#   for the Inbox; TrackCount is the count beside a track in a list's
#   Track filter; date_bounds_or_422 turns a bad range, since or until
#   into the 422 answer. Also: list preview pref, wakes_preview cookie,
#   reports_preview cookie, commitments_preview cookie, track facet.
# rationale: >
#   Three lists take the same preview size and date parameters; one
#   route and one helper keep them the same.
# applies: >
#   adding a preview size to a dashboard list, adding a date filter to
#   a list endpoint
# seeded_questions:
#   - "Where is a list's preview size saved by the API?"
#   - "PUT prefs list-preview"
# @scry.entry.end
"""/api/v1/prefs/list-preview and what the All tracks lists share."""
from __future__ import annotations

from typing import Callable, Literal

from fastapi import APIRouter, Depends, Response
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError
from agent.dashboard.core import list_search as ls

PreviewSize = Literal["off", "sm", "md", "lg"]
ListName = Literal["wakes", "commitments", "reports"]


class ListPreview(BaseModel):
    list: ListName
    value: PreviewSize


class TrackCount(BaseModel):
    name: str
    #: Rows of this track that would show with it picked.
    count: int


def date_bounds_or_422(range_: str, since: str, until: str) -> Callable[[], tuple[float | None, float | None]]:
    try:
        return ls.date_bounds(range_, since, until)
    except ValueError as e:
        raise ApiError(422, "invalid_request", str(e))


def track_counts(counts: dict[str, int]) -> list[TrackCount]:
    """Most rows first, then by name."""
    return [TrackCount(name=n, count=c) for n, c in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.put("/prefs/list-preview", response_model=ListPreview, operation_id="set_list_preview")
    def set_list_preview(body: ListPreview, response: Response, _email: str = Depends(require_user)):
        response.set_cookie(ls.PREVIEW_COOKIES[body.list], body.value, max_age=ls.PREVIEW_MAX_AGE,
                            httponly=False, samesite="lax")
        return body

    return router
