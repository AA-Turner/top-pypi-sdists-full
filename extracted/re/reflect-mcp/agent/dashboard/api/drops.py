# @scry.entry
# id: code.dashboard-api-drops~5aa24638
# kind: code
# status: active
# weight: 0.65
# tags: ["topic:dashboard", "dashboard", "topic:api", "api", "topic:drops",
#        "drops", "topic:files", "files", "topic:react-migration",
#        "react-migration", "scope:reflect-mcp", "reflect-mcp"]
# summary: >
#   GET /api/v1/drops and GET /api/v1/drops/{n} (React migration unit P8,
#   design 5.6 rows 37 and 41; spec.reflect-dashboard-files~b8005420 FR1,
#   FR5). The list returns {items, next_cursor, total}: every drop,
#   highest number first, unfinished ones included (incomplete: true),
#   each with its number, the four-digit id used in /files/<id>, the note,
#   the creation time as ISO UTC, the file count and the first six files
#   for thumbnails. One drop returns the same fields with every file.
#   Each file carries name, mime, size_bytes, is_image and href (the
#   bytes route /files/<id>/<name>, which stays a server route). {n} takes
#   "12" or "0012"; anything else is 404. Both are conditional GETs. Also
#   holds the response models of the three upload calls that keep their
#   legacy paths (POST /files/new, PUT /files/{n}/{filename}, POST
#   /files/{n}/done), which app.py attaches so they appear in the schema.
#   Also: drops api, drop list json, drop detail json, DropReserved,
#   StoredFile, DropFinished, upload response models, incomplete drop api.
#   Each file also carries sha256 (as recorded; "" for an unfinished drop)
#   and download_url, the Range route GET /api/v1/fs/stream?download=1
#   the chunked Download button fetches (2026-12-19). Also: drop download
#   url, drop sha256, chunked drop download. POST /api/v1/drops/{n}/note
#   (login required) sets a drop's note; the Inbox reply and Channel boxes
#   call it after a send so the drop's note is the sent message
#   (2026-12-19). Also: set drop note, drop description, DropNote.
# rationale: >
#   The React Files page and drop page read only through these endpoints;
#   the model is core/drops.py, shared with the legacy pages.
# applies: >
#   adding a field to a drop, changing drop list paging, debugging a 404
#   from /api/v1/drops/{n}, typing an upload call in the React client
# seeded_questions:
#   - "What does GET /api/v1/drops return?"
#   - "How does the React Files page list drops?"
#   - "upload call response models files new done"
# @scry.entry.end
# @scry.bind p8 design.reflect-dashboard-react-migration~5ce94ef1 section 5.6, rows 37 to 41
"""/api/v1/drops: the drop list and one drop."""
from __future__ import annotations

import datetime as dt
from urllib.parse import quote

from fastapi import APIRouter, Depends, Query, Request
from pydantic import BaseModel

from agent.dashboard.api.http import ApiError, conditional_json
from agent.dashboard.core import drops as core
from agent.dashboard.core.paths import PATHS


class DropFile(BaseModel):
    name: str
    mime: str
    size_bytes: int
    is_image: bool
    href: str
    # The sha256 recorded when the file was stored ("" for an unfinished
    # drop), and where the Download button fetches it in chunks (Range
    # requests to GET /api/v1/fs/stream?download=1).
    sha256: str = ""
    download_url: str = ""


class Drop(BaseModel):
    drop: int
    id: str
    note: str
    created_at: str | None
    incomplete: bool
    file_count: int
    files: list[DropFile]


class DropList(BaseModel):
    items: list[Drop]
    next_cursor: str | None = None
    total: int


# The three upload calls keep their paths (design 5.1); app.py attaches
# these so they appear in the schema.
class DropReserved(BaseModel):
    drop: int


class StoredFile(BaseModel):
    name: str
    size: int
    mime: str
    sha256: str


class DropFinished(BaseModel):
    drop: int
    files: int


# Resumable chunked upload (no size cap, 2026-12-19): POST
# /files/{n}/uploads opens a session, PUT /files/{n}/uploads/{id}?offset=
# appends one chunk, GET reads where it stands, DELETE drops it.
class UploadStart(BaseModel):
    name: str
    size: int


