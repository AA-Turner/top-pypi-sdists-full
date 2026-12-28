"""Vault file management — the deterministic engine behind ``/api/vault/browse``
mutations (rename · move · new folder · trash · restore · upload).

Pure filesystem operations, confined to the vault root, with NO policy of
their own: which of these a caller may do is CONTRACT.md's decision (the
route layer authorizes; this module executes), and every call site emits
its own Rule-13 activity event.

**Delete is a MOVE into the vault-local trash, never ``unlink``.** The
contract lists ``delete_vault_file`` under ``block:`` — *"Permanent deletion
requires human action"* — and this module honours that structurally:
:func:`trash_path` relocates the entry to
``<root>/agntspace/.trash/<stamp>-<name>`` beside a JSON manifest recording
where it came from, so :func:`restore_from_trash` can put it back. The ONLY
permanent removal is :func:`empty_trash_entry`, which the route layer exposes
to a HUMAN clicking a confirm dialog and never to the agent (no
``ROUTE_CONTRACT_MAP`` action grants it — the contract-blocked action is not
routed around, the operation simply has no agent-reachable path).

Confinement: every path is resolved with :func:`resolve_inside` — the same
``resolve()`` + ``relative_to(root)`` check the read endpoints use, so
``..``, percent-decoded ``..``, and symlink escapes are refused on EVERY
branch (threat-model §9.9.1: cover every branch that reaches the sink).
The trash root itself is inside the vault, so trash entries are confined
by the same rule.
"""

from __future__ import annotations

import json
import logging
import os
import re
import shutil
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path

log = logging.getLogger(__name__)

# The trash lives under the agent-internals folder so it never appears as a
# user-facing `agntspace-*` root, is skipped by every content scanner that
# skips `agntspace/`, and moves with the vault (Rule 1: moving the folder
# moves its data — including what's in its bin).
TRASH_LOGICAL_DIR = "agntspace/.trash"
_MANIFEST_SUFFIX = ".trash.json"

# Windows-illegal + path-separator characters. A NAME must be one segment;
# anything that could re-introduce traversal or an unwritable file is
# refused up front rather than discovered as an OSError mid-move.
_BAD_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')  # arch:deterministic — filesystem-illegal characters (Windows superset), not content policy


class FileOpError(Exception):
    """A refused or failed operation, with an HTTP-shaped ``status``.

    ``code`` is a stable machine reason (Rule 26 — a reason the UI can map
    to an explanation and options); ``detail`` is the human sentence.
    """

    def __init__(self, status: int, code: str, detail: str):
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class TrashEntry:
    """One binned item, as the trash listing reports it."""

    trash_id: str          # the on-disk name under .trash/ (unique)
    name: str              # original basename
    original_path: str     # logical path it came from (forward slashes)
    kind: str              # "dir" | "file"
    size: int              # bytes for files, 0 for dirs
    trashed_at: str        # ISO-8601 UTC


# ── confinement ──────────────────────────────────────────────────────


def resolve_inside(root: Path, rel: str) -> Path:
    """Resolve ``rel`` against ``root``; refuse anything that lands outside.

    Mirrors ``vault_browse._resolve_safe`` exactly (same normalization, same
    resolved-path comparison) so the read and write halves of the browser
    can never disagree about what is inside the vault.
    """
    rel = (rel or "").replace("\\", "/").strip("/")
    candidate = (root / rel).resolve() if rel else root
    try:
        candidate.relative_to(root)
    except ValueError as exc:
        raise FileOpError(400, "path_escape", "Path escapes vault root") from exc
    return candidate


def to_logical(root: Path, absolute: Path) -> str:
    try:
        rel = absolute.relative_to(root)
    except ValueError:
        return ""
    s = str(rel).replace("\\", "/")
    return "" if s == "." else s


def validate_name(name: str) -> str:
    """One path segment, safe on every platform we ship to."""
    n = (name or "").strip()
    if not n or n in {".", ".."}:
        raise FileOpError(400, "bad_name", "Name is required")
    if _BAD_NAME_CHARS.search(n):
        raise FileOpError(
            400, "bad_name",
            'Name may not contain / \\ : * ? " < > | or control characters',
        )
    if n.endswith("."):
        # Windows silently strips a trailing dot — the file would come back
        # with a different name than the one the user typed. (A trailing
        # space is already gone: we strip, exactly as Windows would.)
        raise FileOpError(400, "bad_name", "Name may not end with a dot")
    return n


