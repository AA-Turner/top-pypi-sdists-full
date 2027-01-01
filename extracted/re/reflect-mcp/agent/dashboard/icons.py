# @scry.entry
# id: code.dashboard-icons~702deb3b
# kind: code
# status: active
# weight: 0.6
# tags: ["topic:dashboard", "dashboard", "topic:favicon", "favicon",
#        "topic:icons", "icons", "scope:dashboard", "topic:cache", "cache"]
# summary: >
#   The reflect dashboard's own icon: the files in
#   agent/dashboard/static/icons/ (favicon.ico with 16, 32 and 48px,
#   favicon-16.png, favicon-32.png, a square 180px apple-touch-icon.png,
#   icon-192.png, icon-512.png), the routes that serve them with no
#   login, and HEAD_LINKS, the <link> tags every dashboard document puts
#   in its head (legacy pages, login, the React document from the gate,
#   /voice, /voice-lab). Each linked URL ends in ?v=<VERSION>, a hash of
#   the files' contents; a request with the current version is cached
#   for a year, any other for an hour, so a changed icon reaches browsers
#   on their next page load. Routes: GET /favicon.ico, GET /icons/{name},
#   GET /apple-touch-icon.png, GET /apple-touch-icon-precomposed.png.
#   The files are made by bin/reflect-dashboard-icons from
#   agent/dashboard/icon_source/app-icon.png (iOS app icon candidate 7,
#   off-white rt on dark navy). The dashboard no longer serves the
#   reflecttech.ai website's favicon.svg. Also: favicon route, tab icon,
#   apple-touch-icon, Add to Home Screen icon, icon cache busting,
#   HEAD_LINKS, favicon.svg removed, dashboard logo.
# rationale: >
#   One place holds the icon links and routes, so every dashboard
#   document shows the same icon and a new icon needs no edit to any
#   page.
# applies: >
#   changing the dashboard favicon, adding a dashboard document that
#   needs the icon links, debugging a stale tab icon, adding a web
#   manifest
# seeded_questions:
#   - "Where does the reflect dashboard favicon come from?"
#   - "Why does the tab still show the old favicon?"
#   - "dashboard favicon route no auth"
#   - "apple-touch-icon dashboard"
#   - "How are the dashboard icon URLs cache-busted?"
# @scry.entry.end
"""The dashboard's icon files, their routes and the <link> tags for them."""
from __future__ import annotations

import hashlib
from pathlib import Path

from fastapi import Request
from fastapi.responses import Response

ICON_DIR = Path(__file__).parent / "static" / "icons"

# File name -> media type. Only these names are served.
FILES: dict[str, str] = {
    "favicon.ico": "image/x-icon",
    "favicon-16.png": "image/png",
    "favicon-32.png": "image/png",
    "apple-touch-icon.png": "image/png",
    "icon-192.png": "image/png",
    "icon-512.png": "image/png",
}

_CACHE_VERSIONED = "public, max-age=31536000, immutable"
_CACHE_BARE = "public, max-age=3600"


def _load(icon_dir: Path) -> dict[str, bytes]:
    out: dict[str, bytes] = {}
    for name in FILES:
        try:
            out[name] = (icon_dir / name).read_bytes()
        except OSError:
            continue
    return out


def _version(data: dict[str, bytes]) -> str:
    h = hashlib.sha256()
    for name in sorted(data):
        h.update(name.encode())
        h.update(data[name])
    return h.hexdigest()[:10]


_DATA = _load(ICON_DIR)
# Changes whenever a file's bytes change; part of every linked URL.
VERSION = _version(_DATA)


def href(name: str) -> str:
    """The versioned URL of one icon file."""
    path = "/favicon.ico" if name == "favicon.ico" else f"/icons/{name}"
    return f"{path}?v={VERSION}"


# The tags for a document's <head>. Browsers take the PNG that fits the
# tab (16px, or 32px on a 2x screen); the .ico is for those that want one.
HEAD_LINKS = (
    f'<link rel="icon" type="image/png" sizes="32x32" href="{href("favicon-32.png")}">'
    f'<link rel="icon" type="image/png" sizes="16x16" href="{href("favicon-16.png")}">'
    f'<link rel="icon" type="image/x-icon" sizes="48x48" href="{href("favicon.ico")}">'
    f'<link rel="apple-touch-icon" sizes="180x180" '
    f'href="{href("apple-touch-icon.png")}">'
)


def add_to_head(doc: str) -> str:
    """`doc` with HEAD_LINKS placed before its </head>."""
    i = doc.lower().find("</head>")
    return doc[:i] + HEAD_LINKS + "\n" + doc[i:] if i >= 0 else doc


def response(name: str, version: str | None = None) -> Response:
    """One icon file. No login: a browser asks for icons without cookies
    on the login page, and iOS asks for the home screen icon on its own."""
    data = _DATA.get(name)
    if data is None:
        return Response(status_code=404)
    cache = _CACHE_VERSIONED if version == VERSION else _CACHE_BARE
    return Response(content=data, media_type=FILES[name],
                    headers={"Cache-Control": cache})


# (method, path) of every route below, for the route coverage list.
ROUTES: tuple[tuple[str, str], ...] = (
    ("GET", "/favicon.ico"),
    ("GET", "/icons/{name}"),
    ("GET", "/apple-touch-icon.png"),
    ("GET", "/apple-touch-icon-precomposed.png"),
)


def register_routes(app) -> None:
    @app.get("/favicon.ico", include_in_schema=False)
    def favicon_ico(req: Request) -> Response:
        return response("favicon.ico", req.query_params.get("v"))

    @app.get("/icons/{name}", include_in_schema=False)
    def icon_file(req: Request, name: str) -> Response:
        return response(name, req.query_params.get("v"))

    # iOS asks for these two paths when a page has no apple-touch-icon
    # link (an error page, a file download).
    @app.get("/apple-touch-icon.png", include_in_schema=False)
    @app.get("/apple-touch-icon-precomposed.png", include_in_schema=False)
    def apple_touch_icon(req: Request) -> Response:
        return response("apple-touch-icon.png", req.query_params.get("v"))