class UploadSession(BaseModel):
    upload_id: str
    name: str
    size: int
    received: int
    chunk_max: int
    file: StoredFile | None = None


class UploadCancelled(BaseModel):
    cancelled: bool


class DropNote(BaseModel):
    """POST /api/v1/drops/{n}/note: the drop's new note."""
    note: str


def _iso(text: str) -> str | None:
    """A stored creation time as ISO 8601 UTC, or None when unreadable."""
    try:
        when = dt.datetime.fromisoformat(str(text))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _drop(rec: dict, limit: int | None = None) -> Drop:
    n = int(rec.get("drop") or 0)
    ident = f"{n:04d}"
    files = [f for f in (rec.get("files") or []) if isinstance(f, dict) and f.get("name")]
    shown = files if limit is None else files[:limit]
    return Drop(
        drop=n, id=ident, note=str(rec.get("note") or ""),
        created_at=_iso(rec.get("created_at") or ""),
        incomplete=bool(rec.get("incomplete")), file_count=len(files),
        files=[DropFile(name=str(f["name"]), mime=str(f.get("mime") or ""),
                        size_bytes=int(f.get("size_bytes") or 0),
                        is_image=str(f.get("mime") or "") in core.INLINE_TYPES,
                        href=f"/files/{ident}/{quote(str(f['name']))}",
                        sha256=str(f.get("sha256") or ""),
                        download_url=("/api/v1/fs/stream?path="
                                      + quote(f"agent/drops/{ident}/{f['name']}", safe="/")
                                      + "&download=1")) for f in shown])


def build_router(require_user) -> APIRouter:
    router = APIRouter()

    @router.get("/drops", response_model=DropList, operation_id="list_drops",
                responses={304: {"description": "Not modified"}})
    def list_drops(request: Request, cursor: str = "", limit: int = Query(100, ge=1, le=500),
                   _email: str = Depends(require_user)):
        drops, manifest = PATHS.drops, PATHS.drops_manifest
        try:
            offset = max(0, int(cursor)) if cursor else 0
        except ValueError:
            raise ApiError(422, "invalid_request", "cursor: not a cursor from this endpoint")

        def read() -> DropList:
            records = core.list_drops(drops, manifest)
            chunk = records[offset:offset + limit]
            nxt = str(offset + limit) if offset + limit < len(records) else None
            return DropList(items=[_drop(r, core.THUMBS) for r in chunk], next_cursor=nxt,
                            total=len(records))

        parts = ["drops", str(offset), str(limit), *core.fingerprint(drops, manifest)]
        return conditional_json(request, parts, read)

    @router.get("/drops/{n}", response_model=Drop, operation_id="get_drop",
                responses={304: {"description": "Not modified"},
                           404: {"description": "No such drop"}})
    def get_drop(request: Request, n: str, _email: str = Depends(require_user)):
        drops, manifest = PATHS.drops, PATHS.drops_manifest
        num = core.parse_drop_number(n)
        if num is None or not (drops / f"{num:04d}").is_dir():
            raise ApiError(404, "not_found", "No such drop.")

        def read() -> Drop:
            rec = core.drop_record(drops, manifest, num)
            if rec is None:
                raise ApiError(404, "not_found", "No such drop.")
            return _drop(rec)

        return conditional_json(request, ["drop", *core.fingerprint(drops, manifest, num)], read)

    @router.post("/drops/{n}/note", response_model=Drop, operation_id="set_drop_note",
                 responses={404: {"description": "No such drop"}})
    def set_drop_note(n: str, body: DropNote, _email: str = Depends(require_user)):
        """Set a drop's note. A message box calls it when a message is sent
        with a drop attached, so the drop's note is the message (originator,
        2026-12-19). An empty note is refused and the note is left as it is."""
        num = core.parse_drop_number(n)
        if num is None:
            raise ApiError(404, "not_found", "No such drop.")
        if not body.note.strip():
            raise ApiError(422, "invalid_request", "note: empty")
        rec = core.set_note(PATHS.drops, PATHS.drops_manifest, num, body.note)
        if rec is None:
            raise ApiError(404, "not_found", "No such drop.")
        return _drop(rec)

    return router