def _refuse_structural(root: Path, target: Path) -> None:
    """The vault root and the agent-internals tree are not user-manageable.

    Renaming or trashing ``agntspace/`` (identity, memory, the trash itself)
    would take the product down with it; that is a factory reset, which is
    a deliberate ``reset_vault()`` and never a file-browser click.
    """
    if target == root:
        raise FileOpError(400, "structural", "The vault root cannot be changed")
    logical = to_logical(root, target)
    if logical == "agntspace" or logical.startswith("agntspace/"):
        raise FileOpError(
            403, "structural",
            "Files under agntspace/ are the agent's own state and are managed by the app, not the browser",
        )


def _unique_child(parent: Path, name: str) -> Path:
    """``name`` in ``parent``, suffixed ``-2``, ``-3``… when taken.

    Used only where the SOURCE name is not the user's choice (restore into
    a folder that has since grown a same-named file; upload of a duplicate)
    — an explicit rename/move to a taken name is refused instead, because
    silently picking a different name than the one asked for is a lie.
    """
    candidate = parent / name
    if not candidate.exists():
        return candidate
    stem, suffix = os.path.splitext(name)
    n = 2
    while True:
        candidate = parent / f"{stem}-{n}{suffix}"
        if not candidate.exists():
            return candidate
        n += 1


# ── operations ───────────────────────────────────────────────────────


def make_directory(root: Path, parent_rel: str, name: str) -> str:
    """Create ``parent/name``; returns its logical path."""
    parent = resolve_inside(root, parent_rel)
    if not parent.is_dir():
        raise FileOpError(404, "not_found", f"Folder not found: {parent_rel or '/'}")
    if to_logical(root, parent).startswith("agntspace"):
        _refuse_structural(root, parent)
    target = parent / validate_name(name)
    if target.exists():
        raise FileOpError(409, "exists", f"'{name}' already exists here")
    try:
        target.mkdir()
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not create folder: {exc}") from exc
    return to_logical(root, target)


def rename_path(root: Path, rel: str, new_name: str) -> str:
    """Rename in place (same parent). Returns the new logical path."""
    src = resolve_inside(root, rel)
    if not src.exists():
        raise FileOpError(404, "not_found", f"Not found: {rel}")
    _refuse_structural(root, src)
    dst = src.parent / validate_name(new_name)
    if dst == src:
        return to_logical(root, src)
    # Case-only renames on case-insensitive filesystems: `exists()` is true
    # for the SAME file, and refusing would make "readme.md → README.md"
    # impossible on Windows/macOS. Compare resolved identities.
    if dst.exists() and not _same_file(src, dst):
        raise FileOpError(409, "exists", f"'{new_name}' already exists here")
    try:
        from agntspace.vault.article_guard import guard_move
        with guard_move(src, dst):
            src.rename(dst)
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not rename: {exc}") from exc
    return to_logical(root, dst)


def move_path(root: Path, rel: str, dest_dir_rel: str) -> str:
    """Move ``rel`` into folder ``dest_dir_rel`` (keeps its name)."""
    src = resolve_inside(root, rel)
    if not src.exists():
        raise FileOpError(404, "not_found", f"Not found: {rel}")
    _refuse_structural(root, src)
    dest_dir = resolve_inside(root, dest_dir_rel)
    if not dest_dir.is_dir():
        raise FileOpError(404, "not_found", f"Destination folder not found: {dest_dir_rel or '/'}")
    if to_logical(root, dest_dir).startswith("agntspace"):
        _refuse_structural(root, dest_dir)
    if src.is_dir() and (dest_dir == src or _is_within(dest_dir, src)):
        raise FileOpError(400, "into_self", "A folder cannot be moved into itself")
    dst = dest_dir / src.name
    if dst.exists():
        if _same_file(src, dst):
            return to_logical(root, src)  # already there — no-op, no churn
        raise FileOpError(409, "exists", f"'{src.name}' already exists in the destination")
    try:
        from agntspace.vault.article_guard import guard_move
        with guard_move(src, dst):
            shutil.move(str(src), str(dst))
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not move: {exc}") from exc
    return to_logical(root, dst)


