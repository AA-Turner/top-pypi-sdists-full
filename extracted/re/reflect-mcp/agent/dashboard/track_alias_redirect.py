# @scry.entry
# id: code.track-alias-redirect~8fabd8aa
# kind: code
# status: active
# weight: 0.5
# tags: ["topic:track-rename", "track-rename", "topic:dashboard", "dashboard"]
# summary: >
#   Dashboard links that name a track by the name it had before a rename
#   are redirected to the new name: /t/<old>..., /api/v1/tracks/<old>...
#   and the t= and track= query parameters. Also: old track link, 307,
#   renamed track, worker-001.
# rationale: >
#   The dashboard lists a renamed track only under its new name, so
#   without this an old link would answer "not found".
# applies: changing dashboard routes that carry a track name
# seeded_questions:
#   - "Why does /t/worker-001 redirect?"
#   - "old track name dashboard redirect"
# @scry.entry.end
"""Redirect dashboard requests that use a track's old name."""

from __future__ import annotations

from pathlib import Path
from urllib.parse import parse_qsl, quote, unquote, urlencode

from starlette.responses import RedirectResponse

from agent.lib.track_alias import canonical

_PREFIXES = ("/t/", "/api/v1/tracks/")
_PARAMS = ("t", "track")


def new_location(path: str, query: str, tracks_dir: Path) -> str | None:
    """The same request under the track's present name, or None when the
    path and query name no track by an old name."""
    changed = False
    for prefix in _PREFIXES:
        if path.startswith(prefix):
            name, sep, rest = path[len(prefix):].partition("/")
            now = canonical(name, tracks_dir)
            if now != name:
                path, changed = f"{prefix}{now}{sep}{rest}", True
            break
    if any(f"{p}=" in query for p in _PARAMS):
        pairs = parse_qsl(query, keep_blank_values=True)
        fresh = [(k, canonical(unquote(v), tracks_dir) if k in _PARAMS else v)
                 for k, v in pairs]
        if fresh != pairs:
            query, changed = urlencode(fresh), True
    if not changed:
        return None
    return quote(path) + (f"?{query}" if query else "")


class TrackAliasMiddleware:
    def __init__(self, app, tracks_fn) -> None:
        self.app = app
        self.tracks_fn = tracks_fn

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            to = new_location(scope["path"], scope.get("query_string", b"").decode("latin-1"),
                              self.tracks_fn())
            if to is not None:
                await RedirectResponse(to, status_code=307)(scope, receive, send)
                return
        await self.app(scope, receive, send)
