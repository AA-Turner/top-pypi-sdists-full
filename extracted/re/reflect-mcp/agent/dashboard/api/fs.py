# @scry.entry
# id: code.dashboard-api-fs~dc7074b4
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api",
#        "topic:file-explorer", "file-explorer", "topic:react-migration",
#        "react-migration", "topic:scry-links", "scry-links",
#        "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/fs?path=&raw= and GET /api/v1/scry/{id} (React migration
#   unit P7, design 5.6 rows 31, 33 and 34; spec.reflect-dashboard-file-
#   explorer FR1 to FR12). /fs answers one node: type folder (entries,
#   folders first), markdown (body_html from the enriched renderer, the
#   marker removed and a leading YAML frontmatter block returned as
#   key/value rows), raw (the whole text), code (language, label and one
#   list of [class, text] token pairs per line), image or binary. Every
#   file node also carries the scry marker card (kind, status, weight,
#   summary, Also chips, tags, rationale, applies, related edges), the
#   kind banner facts, the View Live Preview URL and the truncated flag.
#   A refused or missing path is 404. /scry/{id} answers the file a scry
#   ID points at as {id, path, fragment, href} so the app can go to
#   /fs/<path> with no document load; the server redirect /scry/{id}
#   stays for direct loads. GET /api/v1/fs/binds?path= answers the
#   file's scry binds both ways (core/binds.py), and rendered Markdown
#   carries data-line on its blocks. GET /api/v1/fs/dates?path= answers when one
#   file was created and last changed (created, created_source, updated,
#   updated_source; ISO 8601 UTC; source "git" or "file"), read by
#   core/file_dates.py; it is a request of its own so the file body does
#   not wait for git. All three are conditional GETs. GET
#   /api/v1/fs/raw?path= answers the bytes of one image file (png, jpg,
#   jpeg, gif, webp, svg, ico; the content type comes from the suffix)
#   for the <img> on the Files page: same path guard, any other file is
#   404, and the answer carries nosniff and a sandbox Content-Security-
#   Policy so an svg opened at that address runs no script. An image
#   node carries that address as image_url. Also: fs api, fs raw api,
#   image bytes, image_url, show image on Files page, svg script,
#   fs dates api, created date, updated date,
#   file explorer api, folder listing json, code tokens json, scry
#   resolve api, in-app scry links, raw markdown api, marker card api.
#   GET /api/v1/fs/find?q= (2026-12-18) answers the file and folder names
#   under the root that hold q, for the tree's search field (core
#   find_names): at most `limit` (200) matches, total, truncated. Also:
#   fs find api, file name search, tree search api.
#   GET /api/v1/fs/pdf?path= (2026-12-28) answers one Markdown file as a
#   PDF, <stem>.pdf, drawn by core/md_pdf.py: same login and path guard,
#   any other file is 404, 503 while another PDF is being made. Also:
#   fs pdf api, Download PDF, Markdown to PDF.
#   GET /api/v1/fs/stream?path=&download= (2026-12-19, originator
#   9e2325da) stream one file from disk with Range support (206,
#   Accept-Ranges, Content-Range, 416): without download only video and
#   audio (core MEDIA_TYPES), inline, for the player; with download=1 any
#   file as an attachment, for the chunked Download button. Same path
#   guard, nosniff and sandbox policy. Video and audio nodes carry
#   media_url and media_type; every file node carries size, download_url
#   and, in a finished drop, the manifest sha256. Also: fs stream api,
#   range request, 206 partial content, video player bytes, download
#   attachment, iPhone Safari video, chunked download.
# rationale: >
#   The React file explorer reads only through these endpoints; the read
#   model is core/fs.py, shared with the legacy page.
# applies: >
#   adding a field to the file view, changing what a folder listing
#   returns, debugging a 404 from /api/v1/fs, resolving a scry ID from
#   the React app
# seeded_questions:
#   - "What does GET /api/v1/fs return?"
#   - "How does the React app follow a /scry/<id> link without a reload?"
#   - "fs api path raw tokens lines"
#   - "GET /api/v1/scry/{id}"
#   - "Where do the bytes of an image on the Files page come from?"
#   - "fs raw image svg sandbox nosniff"
#   - "Which route streams a video with Range requests?"
#   - "fs stream range 206 download"
# @scry.entry.end
# @scry.bind p7 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 31, 33 and 34
"""/api/v1/fs: one folder or file; /api/v1/scry/{id}: where a scry ID lives."""
from __future__ import annotations

