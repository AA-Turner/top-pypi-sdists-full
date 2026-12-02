"""Serving the built SPA tolerantly through UI rebuilds.

``npm run build`` empties ``ui/dist/`` before writing the new bundle, and the
server keeps running through the build (the restart comes after). Any browser
request landing in that window used to surface as a raw Starlette
``RuntimeError`` (``File at path .../index.html does not exist``,
``StaticFiles directory .../assets does not exist``) which ErrorMiddleware
logged as an unhandled 500 — one persistent error-log row per asset per
rebuild (20 of the 37 active rows in the 2026-08-25 log triage were this one
class). A rebuild in progress is an operational state, not an error: the
honest answer is 503 + ``Retry-After`` with a self-refreshing page, marked
with ``UI_REBUILD_HEADER`` so ErrorMiddleware knows not to persist it.

Also owns the SPA-fallback path resolution, with confinement: the 404
handler joins a request path onto ``ui_dist``, and ASGI servers hand the
path percent-DECODED without collapsing ``..`` segments (browsers normalize;
``curl --path-as-is`` does not) — an unconfined join would serve files
outside the dist directory.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

from fastapi import Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.responses import Response

from agntspace.infra.i18n import t

# Marker header on 503s that mean "the UI bundle is mid-rebuild". Consumed by
# ErrorMiddleware, which skips persistent error-logging for responses that
# carry it — the state is expected, self-healing, and would otherwise flood
# the error log with one row per asset per rebuild.
UI_REBUILD_HEADER = "x-agntspace-ui-rebuild"

# Cache policy (2026-09-10). Vite names every built asset with a content hash
# (`index-DNYD3cg9.js`), so such a file never changes under its name and may be
# cached forever; everything else — index.html above all — must be
# REVALIDATED on every load (the ETag makes that a 304). Without a policy the
# browser applied heuristic freshness to index.html and, minutes after a
# rebuild, loaded an OLD document from cache onto chunks that no longer
# existed: a white page. `no-cache` means "ask first", not "never store".
_HASHED_ASSET_RE = re.compile(r"^[A-Za-z0-9_.-]+-[A-Za-z0-9_-]{8,}\.[a-z0-9]+$")
CACHE_IMMUTABLE = "public, max-age=31536000, immutable"
CACHE_REVALIDATE = "no-cache"


def cache_control_for(path: os.PathLike[str] | str) -> str:
    """`immutable` for a content-hashed build asset under assets/, `no-cache` for everything else."""
    p = Path(path)
    if p.parent.name == "assets" and _HASHED_ASSET_RE.match(p.name):
        return CACHE_IMMUTABLE
    return CACHE_REVALIDATE

# Self-refreshing placeholder for browser navigations during the rebuild
# window. Deliberately self-contained (no assets — they don't exist right
# now) and theme-aware via prefers-color-scheme.
_REBUILD_PAGE = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<meta http-equiv="refresh" content="2">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  body {{
    margin: 0; min-height: 100vh; display: flex; align-items: center;
    justify-content: center; font-family: system-ui, sans-serif;
    background: #fafafa; color: #333;
  }}
  @media (prefers-color-scheme: dark) {{
    body {{ background: #0a0a0f; color: #d4d4d8; }}
  }}
  main {{ text-align: center; padding: 2rem; max-width: 28rem; }}
  h1 {{ font-size: 1.1rem; font-weight: 600; margin: 0 0 0.5rem; }}
  p {{ font-size: 0.9rem; opacity: 0.75; margin: 0; }}
</style>
</head>
<body>
<main>
<h1>{title}</h1>
<p>{body}</p>
</main>
</body>
</html>
"""


