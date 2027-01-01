# @scry.entry
# id: code.dashboard-api-v1~2b6f2ee0
# kind: code
# status: active
# weight: 0.75
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:react-migration", "react-migration", "topic:openapi",
#        "openapi", "scope:reflect-mcp", "reflect-mcp", "api-v1"]
# summary: >
#   The dashboard's JSON API under /api/v1 (React migration unit M1).
#   register_routes(app, email_fn=...) installs the error handlers, the
#   X-Reflect-Build header middleware and one router whose dependencies
#   are require_user (401) then check_origin (403 on unsafe methods), so
#   every route is covered by both. M1 routes: GET /api/v1/session (email,
#   local mode, build id, version, cookie preferences) and the settings
#   routes in api/settings.py; P1 adds GET /reports and /reports/{name}
#   from api/reports.py (render_md_fn= passes app.py's Markdown renderer
#   in); P7 adds GET /fs and GET /scry/{id} from api/fs.py; P8 adds
#   /drops, /drops/{n} and /secrets (api/drops.py, api/secrets.py).
#   GET and PUT /load-gate-settings are api/load_gate_settings.py.
#   GET /instances (tracks-view U3, api/instances.py) returns the
#   instance cards of a selection of tracks, narrowed by q.
#   GET /consumed (tracks-view U2, api/consumed.py) returns the consumed
#   messages of a selection, newest first, narrowed by q.
#   GET /includes and /includes/{name} (tracks-view U18, api/includes.py)
#   return the include files of a selection's wakes through the shared
#   reader agent/lib/includes.py.
#   openapi_document(app) builds the OpenAPI document for /api/v1 and
#   for the JSON endpoints that keep their legacy paths (tagged
#   "kept-path", design 5.1); the committed snapshot is
#   dashboard-ui/src/api/openapi.json (rewrite it with
#   REFLECT_UPDATE_OPENAPI=1 pytest tests/test_dashboard_api_v1.py).
#   Never imports app.py. Also: api v1 registration, register_routes,
#   GET /api/v1/session, session endpoint, OpenAPI snapshot, openapi.json,
#   api router, React dashboard API, inbox routes and PUT
#   /prefs/inbox-preview (P2, api/inbox.py), folder zip routes
#   (api/fs_zip.py).
# rationale: >
#   The React dashboard reads only through /api/v1; the routing, auth and
#   schema rules live here once so page units add routers, not plumbing.
# applies: >
#   adding a router to /api/v1, regenerating the dashboard OpenAPI
#   snapshot, reading the session from the React app, wiring the API into
#   app.py
# seeded_questions:
#   - "Where is /api/v1 registered in the reflect dashboard?"
#   - "How do I regenerate the dashboard openapi.json snapshot?"
#   - "What does GET /api/v1/session return?"
#   - "dashboard api register_routes"
# @scry.entry.end
# @scry.bind m1 design.reflect-dashboard-react-migration~5ce94ef1 unit M1
"""/api/v1 for the reflect dashboard. See design section 5."""
from __future__ import annotations

from typing import Callable, Literal

from fastapi import APIRouter, Depends, Request
from fastapi.openapi.utils import get_openapi
from pydantic import BaseModel

from agent.dashboard.api import channels as _channels_api
from agent.dashboard.api import devices as _devices_api
from agent.dashboard.api import drops as _drops_api
from agent.dashboard.api import events as _events_api
from agent.dashboard.api import followups as _followups_api
from agent.dashboard.api import benchmarks as _benchmarks_api
from agent.dashboard.api import fs as _fs_api
from agent.dashboard.api import fs_zip as _fs_zip_api
from agent.dashboard.api import analytics as _analytics_api
from agent.dashboard.api import claude_limits as _claude_limits_api
from agent.dashboard.api import dispatch_load as _dispatch_load_api
from agent.dashboard.api import load_gate_settings as _load_gate_api
from agent.dashboard.api import action_items as _action_items_api
from agent.dashboard.api import inboxes as _inboxes_api
from agent.dashboard.api import consumed as _consumed_api  # tracks-view U2
from agent.dashboard.api import instances as _instances_api  # tracks-view U3
from agent.dashboard.api import includes as _includes_api  # tracks-view U18
from agent.dashboard.api import plans as _plans_api
from agent.dashboard.api import insights as _insights_api
from agent.dashboard.api import kit as _kit_api
from agent.dashboard.api import lists as _lists_api
from agent.dashboard.api import profile_pictures as _profile_pictures_api
from agent.dashboard.api import questions as _questions_api
from agent.dashboard.api import reports as _reports_api
from agent.dashboard.api import schedules as _schedules_api
from agent.dashboard.api import secrets as _secrets_api
from agent.dashboard.api import settings as _settings_api
from agent.dashboard.api import directives as _directives_api
from agent.dashboard.api import threads as _threads_api
from agent.dashboard.api import tour as _tour_api
from agent.dashboard.api import tracks as _tracks_api
from agent.dashboard.api import overseer as _overseer_api
from agent.dashboard.api import voice_to as _voice_to_api
from agent.dashboard.api import wakes as _wakes_api
from agent.dashboard.api.http import (
    PREFIX,
    ApiHeadersMiddleware,
    ErrorResponse,
    build_id,
    check_origin,
    conditional_json,
    in_schema,
    install_error_handlers,
    make_require_user,
)
from agent.dashboard.api import inbox as _inbox_api  # P2; kept apart from the list above