import json
import logging
import sqlite3
from typing import Callable, Literal
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from agent.dashboard import doc_routes as _dr, scry_search
from agent.dashboard.api.http import ApiError, conditional_json, file_fingerprint
from agent.dashboard.core import binds as core_binds
from agent.dashboard.core import drops as _drops
from agent.dashboard.core import file_dates
from agent.dashboard.core import fs as core
from agent.dashboard.core import fs_rev
from agent.dashboard.core import md_pdf
from agent.dashboard.core.paths import PATHS
from agent.lib import doc_locate
from agent.lib.dashboard_url import dashboard_url

_log = logging.getLogger(__name__)


class FsEntry(BaseModel):
    name: str
    path: str
    is_dir: bool
    size: int | None


class FsRelated(BaseModel):
    id: str
    title: str
    predicate: str
    incoming: bool


class FsMarker(BaseModel):
    id: str
    kind: str
    status: str
    weight: str | None
    summary: str
    also: list[str]
    tags: list[str]
    rationale: list[str]
    applies: list[str]
    related: list[FsRelated]


class FsBanner(BaseModel):
    kind: Literal["followup", "report", "inbox-message"]
    status: str | None
    subject: str | None
    track: str | None
    trigger: str | None
    sender: str | None
    message_kind: str | None


class FsField(BaseModel):
    key: str
    value: str


class FsRev(BaseModel):
    """The commit a file is shown at (?rev=, design 8.3): the banner's facts."""
    commit: str
    short: str
    date: str
    current: bool
    current_url: str


class FsNode(BaseModel):
    path: str
    name: str
    type: Literal["folder", "markdown", "raw", "code", "image", "video", "audio", "binary"]
    preview_url: str | None
    # image: where the file's bytes are served (GET /api/v1/fs/raw)
    image_url: str | None = None
    # video, audio: where the player streams the bytes (GET /api/v1/fs/stream)
    media_url: str | None = None
    media_type: str | None = None
    # an .html/.htm file: where the sandboxed Rendered view loads it (GET /api/v1/fs/html/<path>)
    html_url: str | None = None
    # every file: its size in bytes and where the Download button fetches
    # it (GET /api/v1/fs/stream?download=1), plus the sha256 the drop
    # manifest recorded when the file is in a finished drop
    size: int | None = None
    download_url: str | None = None
    sha256: str | None = None
    # folder
    entries: list[FsEntry] | None = None
    listable: bool = True
    # folder, paged (LR4): how many entries the folder shows in all, where
    # this page starts, and the row of `keep` when it falls outside the page
    total: int | None = None
    offset: int = 0
    kept: FsEntry | None = None
    kept_index: int | None = None
    # file shown as of a commit (?rev=)
    rev: FsRev | None = None
    # file
    marker: FsMarker | None = None
    banner: FsBanner | None = None
    truncated: bool = False
    frontmatter: list[FsField] | None = None
    body_html: str | None = None
    text: str | None = None
    language: str | None = None
    label: str | None = None
    highlighted: bool = False
    lines: list[list[list[str]]] | None = None


class FsBind(BaseModel):
    """One end of a scry bind, seen from the file on the page."""
    #: "out": the bind is written in this file. "in": it points here.
    dir: Literal["out", "in"]
    line: int                # in this file
    other_path: str          # "" when there is no page to open
    other_line: int
    title: str               # the other end's heading or file name
    target: str              # the scry ID the bind names
    fragment: str
    comment: str
    local: str               # the bind's own local ID
    broken: bool             # nothing has the target ID


