"""Vault file browser — filesystem browsing + management rooted at `root_dir`.

Powers the Sidebar's Files mode and the /files page. Read endpoints:

- ``GET /api/vault/browse?path=`` — list immediate children of a directory.
- ``GET /api/vault/browse/read?path=`` — stream a file for preview.

Management endpoints (owner ask 2026-08-15 — "standard functions"):

- ``POST /api/vault/browse/mkdir``   · ``POST .../rename`` · ``POST .../move``
- ``POST /api/vault/browse/trash``   → moves into ``agntspace/.trash/``, NEVER unlinks
- ``GET  /api/vault/browse/trash``   · ``POST .../trash/restore``
- ``DELETE /api/vault/browse/trash/{trash_id}`` → the ONLY permanent delete
- ``POST /api/vault/browse/upload``  (multipart)

The engine is :mod:`agntspace.vault.file_ops`; this layer authorizes,
executes, and emits the Rule-13 activity event.

Security posture:

* Every requested path is resolved against ``root_dir`` and must stay inside
  it — this blocks both ``..`` traversal and symlink escape (we compare the
  *resolved* path, which follows symlinks, against the resolved root). The
  write half uses the SAME resolver (``file_ops.resolve_inside``) on every
  branch (threat-model §9.9.1).
* ``agntspace/`` (identity, memory, the trash itself) is refused as a
  target: it is the agent's own state, and taking it apart from the file
  browser would be a factory reset by accident.
* Delete honours the contract's ``block: delete_vault_file`` structurally:
  the browser bins, a human empties the bin. Emptying is deliberately given
  no ``ROUTE_CONTRACT_MAP`` action, so it is unreachable by the agent — the
  contract-blocked action is not routed around, it simply has no agent path.
* Preview reads cap text at 8 MiB; anything larger OR any binary MIME is
  returned as ``{binary: true}`` so the UI falls through to the existing
  ``/api/wiki/open-file`` OS-handler.
* Dotfiles / dotdirs are listed but the top-level listing hides the
  ``.git`` folder (noisy) — users can still navigate in explicitly.
"""

from __future__ import annotations

import logging
import mimetypes
from datetime import UTC, datetime
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel

from agntspace.infra.sync_offload import run_sync_service

log = logging.getLogger(__name__)

router = APIRouter(prefix="/vault/browse", tags=["vault-browse"])

# 8 MiB preview cap for text reads. Larger files fall through to OS-open.
_MAX_TEXT_PREVIEW_BYTES = 8 * 1024 * 1024

# MIME prefixes we'll inline-preview as text. Everything else = binary.
# These are IANA-registered technical identifiers, not content policy — the
# same extension means the same thing in Swedish, Japanese, or Swahili. Not
# strategy, so they stay in code.
_TEXT_MIME_PREFIXES = ("text/",)  # arch:deterministic — IANA MIME prefix, language-independent
_TEXT_MIME_EXACT = frozenset({  # arch:deterministic — IANA-registered MIME types, language-independent technical identifiers
    "application/json",
    "application/yaml",
    "application/x-yaml",
    "application/xml",
    "application/javascript",
    "application/x-javascript",
    "application/x-toml",
    "application/x-python",
})
# Known-text extensions (mimetypes sometimes misses these).
_TEXT_EXTENSIONS = frozenset({  # arch:deterministic — file-format technical identifiers (not strategy)
    ".md", ".markdown", ".txt", ".log", ".csv", ".tsv",
    ".json", ".jsonl", ".ndjson", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf",
    ".py", ".js", ".ts", ".tsx", ".jsx", ".vue", ".svelte",
    ".css", ".scss", ".sass", ".less",
    ".html", ".htm", ".xml", ".svg",
    ".sh", ".bash", ".zsh", ".fish", ".ps1",
    ".rs", ".go", ".rb", ".php", ".java", ".c", ".h", ".cpp", ".hpp",
    ".sql", ".graphql", ".gql",
    ".env", ".gitignore", ".editorconfig", ".prettierrc",
    ".vtt", ".srt",
})
_IMAGE_MEDIA_TYPES = {  # arch:deterministic — preview capability by format, independent of host MIME registry
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".webp": "image/webp", ".bmp": "image/bmp",
    ".svg": "image/svg+xml", ".ico": "image/x-icon", ".tif": "image/tiff",
    ".tiff": "image/tiff", ".avif": "image/avif", ".heic": "image/heic",
    ".heif": "image/heif",
}
_IMAGE_EXTENSIONS = frozenset(_IMAGE_MEDIA_TYPES)
# Formats the browser can embed with its own viewer. Served as bytes only when
# the caller asks (`raw=1`), so the JSON preview contract is unchanged for
# every other caller.
_EMBEDDABLE_MEDIA_TYPES = {  # arch:deterministic — file-format technical identifiers (not strategy)
    ".pdf": "application/pdf",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".m4v": "video/mp4",
    ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".aac": "audio/aac",
}

