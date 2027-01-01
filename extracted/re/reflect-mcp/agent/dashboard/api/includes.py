# @scry.entry
# id: code.dashboard-api-includes~175228d9
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:includes", "includes", "topic:dashboard", "dashboard",
#        "topic:api", "api", "topic:tracks-view", "tracks-view", "U18"]
# summary: >
#   GET /api/v1/includes and GET /api/v1/includes/{name} (tracks-view
#   U18, design.tracks-unified-view~9c2567fa 2.6): the include files that
#   go into a selection's wakes, read through agent/lib/includes.py via
#   dashboard/core/includes.py. The list takes track=a,b (none = every
#   file, a selection = the union that applies to it) and q (name and
#   heading, case-insensitive); rows carry name, heading, include and
#   exclude as written, all, applies_count, tracks_count, selected,
#   reason and skipped. One include adds every track it applies to, the
#   loader text and body_html through the shared renderer; the name is a
#   membership lookup (stem without .md also resolves), never a path
#   join, and unknown or path-like names are 404. Read-only, conditional
#   GETs. Also: includes api, list_includes, get_include, include reader
#   endpoint, includes tab data, inc key.
# rationale: >
#   The Includes tab reads the same reader the wake prompt uses, so the
#   page can never say a track gets a file its wake does not.
# applies: >
#   building the Includes tab, changing the includes endpoints, calling
#   /api/v1/includes from a page
# seeded_questions:
#   - "What does GET /api/v1/includes return?"
#   - "How does the Includes tab read its rows?"
#   - "includes api U18"
# implements:
#   - "design.tracks-unified-view~9c2567fa#2.6"
# @scry.entry.end
"""/api/v1/includes: the include files of a selection's wakes."""
from __future__ import annotations

from typing import Callable

from fastapi import APIRouter, Depends, Request

from agent.dashboard.api import track_models as M
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint, track_selection
from agent.dashboard.core import includes as core_includes
from agent.dashboard.core import tracks as core
from agent.dashboard.core.paths import PATHS
from agent.lib import includes as reader

_NM = {304: {"description": "Not modified"}}
_NF = {**_NM, 404: {"description": "No such include"}}


def etag_parts(root, dirs, names) -> list[str]:
    folder = reader.includes_dir(root)
    files = sorted(folder.glob("*.md")) if folder.is_dir() else []
    return [file_fingerprint([folder, *files]),
            file_fingerprint([dirs[n] for n in names]),
            file_fingerprint([dirs[n] / "human.flag" for n in names]),
            ",".join(sorted(dirs))]


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    @router.get("/includes", response_model=M.IncludeList, operation_id="list_includes",
                responses=_NM)
    def list_includes(request: Request, track: str = "", q: str = "",
                      _email: str = Depends(require_user)):
        """The include files of the tracks picked (every file without
        ``track``), in file name order — the order they go into the
        prompt. ``q`` narrows by file name and heading."""
        model = core.Tracks(PATHS.root)
        picked = track_selection(track, model.dirs)

        def read() -> M.IncludeList:
            found = core_includes.rows(model.root, model.dirs, picked, q)
            return M.IncludeList(items=[M.IncludeRow(**r) for r in found], total=len(found))
        parts = ["includes", track, q.strip().lower(), *etag_parts(model.root, model.dirs, sorted(model.dirs))]
        return conditional_json(request, parts, read)

    @router.get("/includes/{name}", response_model=M.IncludeDetail, operation_id="get_include",
                responses=_NF)
    def get_include(request: Request, name: str, _email: str = Depends(require_user)):
        """One include: every track it applies to and the text the loader
        puts in the prompt. The name is looked up among the reader's
        files, never joined to a path."""
        model = core.Tracks(PATHS.root)
        row = core_includes.one(model.root, model.dirs, name)
        if row is None:
            raise ApiError(404, "not_found", "No such include.")

        def read() -> M.IncludeDetail:
            return M.IncludeDetail(**row, body_html=render_md(row["text"]))
        parts = ["include", name, *etag_parts(model.root, model.dirs, sorted(model.dirs))]
        return conditional_json(request, parts, read)

    return router