class FsBinds(BaseModel):
    path: str
    binds: list[FsBind]


class FsDates(BaseModel):
    """When a file was created and last changed (core/file_dates.py).

    Times are ISO 8601 UTC. A source is "git" (a commit's author date)
    or "file" (the file system's time); a date nobody knows is null.
    """
    path: str
    created: str | None
    created_source: Literal["git", "file"] | None
    updated: str | None
    updated_source: Literal["git", "file"] | None


class FsFind(BaseModel):
    """Names under the root that hold the asked text (core.find_names):
    the tree's search field. `matches` holds at most `limit` rows, shallow
    first; `total` counts every match; `indexed` is how many names the
    server's index of the tree holds."""
    query: str
    matches: list[FsEntry]
    total: int
    truncated: bool
    indexed: int


class FsMoved(BaseModel):
    """Where the message of an inbox path that is gone can be read now."""
    #: The message's page: /t/<track>/cm/<file>.
    href: str


class ScryMatch(BaseModel):
    path: str
    href: str


class ScryTarget(BaseModel):
    id: str
    path: str                # "" when several files hold the ID (matches)
    fragment: str | None
    href: str
    found_by_search: bool = False   # the index could not place it (question 1083)
    matches: list[ScryMatch] = []


def fs_href(path: str, fragment: str | None = None) -> str:
    """The page URL of a path in the explorer."""
    return "/fs/" + quote(path.lstrip("/")) + (f"#{quote(fragment)}" if fragment else "")


def _doc_by_id(root, scry_id: str) -> dict:
    """The index row for an ID, from the database only (no file search)."""
    db = _dr._scry_db(root)
    if not db.exists():
        return {}
    try:
        with sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=1.0) as con:
            con.row_factory = sqlite3.Row
            row = con.execute("SELECT id, kind, status, summary FROM scry__doc WHERE id = ? LIMIT 1",
                              (scry_id,)).fetchone()
            return dict(row) if row else {}
    except sqlite3.Error:
        return {}


def _texts(v) -> list[str]:
    if not v:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [str(v)]


def _tags(v) -> list[str]:
    if isinstance(v, str):
        try:
            v = json.loads(v)
        except ValueError:
            v = [t.strip() for t in v.split(",") if t.strip()]
    return _texts(v)


def _slug_title(scry_id: str) -> str:
    slug = scry_id.split(".")[-1].split("~")[0] if "." in scry_id else scry_id
    return slug.replace("-", " ").replace("_", " ")


def _marker(root, rel: str, p, text: str | None) -> FsMarker | None:
    """The marker card (FR9): the index row for this path, else the marker."""
    fields = core.marker_fields(text) if text else {}
    doc = _dr._scry_lookup_path(root, rel) or {}
    if not doc:
        peek = text[:4096] if text is not None else ""
        m = core.MARKER_ID_RE.search(peek) if "@scry.entry" in peek else None
        sid = str(fields.get("id") or (m.group(1) if m else ""))
        if sid:
            doc = _doc_by_id(root, sid)
    if not doc and not fields:
        return None
    sid = str(doc.get("id") or fields.get("id") or "")
    summary = str(doc.get("summary") or fields.get("summary") or "").strip()
    also: list[str] = []
    cut = summary.find("Also:")
    if cut != -1:
        also = [k.strip() for k in summary[cut + 5:].split(",") if k.strip()]
        summary = summary[:cut].strip()
    weight = fields.get("weight")
    related = []
    for r in (_dr._scry_relations(root, sid) if sid else []):
        outgoing = r["from_id"] == sid
        other = r["to_id"] if outgoing else r["from_id"]
        related.append(FsRelated(id=other, title=_slug_title(other),
                                 predicate=r["predicate"], incoming=not outgoing))
    return FsMarker(id=sid, kind=str(doc.get("kind") or fields.get("kind") or ""),
                    status=str(doc.get("status") or fields.get("status") or ""),
                    weight=None if weight in (None, "") else str(weight),
                    summary=summary, also=also, tags=_tags(fields.get("tags")),
                    rationale=_texts(fields.get("rationale")), applies=_texts(fields.get("applies")),
                    related=related)