# Subdirectories hidden from top-level listings (user can navigate in if they
# really want — just not by default because they're noisy).
_TOP_LEVEL_HIDDEN = frozenset({".git"})


class BrowseEntry(BaseModel):
    name: str
    path: str          # logical path relative to root_dir (forward slashes)
    kind: str          # "dir" | "file"
    size: int          # bytes (0 for directories)
    modified: str      # ISO-8601 UTC
    is_hidden: bool    # starts with "."


class BrowseListing(BaseModel):
    root: str          # absolute resolved root_dir (for display)
    path: str          # logical path of the listed directory ("" = root)
    parent: str | None # parent's logical path (None at root)
    entries: list[BrowseEntry]


def _root_dir(request: Request) -> Path:
    """Return the resolved vault root. Raises 500 if settings aren't wired."""
    settings = getattr(request.app.state, "settings", None)
    if settings is None or not getattr(settings, "root_dir", None):
        raise HTTPException(status_code=500, detail="Vault root not configured")
    return Path(settings.root_dir).expanduser().resolve()


def _resolve_safe(root: Path, rel: str) -> Path:
    """Resolve ``rel`` against ``root`` and ensure the result stays inside.

    Blocks both ``..`` traversal (Path.resolve collapses it) and symlink
    escape (Path.resolve follows symlinks, so the comparison catches a
    symlink that points outside the root).
    """
    # Normalize: strip leading slashes, convert backslashes, drop empty segs.
    rel = (rel or "").replace("\\", "/").strip("/")
    candidate = (root / rel).resolve() if rel else root
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Path escapes vault root") from exc
    return candidate


def _resolve_target(request: Request, root: Path, rel: str) -> Path:
    """The file or folder a browse READ names, physical or logical.

    The /files tree sends physical root-relative paths
    (``agntspace-knowledge/…``). The agent and its tools speak logical ones
    (``knowledge/…``), and the file links it gives in chat
    (``/files?path=knowledge/…``) arrive here too. A physical path that exists
    wins, so a user's own folder named ``projects`` is never shadowed;
    otherwise a logical prefix maps through ``VaultPaths``, and the mapped path
    is confined again against this root.
    """
    target = _resolve_safe(root, rel)
    if target.exists():
        return target
    norm = (rel or "").replace("\\", "/").strip("/")
    paths = getattr(request.app.state, "vault_paths", None)
    if paths is None:
        from agntspace.vault.paths import VaultPaths

        paths = VaultPaths(root)
    if not norm or not paths.has_logical_prefix(norm):
        return target
    from agntspace.infra.path_security import PathEscape

    try:
        mapped = paths.resolve(norm).resolve()
        mapped.relative_to(root)
    except (PathEscape, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Path escapes vault root") from exc
    return mapped


def _private(request: Request, root: Path, target: Path, *, tree: bool = False) -> bool:
    from agntspace.api.private_access import direct_owner
    from agntspace.security.vault_privacy import reserved_private, strict_enabled
    from agntspace.vault.paths import VaultPaths
    from agntspace.vault.reader import private_trash_entry

    if reserved_private(_to_logical(root, target)):
        return True
    gate = getattr(request.app.state, "contract", None)
    if gate is not None and target.name.casefold() == "contract.md" and not direct_owner(request):
        return True
    if gate is None or not strict_enabled(gate.rules):
        return private_trash_entry(root, target)
    paths = getattr(request.app.state, "vault_paths", None) or VaultPaths(root)
    return gate.is_strictly_private(paths.to_logical(target.resolve()), tree=tree) is True


def _to_logical(root: Path, absolute: Path) -> str:
    """Convert absolute path back to forward-slash relative path."""
    try:
        rel = absolute.relative_to(root)
    except ValueError:
        return ""
    s = str(rel).replace("\\", "/")
    return "" if s == "." else s


def _iso_utc(ts: float) -> str:
    return datetime.fromtimestamp(ts, tz=UTC).isoformat()


def _is_probably_text(path: Path) -> bool:
    ext = path.suffix.lower()
    if ext in _TEXT_EXTENSIONS:
        return True
    if ext in _IMAGE_EXTENSIONS:
        return False
    mime, _ = mimetypes.guess_type(str(path))
    if not mime:
        # Unknown type: peek at first KB, treat as text if no NUL bytes.
        try:
            with path.open("rb") as f:
                chunk = f.read(4096)
            return b"\x00" not in chunk
        except OSError:
            return False
    if any(mime.startswith(p) for p in _TEXT_MIME_PREFIXES):
        return True
    return mime in _TEXT_MIME_EXACT


def _is_image(path: Path) -> bool:
    return path.suffix.lower() in _IMAGE_MEDIA_TYPES


@router.get("")
async def list_directory(request: Request, path: str = "") -> BrowseListing:
    """List immediate children of a directory. Empty path = vault root."""
    root = _root_dir(request)
    target = _resolve_target(request, root, path)
    if _private(request, root, target):
        raise HTTPException(404, "Unavailable")

    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Not found: {path or '/'}")
    if not target.is_dir():
        raise HTTPException(status_code=400, detail=f"Not a directory: {path or '/'}")

    logical = _to_logical(root, target)
    is_root = logical == ""
    parent: str | None = None
    if not is_root:
        parent = _to_logical(root, target.parent)
        # Normalize empty parent to "" (root), preserve None only at the root itself.

    entries: list[BrowseEntry] = []
    try:
        children = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail="Permission denied") from exc

    for child in children:
        if _private(request, root, child):
            continue
        name = child.name
        # Hide known-noisy dirs at top level only.
        if is_root and name in _TOP_LEVEL_HIDDEN:
            continue
        try:
            stat = child.stat()
            is_dir = child.is_dir()
        except OSError:
            # Broken symlinks etc. — skip silently.
            continue
        entries.append(
            BrowseEntry(
                name=name,
                path=_to_logical(root, child),
                kind="dir" if is_dir else "file",
                size=0 if is_dir else int(stat.st_size),
                modified=_iso_utc(stat.st_mtime),
                is_hidden=name.startswith("."),
            )
        )

    return BrowseListing(
        root=str(root),
        path=logical,
        parent=parent,
        entries=entries,
    )