def ui_rebuilding_response(request: Request) -> Response:
    """503 for a request that arrived while ``ui/dist`` is mid-rebuild.

    Browser navigations get a self-refreshing HTML page (the SPA bundle it
    would normally receive does not exist right now); everything else gets
    JSON. Both carry ``Retry-After`` and the ``UI_REBUILD_HEADER`` marker.
    """
    headers = {
        "Retry-After": "3",
        UI_REBUILD_HEADER: "1",
        "Cache-Control": "no-store",
    }
    accept = request.headers.get("accept", "")
    if "text/html" in accept:
        return HTMLResponse(
            _REBUILD_PAGE.format(
                title=t("ui.rebuilding_title"),
                body=t("ui.rebuilding_body"),
            ),
            status_code=503,
            headers=headers,
        )
    return JSONResponse(
        {"detail": t("ui.rebuilding_detail")},
        status_code=503,
        headers=headers,
    )


class RebuildTolerantStaticFiles(StaticFiles):
    """StaticFiles that answers 503 instead of raising while dist is gone.

    Starlette's ``StaticFiles`` raises ``RuntimeError`` from ``check_config``
    when the mounted directory has vanished (which is exactly what
    ``npm run build`` does to ``ui/dist/assets`` for the duration of the
    build). Convert that to the rebuild 503 — but only when nothing has been
    sent yet; a RuntimeError after the response started is a real bug and
    must propagate.
    """

    def file_response(self, full_path, stat_result, scope, status_code: int = 200):  # type: ignore[override]
        response = super().file_response(full_path, stat_result, scope, status_code)
        response.headers["Cache-Control"] = cache_control_for(full_path)
        return response

    async def __call__(self, scope, receive, send) -> None:  # type: ignore[override]
        started = False

        async def _send(message) -> None:
            nonlocal started
            started = True
            await send(message)

        try:
            await super().__call__(scope, receive, _send)
        except RuntimeError:
            if started:
                raise
            request = Request(scope, receive)
            response = ui_rebuilding_response(request)
            await response(scope, receive, send)


def resolve_ui_file(ui_dist: Path, path: str) -> Path | None:
    """Resolve a request path to a file inside ``ui_dist``, confined.

    Returns the file path only when it exists AND resolves inside the dist
    directory. ASGI servers deliver the URL path percent-decoded without
    collapsing ``..`` segments, so a bare ``ui_dist / path`` join can escape
    the directory — confinement is checked on the RESOLVED path (symlinks
    included), never on the string.
    """
    if not path:
        return None
    candidate = ui_dist / path
    try:
        if not candidate.is_file():
            return None
        resolved = candidate.resolve()
        if not resolved.is_relative_to(ui_dist.resolve()):
            return None
    except OSError:
        return None
    return candidate


def spa_fallback_response(ui_dist: Path, request: Request, detail: str) -> Response:
    """The 404-handler body: API 404s, static file hits, SPA index fallback.

    Extracted from ``main.create_app`` so it is testable against a tmp dir
    (the in-app wiring computes ``ui_dist`` from the module location, which a
    test cannot point elsewhere). Behavior:

    * ``api/`` / ``ws/`` paths → JSON 404 preserving the original detail
    * non-GET → JSON 404 (only GETs fall through to the SPA)
    * a real file under ``ui_dist`` (confined) → served
    * otherwise → ``index.html`` so the SPA router takes over — unless the
      bundle is mid-rebuild, in which case the honest 503 (see module doc).
    """
    path = request.url.path.lstrip("/")
    if path.startswith(("api/", "ws/")):
        return JSONResponse({"detail": detail}, status_code=404)
    if request.method != "GET":
        return JSONResponse({"detail": detail}, status_code=404)
    file_path = resolve_ui_file(ui_dist, path)
    if file_path is not None:
        return FileResponse(str(file_path), headers={"Cache-Control": cache_control_for(file_path)})
    index_html = ui_dist / "index.html"
    if not index_html.is_file():
        # `npm run build` emptied the dist dir; serving would raise a
        # RuntimeError at send time and land in the error log as a 500.
        return ui_rebuilding_response(request)
    return FileResponse(str(index_html), headers={"Cache-Control": CACHE_REVALIDATE})