INBOX_PREVIEW_SIZES = ("off", "sm", "md", "lg")


class SessionPrefs(BaseModel):
    inbox_preview: Literal["off", "sm", "md", "lg"]


class Session(BaseModel):
    email: str
    local_mode: bool
    build: str
    version: str
    prefs: SessionPrefs


def _version() -> str:
    from agent.lib.version import UNKNOWN, running_version
    v = running_version()
    return "0" if v == UNKNOWN else v


_ERRORS = {401: {"model": ErrorResponse, "description": "Not signed in"},
           403: {"model": ErrorResponse, "description": "Bad Origin"},
           422: {"model": ErrorResponse, "description": "Invalid request"}}


def _plain_markdown(body: str) -> str:
    from markdown_it import MarkdownIt
    return MarkdownIt("commonmark", {"html": False}).enable(["table"]).render(body)


def register_routes(app, *, email_fn: Callable[[Request], str | None],
                    local_mode_fn: Callable[[], bool],
                    render_md_fn: Callable[[str], str] | None = None,
                    track_dirs_fn: Callable[[], dict] | None = None) -> None:
    """Mount /api/v1 on ``app``. Call before the app starts serving.

    ``render_md_fn`` renders a file's Markdown to HTML for ``*_html``
    fields (design 5.1): the dashboard passes its enriched renderer.
    ``track_dirs_fn`` gives the live folder of each track by name.
    """
    install_error_handlers(app)
    app.add_middleware(ApiHeadersMiddleware)
    require_user = make_require_user(email_fn)

    router = APIRouter(prefix=PREFIX, responses=_ERRORS,
                       dependencies=[Depends(require_user), Depends(check_origin)])

    @router.get("/session", response_model=Session, operation_id="get_session",
                responses={304: {"description": "Not modified"}})
    def get_session(request: Request, email: str = Depends(require_user)):
        pv = request.cookies.get("inbox_preview", "off")
        if pv not in INBOX_PREVIEW_SIZES:
            pv = "off"
        local = bool(local_mode_fn())
        version = _version()

        def read() -> Session:
            return Session(email=email, local_mode=local, build=build_id(),
                           version=version, prefs=SessionPrefs(inbox_preview=pv))
        return conditional_json(request, ["session", email, str(local), version, pv], read)

    router.include_router(_inbox_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_settings_api.build_router(require_user))
    router.include_router(_profile_pictures_api.build_router(require_user))
    router.include_router(_devices_api.build_router(require_user))
    router.include_router(_voice_to_api.build_router(require_user))
    router.include_router(_overseer_api.build_router(require_user))
    router.include_router(_lists_api.build_router(require_user))
    router.include_router(_kit_api.build_router(require_user))
    router.include_router(_tracks_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_instances_api.build_router(require_user))
    router.include_router(_schedules_api.build_router(require_user))
    router.include_router(_consumed_api.build_router(require_user))
    router.include_router(_includes_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_reports_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_followups_api.build_router(
        require_user, render_md_fn or _plain_markdown, track_dirs_fn or (lambda: {})))
    router.include_router(_benchmarks_api.build_router(require_user))
    router.include_router(_drops_api.build_router(require_user))
    router.include_router(_secrets_api.build_router(require_user))
    router.include_router(_fs_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_fs_zip_api.build_router(require_user))
    router.include_router(_analytics_api.build_router(require_user))
    router.include_router(_insights_api.build_router(require_user))
    router.include_router(_claude_limits_api.build_router(require_user))
    router.include_router(_dispatch_load_api.build_router(require_user))
    router.include_router(_load_gate_api.build_router(require_user))
    router.include_router(_action_items_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_inboxes_api.build_router(require_user, track_dirs_fn or (lambda: {})))
    router.include_router(_plans_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_questions_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_channels_api.build_router(require_user))
    router.include_router(_directives_api.build_router(require_user, track_dirs_fn or (lambda: {}),
                                                       render_md_fn or _plain_markdown))
    router.include_router(_wakes_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_tour_api.build_router(require_user, render_md_fn or _plain_markdown))
    router.include_router(_threads_api.build_router(require_user, track_dirs_fn or (lambda: {}),
                                                    render_md_fn or _plain_markdown))
    app.include_router(router)
    # The change-notice socket, outside the router: its dependencies are for HTTP.
    events_router = _events_api.build_router(email_fn, track_dirs_fn or (lambda: {}))
    app.state.topic_watch = events_router.topic_watch
    app.include_router(events_router)


def openapi_document(app) -> dict:
    """The OpenAPI document: /api/v1, and the JSON endpoints that keep
    their legacy paths (tagged KEPT_PATH_TAG, design 5.1)."""
    routes = [r for r in app.routes if in_schema(r)]
    return get_openapi(title="reflect dashboard API", version="v1", routes=routes)