@router.get("/read")
async def read_file(request: Request, path: str, raw: bool = False):
    """Return file contents for preview.

    Text files under 8 MiB return ``{text, encoding, size, modified}``.
    Images return the raw bytes via FileResponse (for inline ``<img>``).
    With ``raw=1`` PDFs and playable audio/video return bytes for native viewers.
    Everything else returns ``{binary: true, size, modified}`` — the UI
    should then fall back to ``POST /api/wiki/open-file`` for the OS handler.

    ``path`` may be physical (the /files tree) or logical (a file link the
    agent gave in chat) — see ``_resolve_target``.
    """
    root = _root_dir(request)
    target = _resolve_target(request, root, path)
    if _private(request, root, target):
        raise HTTPException(404, "Unavailable")

    if not target.exists():
        raise HTTPException(status_code=404, detail=f"Not found: {path}")
    if not target.is_file():
        raise HTTPException(status_code=400, detail=f"Not a file: {path}")

    try:
        stat = target.stat()
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Could not stat file") from exc

    size = int(stat.st_size)
    modified = _iso_utc(stat.st_mtime)

    # Images: stream raw bytes with the right mime so <img> works.
    if _is_image(target):
        # SVG remains viewable but cannot run scripts or acquire the app's
        # origin when opened directly or embedded as a document. Apply the
        # boundary to every image so a mislabeled file cannot bypass it.
        return FileResponse(target, media_type=_IMAGE_MEDIA_TYPES[target.suffix.lower()], headers={
            "Content-Security-Policy": "sandbox; default-src 'none'; style-src 'unsafe-inline'; img-src data:; base-uri 'none'; form-action 'none'",
            "X-Content-Type-Options": "nosniff",
        })

    embeddable = _EMBEDDABLE_MEDIA_TYPES.get(target.suffix.lower())
    if raw and embeddable:
        return FileResponse(target, media_type=embeddable, headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=60",
        })

    # Text preview: cap at 8 MiB, try utf-8 then latin-1 as a graceful fallback.
    if _is_probably_text(target) and size <= _MAX_TEXT_PREVIEW_BYTES:
        try:
            text = target.read_text(encoding="utf-8")
            encoding = "utf-8"
        except UnicodeDecodeError:
            try:
                text = target.read_text(encoding="latin-1")
                encoding = "latin-1"
            except OSError as exc:
                raise HTTPException(status_code=500, detail="Could not read file") from exc
        except OSError as exc:
            raise HTTPException(status_code=500, detail="Could not read file") from exc
        return JSONResponse({
            "text": text,
            "encoding": encoding,
            "size": size,
            "modified": modified,
            "path": _to_logical(root, target),
        })

    # Too big or binary: tell the UI to fall through to OS-open.
    return JSONResponse({
        "binary": True,
        "size": size,
        "modified": modified,
        "path": _to_logical(root, target),
        "reason": "too_large" if size > _MAX_TEXT_PREVIEW_BYTES else "binary",
    })