def _size(p) -> int | None:
    try:
        return p.stat().st_size
    except OSError:
        return None


def _drop_sha256(p) -> str | None:
    """The sha256 the drop manifest recorded for a file of a finished drop."""
    try:
        parts = p.resolve().relative_to(PATHS.drops.resolve()).parts
    except (OSError, ValueError):
        return None
    if len(parts) != 2 or not parts[0].isdigit():
        return None
    rec = _drops.drop_record(PATHS.drops, PATHS.drops_manifest, int(parts[0]))
    if not rec or rec.get("incomplete"):
        return None
    for f in rec.get("files") or []:
        if isinstance(f, dict) and f.get("name") == parts[1]:
            sha = str(f.get("sha256") or "").strip().lower()
            return sha if len(sha) == 64 else None
    return None


def _value(v) -> str:
    return v if isinstance(v, str) else json.dumps(v, default=str)


def _rev_info(rel: str, at: fs_rev.FileAtRev) -> FsRev:
    return FsRev(commit=at.commit, short=at.short, date=at.date, current=at.current,
                 current_url=fs_href(rel))


def build_router(require_user, render_md: Callable[[str], str]) -> APIRouter:
    router = APIRouter()

    def read_at_rev(rel: str, name: str, p, at: fs_rev.FileAtRev, raw: bool) -> FsNode:
        # A file as it was in a commit: text only, in the same forms as the
        # current file. Images, media and binary files are not drawn from
        # the working tree (that would be the wrong version), so they are
        # the binary stub under the banner.
        suffix = p.suffix.lower()
        text, truncated = (None, False)
        if suffix not in core.BINARY_EXTS and suffix not in core.IMAGE_EXTS \
                and suffix not in core.MEDIA_TYPES:
            text, truncated = fs_rev.decode(at.data)
        marker = _marker(PATHS.root, rel, p, text) if at.current else None
        base = dict(path=rel, name=name, preview_url=None, marker=marker, banner=None,
                    truncated=truncated, size=len(at.data), rev=_rev_info(rel, at))
        if text is None:
            return FsNode(type="binary", **base)
        if suffix == ".md" and raw:
            return FsNode(type="raw", text=text, **base)
        if suffix == ".md":
            fm, body, first = core.markdown_parts(text)
            with core_binds.source_lines(first):
                html = render_md(body)
            return FsNode(type="markdown", body_html=html,
                          frontmatter=[FsField(key=str(k), value=_value(v)) for k, v in fm.items()] or None,
                          **base)
        return FsNode(type="code", **core.code_lines(text, suffix), **base)

    @router.get("/fs", response_model=FsNode, operation_id="get_fs_node",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such file or folder"}})
    def get_fs_node(request: Request, path: str = "", raw: bool = False,
                    limit: int | None = Query(None, ge=1, le=5000),
                    offset: int = Query(0, ge=0),
                    keep: str | None = None,
                    rev: str | None = None,
                    _email: str = Depends(require_user)):
        root = PATHS.root
        found = core.resolve(root, path)
        if found is None:
            row = doc_locate.moved_to(root, path.strip("/"))
            raise ApiError(404, "not_found", f"Moved to {row.new}, which is not here to open."
                           if row else "No such file or folder.")
        p, rel = found
        name = p.name or "root"
        at = None
        if rev is not None:
            try:
                at = fs_rev.read_at(p, rev)
            except fs_rev.RevError as e:
                raise ApiError(e.status, "bad_request" if e.status == 400 else "not_found",
                               e.message) from None

        def read() -> FsNode:
            if at is not None:
                return read_at_rev(rel, name, p, at, raw)
            if p.is_dir():
                page = core.page_folder(p, doc_locate.tree_of(root, p), limit=limit,
                                        offset=offset, keep=keep)
                kept = page["kept"] if page else None
                return FsNode(path=rel, name=name, type="folder",
                              preview_url=core.preview_url(rel, True) if rel else None,
                              entries=[FsEntry(**e) for e in (page["entries"] if page else [])],
                              listable=page is not None,
                              total=page["total"] if page else None,
                              offset=page["offset"] if page else 0,
                              kept=FsEntry(**kept) if kept else None,
                              kept_index=page["kept_index"] if page else None)
            suffix = p.suffix.lower()
            got = core.read_text(p)
            text, truncated = got if got else (None, False)
            marker = _marker(root, rel, p, text)
            scry_kind = (marker.kind if marker else "").strip()
            b = core.banner(rel, text or "", scry_kind)
            base = dict(path=rel, name=name, preview_url=core.preview_url(rel, False),
                        marker=marker, banner=FsBanner(**b) if b else None, truncated=truncated,
                        size=_size(p), download_url=core.stream_url(rel, download=True),
                        sha256=_drop_sha256(p))
            if suffix in core.IMAGE_EXTS:
                return FsNode(type="image", image_url=core.image_url(rel), **base)
            if suffix in core.MEDIA_TYPES:
                kind = "video" if suffix in core.VIDEO_TYPES else "audio"
                return FsNode(type=kind, media_url=core.stream_url(rel),
                              media_type=core.MEDIA_TYPES[suffix], **base)
            if text is None:
                return FsNode(type="binary", **base)
            if suffix == ".md" and raw:
                return FsNode(type="raw", text=text, **base)
            if suffix == ".md":
                fm, body, first = core.markdown_parts(text)
                with core_binds.source_lines(first):
                    html = render_md(body)
                return FsNode(type="markdown", body_html=html,
                              frontmatter=[FsField(key=str(k), value=_value(v)) for k, v in fm.items()] or None,
                              **base)
            if suffix in core.HTML_EXTS:
                base["html_url"] = core.html_url(rel)
            return FsNode(type="code", **core.code_lines(text, suffix), **base)

        parts = ["fs", rel, "raw" if raw else "", str(p), file_fingerprint([p]),
                 str(limit), str(offset), keep or "", at.commit if at else ""]
        return conditional_json(request, parts, read)

    @router.get("/fs/dates", response_model=FsDates, operation_id="get_fs_dates",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such file or folder"}})
    def get_fs_dates(request: Request, path: str = "", _email: str = Depends(require_user)):
        # Its own request: the git calls behind it take up to a second or
        # two the first time, and the file body does not wait for them.
        found = core.resolve(PATHS.root, path)
        if found is None:
            raise ApiError(404, "not_found", "No such file or folder.")
        p, rel = found

        def read() -> FsDates:
            return FsDates(path=rel, **file_dates.file_dates(p))

        return conditional_json(request, ["fs-dates", rel, str(p), file_dates.version(p)], read)

    @router.get("/fs/binds", response_model=FsBinds, operation_id="get_fs_binds",
                responses={404: {"description": "No such file"}})
    def get_fs_binds(path: str = "", _email: str = Depends(require_user)):
        # Its own request, as the dates are: the first one in a minute
        # searches the repository for marker lines.
        root = PATHS.root
        found = core.resolve(root, path)
        if found is None or found[0].is_dir():
            raise ApiError(404, "not_found", "No such file.")
        p, rel = found
        got = core.read_text(p) if core.opens_as_text(p) else None
        if got is None:
            return FsBinds(path=rel, binds=[])
        text = got[0]
        marker = _marker(root, rel, p, text)
        rows = core_binds.file_binds(
            root, _dr._scry_db(root), rel, text, marker.id if marker else "",
            lambda other: core.resolve(root, other) is not None)
        return FsBinds(path=rel, binds=[FsBind(**r) for r in rows])

    @router.get("/fs/moved", response_model=FsMoved, operation_id="get_fs_moved",
                responses={404: {"description": "The path is not a moved inbox message"}})
    def get_fs_moved(path: str = "", _email: str = Depends(require_user)):
        # A link to agent/runtime/tracks/<track>/inbox/<file>.md dies when
        # routing moves the file, within seconds of the send. The Files
        # page asks here before it says "Not found" for that path shape
        # (bug 1cb5f1f8). Any other path, and a message nobody finds, is 404.
        from agent.dashboard.api import track_models  # noqa: PLC0415

        href = track_models.moved_inbox_href(PATHS.root, path)
        if href is None:
            raise ApiError(404, "not_found", "No such file or folder.")
        return FsMoved(href=href)

    @router.get("/fs/raw", operation_id="get_fs_raw", response_class=FileResponse,
                responses={200: {"description": "The bytes of an image file",
                                 "content": {"image/*": {"schema": {"type": "string", "format": "binary"}}}},
                           404: {"description": "No such image file"}})
    def get_fs_raw(path: str = "", _email: str = Depends(require_user)):
        # The bytes of an image file, for the <img> on the Files page.
        # Same path guard as the page (core.resolve), and only the image
        # types the page names: this address reads no file the page
        # could not already show, and nothing that is not an image.
        found = core.resolve(PATHS.root, path)
        if found is None:
            raise ApiError(404, "not_found", "No such image file.")
        p, _rel = found
        media = core.IMAGE_TYPES.get(p.suffix.lower())
        if media is None or not p.is_file():
            raise ApiError(404, "not_found", "No such image file.")
        return FileResponse(p, media_type=media, filename=p.name,
                            content_disposition_type="inline", headers=dict(core.IMAGE_HEADERS))

    @router.get("/fs/html/{path:path}", operation_id="get_fs_html", response_class=FileResponse,
                responses={200: {"description": "An HTML page, or a file beside it, for the sandboxed Rendered view",
                                 "content": {"text/html": {"schema": {"type": "string"}}}},
                           404: {"description": "No such file"}})
    def get_fs_html(path: str, _email: str = Depends(require_user)):
        # The Rendered view's frame loads this address. The path is part of the
        # URL, so a relative src="style.css" in the page resolves to the file
        # beside it. Same path guard as the page (core.resolve); only web types
        # (core.HTML_ASSET_TYPES) and no dotfiles; every answer carries the
        # sandbox policy (core.HTML_VIEW_HEADERS), never allow-same-origin.
        found = core.resolve(PATHS.root, path)
        if found is None or not found[0].is_file() or found[0].name.startswith("."):
            raise ApiError(404, "not_found", "No such file.")
        p, _rel = found
        media = core.HTML_ASSET_TYPES.get(p.suffix.lower())
        if media is None:
            raise ApiError(404, "not_found", "No such file.")
        return FileResponse(p, media_type=media, content_disposition_type="inline",
                            headers=dict(core.HTML_VIEW_HEADERS))

    stream_responses = {200: {"description": "The whole file",
                              "content": {"application/octet-stream": {"schema": {"type": "string", "format": "binary"}}}},
                        206: {"description": "The byte range a Range header asked for"},
                        404: {"description": "No such file"},
                        416: {"description": "The range is outside the file"}}

    @router.get("/fs/stream", operation_id="stream_fs_file", response_class=FileResponse,
                responses=stream_responses)
    def stream_fs_file(path: str = "", download: bool = False, _email: str = Depends(require_user)):
        # The bytes of one file, streamed from disk in pieces and never
        # loaded whole. Range requests get 206 partial content, so a phone
        # can play and seek a large video, and the Download button can
        # fetch a large file as a series of chunks. Same path guard as the
        # page (core.resolve): the secrets folder and .env files are 404.
        # Without `download`, only a video or audio file is answered, under
        # its own type and inline; with it, any file goes as an attachment.
        found = core.resolve(PATHS.root, path)
        if found is None or not found[0].is_file():
            raise ApiError(404, "not_found", "No such file.")
        p, _rel = found
        media = core.MEDIA_TYPES.get(p.suffix.lower())
        if download:
            return FileResponse(p, media_type="application/octet-stream", filename=p.name,
                                content_disposition_type="attachment", headers=dict(core.STREAM_HEADERS))
        if media is None:
            raise ApiError(404, "not_found", "No such file.")
        return FileResponse(p, media_type=media, filename=p.name,
                            content_disposition_type="inline", headers=dict(core.STREAM_HEADERS))

    @router.get("/fs/pdf", operation_id="get_fs_pdf", response_class=Response,
                responses={200: {"description": "The Markdown file as a PDF",
                                 "content": {"application/pdf": {"schema": {"type": "string", "format": "binary"}}}},
                           404: {"description": "No such Markdown file"},
                           503: {"description": "Another PDF is being made"}})
    def get_fs_pdf(path: str = "", _email: str = Depends(require_user)):
        # A Markdown file drawn as the file page draws it, printed to PDF.
        # Same login and path guard as the raw download (fs/stream).
        found = core.resolve(PATHS.root, path)
        if found is None or not found[0].is_file() or found[0].suffix.lower() != ".md":
            raise ApiError(404, "not_found", "No such Markdown file.")
        p, rel = found
        page = md_pdf.file_page(PATHS.root, p, rel, render_md, dashboard_url(PATHS.root))
        try:
            data = md_pdf.render_pdf(page, p.name)
        except md_pdf.PdfBusy as e:
            raise ApiError(503, "unavailable", str(e)) from None
        except Exception:
            _log.exception("PDF render failed for %s", rel)
            raise ApiError(500, "render_failed", "Could not make the PDF.") from None
        headers = dict(core.STREAM_HEADERS)
        headers["Content-Disposition"] = f"attachment; filename*=utf-8''{quote(p.stem + '.pdf', safe='')}"
        return Response(data, media_type="application/pdf", headers=headers)

    @router.get("/fs/find", response_model=FsFind, operation_id="find_fs_names")
    def find_fs_names(q: str = Query("", max_length=200),
                      limit: int = Query(200, ge=1, le=1000),
                      _email: str = Depends(require_user)) -> FsFind:
        # The tree's search field (originator request, 2026-12-18): file
        # and folder names anywhere under the root, folders the tree has
        # not loaded included. Not a conditional GET: the index is rebuilt
        # once a minute, and an answer is a few kilobytes.
        got = core.find_names(PATHS.root, q, limit=limit)
        return FsFind(query=q, matches=[FsEntry(**m) for m in got["matches"]],
                      total=got["total"], truncated=got["truncated"], indexed=got["indexed"])

    @router.get("/scry/{scry_id:path}", response_model=ScryTarget, operation_id="resolve_scry_id",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such scry ID"}})
    def resolve_scry_id(request: Request, scry_id: str, _email: str = Depends(require_user)):
        root = PATHS.root
        sid, _, sub = scry_id.partition("/")
        if not core.SCRY_ID_RE.match(sid):
            raise ApiError(404, "not_found", "No such scry ID.")
        doc = _dr._scry_lookup_id(root, sid)
        current = ((doc or {}).get("current_path") or "").lstrip("/")
        fragment = sub or None
        found: list[str] = []
        # The index's path, or where that file is now (moved to the code repo).
        here = doc_locate.locate(root, current) if current else None
        if here is not None:
            current = here.rel
        else:
            found = scry_search.search(root, sid).paths
            if not found:
                raise ApiError(404, "not_found", "No such scry ID.")
            current = found[0] if len(found) == 1 else ""

        def href(path: str) -> str:
            url = fs_href(path, fragment)
            if not found:
                return url
            base, mark, frag = url.partition("#")
            return f"{base}?found=search{mark}{frag}"

        def read() -> ScryTarget:
            many = [ScryMatch(path=x, href=href(x)) for x in found] if len(found) > 1 else []
            return ScryTarget(id=sid, path=current, fragment=fragment,
                              href=href(current) if current else "",
                              found_by_search=bool(found), matches=many)

        return conditional_json(request, ["scry", sid, current, fragment or "", *found], read)

    return router