def trash_path(root: Path, rel: str) -> TrashEntry:
    """Move ``rel`` into the vault trash with a manifest. NEVER unlinks."""
    src = resolve_inside(root, rel)
    if not src.exists():
        raise FileOpError(404, "not_found", f"Not found: {rel}")
    _refuse_structural(root, src)
    return _trash_move(root, src)


def trash_managed_path(root: Path, rel: str, *, within: str) -> TrashEntry:
    """The APP trashing a file of its own under ``agntspace/`` (B4: a user
    workflow in ``agntspace/system/workflows``).

    ``trash_path`` refuses the whole ``agntspace/`` tree because a file-
    browser click must never take identity or memory with it. That rule is
    about the CALLER, not the location: a route that owns a managed subtree
    still needs a restorable delete, and a bare ``unlink`` is exactly what
    this module exists to prevent. So the caller names the subtree it owns
    and the file must lie inside it — the confinement is declared per call,
    never a general bypass of the structural refusal.
    """
    scope = resolve_inside(root, within)
    src = resolve_inside(root, rel)
    if not src.exists():
        raise FileOpError(404, "not_found", f"Not found: {rel}")
    if src == scope or scope not in src.parents:
        raise FileOpError(403, "structural", f"{rel} is outside the managed folder {within}")
    return _trash_move(root, src)


def _trash_move(root: Path, src: Path) -> TrashEntry:
    trash_root = _trash_root(root)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    dst = _unique_child(trash_root, f"{stamp}-{src.name}")
    entry = TrashEntry(
        trash_id=dst.name,
        name=src.name,
        original_path=to_logical(root, src),
        kind="dir" if src.is_dir() else "file",
        size=0 if src.is_dir() else int(src.stat().st_size),
        trashed_at=datetime.now(UTC).isoformat(),
    )
    try:
        # Manifest FIRST: if the move then fails, an orphan manifest is a
        # harmless stale row; a moved file with no manifest is one that can
        # never be restored to where it came from.
        (trash_root / f"{dst.name}{_MANIFEST_SUFFIX}").write_text(
            json.dumps(asdict(entry), ensure_ascii=False, indent=2), encoding="utf-8",
        )
        from agntspace.vault.article_guard import guard_move
        with guard_move(src, dst):
            shutil.move(str(src), str(dst))
    except OSError as exc:
        # Clean up the manifest we just wrote so the listing doesn't show a
        # ghost the user cannot act on.
        try:
            (trash_root / f"{dst.name}{_MANIFEST_SUFFIX}").unlink(missing_ok=True)
        except OSError:
            pass
        raise FileOpError(500, "os_error", f"Could not move to trash: {exc}") from exc
    return entry


def list_trash(root: Path) -> list[TrashEntry]:
    """Every restorable entry, newest first. Manifest-driven — an item in
    the folder with no manifest is not listed (nothing knows where it came
    from), and a manifest whose payload is gone is skipped as stale."""
    trash_root = _trash_root(root)
    out: list[TrashEntry] = []
    for manifest in trash_root.glob(f"*{_MANIFEST_SUFFIX}"):
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            entry = TrashEntry(**{k: data[k] for k in TrashEntry.__dataclass_fields__})
        except (OSError, ValueError, KeyError, TypeError):
            continue
        if (not isinstance(entry.trash_id, str)
                or manifest.name != entry.trash_id + _MANIFEST_SUFFIX
                or not (trash_root / entry.trash_id).exists()):
            continue
        out.append(entry)
    out.sort(key=lambda e: e.trashed_at, reverse=True)
    return out