# ═══════════════════════════════════════════════════════════════════════
# Management — rename · move · new folder · trash · restore · upload
# (2026-08-15). Engine: agntspace.vault.file_ops. This layer maps
# FileOpError → HTTP, and emits the Rule-13 event per mutation.
# ═══════════════════════════════════════════════════════════════════════

from fastapi import File, UploadFile  # noqa: E402 — grouped with the section it serves

from agntspace.vault import file_ops  # noqa: E402

# 50 MiB — a receipt PDF or a phone photo is a few MB; a video is not what
# this button is for (the media module has its own path).
_MAX_UPLOAD_BYTES = 50 * 1024 * 1024


class MkdirRequest(BaseModel):
    parent: str = ""
    name: str


class RenameRequest(BaseModel):
    path: str
    new_name: str


class MoveRequest(BaseModel):
    path: str
    destination: str = ""


class PathRequest(BaseModel):
    path: str


class TrashIdRequest(BaseModel):
    trash_id: str


def _emit(request: Request, action: str, summary: str, details: dict, importance: str = "medium") -> None:
    """Rule 13 — a file the user moved/renamed/binned by hand is a fact the
    agent must have; a stale path in its memory is how it starts telling the
    user about files that are no longer where it says."""
    activity = getattr(request.app.state, "activity_logger", None)
    if activity is None:
        return
    try:
        activity.log(
            category="vault_files", action=action, summary=summary,
            details=details, importance=importance,
        )
    except Exception:
        log.debug("vault_files activity emit failed", exc_info=True)


def _mutate_files(request: Request, operation, *args, source: str = ""):
    """Keep the SQL article view in step with successful browser mutations."""
    from agntspace.vault.article_guard import _articles, article_lock, wiki_root

    root = _root_dir(request)
    with article_lock(root / "agntspace-knowledge/_mutation/wiki/mutation.md"):
        before = []
        if source:
            path = file_ops.resolve_inside(root, source)
            if _private(request, root, path, tree=True):
                raise HTTPException(403, "Private source")
            before = _articles(path) if path.is_dir() else [path]
        if operation is file_ops.restore_from_trash:
            result = operation(*args, hidden=_trash_filter(request, root))
        else:
            result = operation(*args)
        service = getattr(request.app.state, "kb_service", None)
        if service is not None:
            for path in before:
                if wiki_root(path) is not None and not path.exists():
                    service.mirror_delete_article("", service._to_logical(path))
            if isinstance(result, str):
                target = file_ops.resolve_inside(root, result)
                after = _articles(target) if target.is_dir() else [target]
                for path in after:
                    if wiki_root(path) is not None:
                        service.mirror_upsert_article(service._to_logical(path))
            service._reader.invalidate_list_cache()
            service.invalidate_kb_list_cache()
        from agntspace.api.routes.wiki import invalidate_article_cache
        invalidate_article_cache()
        return result


def _raise(exc: file_ops.FileOpError) -> None:
    raise HTTPException(
        status_code=exc.status, detail={"code": exc.code, "message": exc.detail},
    )


@router.post("/mkdir")
async def make_directory(request: Request, body: MkdirRequest) -> dict:
    root = _root_dir(request)
    try:
        if _private(request, root, file_ops.resolve_inside(root, body.parent) / body.name):
            raise HTTPException(403, "Private destination")
        created = file_ops.make_directory(root, body.parent, body.name)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(request, "folder_created", f"User created folder {created}", {"path": created}, "low")
    return {"ok": True, "path": created}


@router.post("/rename")
async def rename_entry(request: Request, body: RenameRequest) -> dict:
    root = _root_dir(request)
    try:
        if _private(request, root, file_ops.resolve_inside(root, body.path).parent / body.new_name, tree=True):
            raise HTTPException(403, "Private destination")
        new_path = await run_sync_service(_mutate_files, request, file_ops.rename_path, root, body.path, body.new_name, source=body.path)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(
        request, "file_renamed", f"User renamed {body.path} → {new_path}",
        {"from": body.path, "to": new_path},
    )
    return {"ok": True, "path": new_path}


@router.post("/move")
async def move_entry(request: Request, body: MoveRequest) -> dict:
    root = _root_dir(request)
    try:
        source = file_ops.resolve_inside(root, body.path)
        destination = file_ops.resolve_inside(root, body.destination) / source.name
        if _private(request, root, destination, tree=True):
            raise HTTPException(403, "Private destination")
        new_path = await run_sync_service(_mutate_files, request, file_ops.move_path, root, body.path, body.destination, source=body.path)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(
        request, "file_moved", f"User moved {body.path} → {new_path}",
        {"from": body.path, "to": new_path},
    )
    return {"ok": True, "path": new_path}


@router.post("/trash")
async def trash_entry(request: Request, body: PathRequest) -> dict:
    """Move into the vault trash. Undoable via /trash/restore. Never unlinks."""
    root = _root_dir(request)
    try:
        entry = await run_sync_service(_mutate_files, request, file_ops.trash_path, root, body.path, source=body.path)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(
        request, "file_trashed",
        f"User moved {entry.original_path} to the trash",
        {"path": entry.original_path, "trash_id": entry.trash_id, "kind": entry.kind},
    )
    return {"ok": True, "trash_id": entry.trash_id, "restorable": True}


def _trash_filter(request: Request, root: Path):
    from agntspace.security.vault_privacy import reserved_private, strict_enabled
    contract = getattr(request.app.state, "contract", None)
    strict = contract is not None and strict_enabled(contract.rules)

    def hidden(original):
        if not isinstance(original, str) or not original.strip() or reserved_private(original):
            return True
        if not strict:
            return False
        try:
            return _private(request, root, file_ops.resolve_inside(root, original), tree=True)
        except (ValueError, OSError, file_ops.FileOpError):
            return True

    return hidden


@router.get("/trash")
async def list_trash(request: Request) -> dict:
    """Everything restorable, newest first. Bounded by what is in the bin —
    never paginated (arch:bounded-by-domain — the trash is a user's own
    small working set, and a cap here would hide something they are
    looking for)."""
    root = _root_dir(request)
    hidden = _trash_filter(request, root)
    entries = [e for e in file_ops.list_trash(root) if not hidden(e.original_path)]
    return {"total": len(entries), "entries": [e.__dict__ for e in entries]}


@router.post("/trash/restore")
async def restore_trash_entry(request: Request, body: TrashIdRequest) -> dict:
    root = _root_dir(request)
    try:
        restored = await run_sync_service(_mutate_files, request, file_ops.restore_from_trash, root, body.trash_id)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(request, "file_restored", f"User restored {restored} from the trash", {"path": restored})
    return {"ok": True, "path": restored}


@router.delete("/trash/{trash_id}")
async def empty_trash_entry(request: Request, trash_id: str) -> dict:
    """PERMANENT. Human-only by construction: no ROUTE_CONTRACT_MAP action
    grants this to the agent (the contract lists delete_vault_file under
    block:), so the only caller is a person past a confirm dialog."""
    root = _root_dir(request)
    try:
        entry = file_ops.empty_trash_entry(root, trash_id, hidden=_trash_filter(request, root))
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(
        request, "file_deleted_permanently",
        f"User permanently deleted {entry.name} (was {entry.original_path or 'unknown'})",
        {"name": entry.name, "original_path": entry.original_path}, "high",
    )
    return {"ok": True, "deleted": entry.name}


@router.post("/upload")
async def upload_file(
    request: Request, destination: str = "", file: UploadFile = File(...),
) -> dict:
    root = _root_dir(request)
    if _private(request, root, _resolve_safe(root, destination) / Path(file.filename or "upload").name):
        raise HTTPException(403, "Private destination")
    data = await file.read()
    if len(data) > _MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail={"code": "too_large", "message": f"Files over {_MAX_UPLOAD_BYTES // (1024 * 1024)} MB can't be uploaded here"},
        )
    try:
        saved = await run_sync_service(_mutate_files, request, file_ops.save_upload, root, destination, file.filename or "upload", data)
    except file_ops.FileOpError as exc:
        _raise(exc)
    _emit(request, "file_uploaded", f"User uploaded {saved}", {"path": saved, "size": len(data)})
    return {"ok": True, "path": saved, "size": len(data)}