def restore_from_trash(root: Path, trash_id: str, *, hidden=None) -> str:
    """Put a binned entry back where it came from (or, if that folder is
    gone, recreate it). Returns the restored logical path. A same-named
    file that appeared there since gets the restored one suffixed rather
    than overwritten — a restore must never destroy newer work."""
    trash_root = _trash_root(root)
    tid = validate_name(trash_id)
    payload = trash_root / tid
    manifest = trash_root / f"{tid}{_MANIFEST_SUFFIX}"
    if not payload.exists() or not manifest.exists():
        raise FileOpError(404, "not_found", "That trash entry no longer exists")
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        original = str(data["original_path"])
        if hidden and (data.get("trash_id") != tid or hidden(data["original_path"])):
            raise FileOpError(404, "not_found", "Unavailable trash entry")
    except (OSError, ValueError, KeyError) as exc:
        raise FileOpError(500, "bad_manifest", "Trash record is unreadable") from exc
    dest = resolve_inside(root, original)  # confinement even for our own manifest
    final = dest if not dest.exists() else _unique_child(dest.parent, dest.name)
    if hidden and hidden(to_logical(root, final)):
        raise FileOpError(404, "not_found", "Unavailable trash entry")
    dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        from agntspace.vault.article_guard import guard_move
        with guard_move(payload, final):
            shutil.move(str(payload), str(final))
        manifest.unlink(missing_ok=True)
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not restore: {exc}") from exc
    return to_logical(root, final)


def empty_trash_entry(root: Path, trash_id: str, *, hidden=None) -> TrashEntry:
    """PERMANENTLY delete one binned entry. The only unlink in this module.

    Not agent-reachable by construction — see the module docstring.
    """
    trash_root = _trash_root(root)
    tid = validate_name(trash_id)
    payload = trash_root / tid
    manifest = trash_root / f"{tid}{_MANIFEST_SUFFIX}"
    if not payload.exists():
        raise FileOpError(404, "not_found", "That trash entry no longer exists")
    entry: TrashEntry | None = None
    try:
        data = json.loads(manifest.read_text(encoding="utf-8"))
        entry = TrashEntry(**{k: data[k] for k in TrashEntry.__dataclass_fields__})
    except (OSError, ValueError, KeyError, TypeError):
        entry = TrashEntry(
            trash_id=tid, name=tid, original_path="", kind="dir" if payload.is_dir() else "file",
            size=0, trashed_at="",
        )
    if hidden and (entry.trash_id != tid or hidden(entry.original_path)):
        raise FileOpError(404, "not_found", "Unavailable trash entry")
    try:
        if payload.is_dir():
            shutil.rmtree(payload)
        else:
            payload.unlink()
        manifest.unlink(missing_ok=True)
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not delete: {exc}") from exc
    return entry


def save_upload(root: Path, dest_dir_rel: str, filename: str, data: bytes) -> str:
    """Write uploaded bytes into ``dest_dir``; a taken name is suffixed
    (the browser chose the name, not the user typing one)."""
    dest_dir = resolve_inside(root, dest_dir_rel)
    if not dest_dir.is_dir():
        raise FileOpError(404, "not_found", f"Folder not found: {dest_dir_rel or '/'}")
    if to_logical(root, dest_dir).startswith("agntspace"):
        _refuse_structural(root, dest_dir)
    # Browsers send a bare basename, but a hostile client can send a path.
    name = validate_name(Path((filename or "").replace("\\", "/")).name)
    target = _unique_child(dest_dir, name)
    try:
        from agntspace.vault.article_guard import article_lock, check_article, load_rules, wiki_root
        with article_lock(target):
            target = _unique_child(dest_dir, name)
            if wiki_root(target) is not None:
                check_article(target, data.decode("utf-8-sig"), load_rules(path=target))
            target.write_bytes(data)
    except OSError as exc:
        raise FileOpError(500, "os_error", f"Could not save upload: {exc}") from exc
    return to_logical(root, target)


# ── helpers ──────────────────────────────────────────────────────────


def _trash_root(root: Path) -> Path:
    trash = root / TRASH_LOGICAL_DIR
    trash.mkdir(parents=True, exist_ok=True)
    return trash


def _is_within(candidate: Path, ancestor: Path) -> bool:
    try:
        candidate.relative_to(ancestor)
        return True
    except ValueError:
        return False


def _same_file(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False
