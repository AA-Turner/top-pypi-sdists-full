"""Resolve a finance photo link to the file it names, after filing moved it.

A channel links a photo in chat by the name it arrived under
(``/api/finance/photo/telegram-<chat>-<ts>.jpg``). Filing then renames the
file to ``finance/library/YYYY-MM/<draft_id><ext>``
(``storage.attach_receipt_to_library``), and a byte-identical second copy of a
receipt that is already filed is deleted as a duplicate
(``storage.remove_inbox_duplicate``). Neither step kept the intake name, so a
lookup by bare filename found nothing once a photo was filed: on 2026-10-29
every receipt image in the owner's Telegram thread answered 404.

Resolution order. Each step reads a record that filing actually wrote; none
guesses from a name, a date or a chat message:

1. **direct** — the file itself, by name, in ``inbox/``, ``inbox/quarantine/``
   or ``library/`` (not filed yet, parked, or filed before the rename).
2. **intake_record** — the ``finance_intake_names`` row that filing writes
   (since 2026-10-29).
3. **draft_record** / **content_twin** — for a photo filed before that record
   existed: the draft markdown in ``pending/`` or ``rejected/`` whose
   ``source_file`` still names the intake file. Its own ledger row's file
   first, then a row whose receipt has the same SHA-256 — the row a
   duplicate copy was folded onto, so the bytes served are the bytes sent.

Every served path is a logical path under ``finance/inbox`` or
``finance/library``, resolved through ``VaultPaths`` and confined to that
root. A photo that LEFT finance after its link was written (a refused
receipt the Telegram channel rerouted, or one the agent re-filed to a
project) is not served here: its record names the new place, and the result
is a ``redirect`` to ``/api/attachment/preview/<path>``, the route that owns
those roots and confines to them. When nothing resolves the result says
which of two things is true (Rule 26): no record names the file
(``photo_not_recorded``), or a record does but its file is gone
(``photo_file_missing``).

The record is written by :func:`record_photo_move`, the one writer, called
wherever such a photo is filed, folded or moved.

No LLM, no strategy: a deterministic lookup over records.
"""

from __future__ import annotations

import asyncio
import weakref
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any

from agntspace.infra.path_security import PathEscape, is_inside
from agntspace.vault.attachment_preview import (
    PreviewNotAllowed,
    PreviewNotFound,
    UnsupportedPreviewType,
    attachment_preview_url,
    resolve_attachment_preview,
)
from agntspace.vault.reader import load_frontmatter

if TYPE_CHECKING:
    from agntspace.vault.paths import VaultPaths


__all__ = [
    "PHOTO_EXTS",
    "REASON_FILE_MISSING",
    "REASON_NOT_RECORDED",
    "PhotoResolution",
    "is_servable_name",
    "record_photo_move",
    "resolve_photo_link",
]

PHOTO_EXTS = frozenset({".jpg", ".jpeg", ".png", ".heic", ".webp", ".gif", ".pdf"})  # arch:deterministic — capability surface of the photo serving endpoint

REASON_NOT_RECORDED = "photo_not_recorded"
REASON_FILE_MISSING = "photo_file_missing"

# The roots a resolved photo may live under, and the flat dirs a bare name is
# looked up in first. Library month folders are walked one level down.
_SERVED_ROOTS = ("finance/inbox", "finance/library")
_DIRECT_DIRS = ("finance/inbox", "finance/library", "finance/inbox/quarantine")  # arch:deterministic — finance vault layout (where ingest puts files), not content policy
_DRAFT_DIRS = ("finance/pending", "finance/rejected")


@dataclass(frozen=True)
class PhotoResolution:
    """Where a photo link points. ``path`` is the finance file to serve;
    ``redirect`` the preview URL of a photo that left finance. Both empty
    when nothing resolved, and ``reason`` says why."""

    path: Path | None
    logical_path: str = ""
    via: str = ""
    txn_id: str = ""
    reason: str = ""
    redirect: str = ""


def is_servable_name(filename: str) -> bool:
    """A bare file name with a photo extension — no separator, no ``..``."""
    if not filename or "/" in filename or "\\" in filename or ".." in filename:
        return False
    return Path(filename).suffix.lower() in PHOTO_EXTS


async def record_photo_move(
    ledger: Any, *, intake_logical: str, filed_logical: str, txn_id: str = "",
) -> bool:
    """Remember that the photo which arrived as ``intake_logical`` now lives
    at ``filed_logical``, so a chat link naming it by its intake name loads.

    Call it wherever such a photo is filed, folded onto a duplicate, or moved
    out of finance. Records nothing (False) when nothing moved, or for a
    ledger double that has no such record; the ledger logs its own write
    failure, and a missed row costs one link, never the move.
    """
    intake = (intake_logical or "").replace("\\", "/").strip()
    filed = (filed_logical or "").replace("\\", "/").strip()
    if not intake or not filed or intake == filed:
        return False
    record = getattr(ledger, "record_intake_name", None)
    if record is None:
        return False
    return bool(await record(intake.rsplit("/", 1)[-1], filed, txn_id))


async def resolve_photo_link(
    paths: VaultPaths, ledger: Any, filename: str,
) -> PhotoResolution:
    """Find the file a ``/api/finance/photo/<filename>`` link refers to.

    ``filename`` must already have passed :func:`is_servable_name`.
    ``ledger`` may be None (the intake record and the ledger lookups are then
    skipped, never guessed).
    """
    direct = _direct_hit(paths, filename)
    if direct is not None:
        return direct

    recorded_but_missing = False

    if ledger is not None:
        target = await ledger.intake_name_target(filename)
        if target:
            logical = target.get("logical_path", "")
            hit = _served_file(paths, logical)
            if hit is not None:
                return PhotoResolution(
                    path=hit, logical_path=logical,
                    via="intake_record", txn_id=target.get("txn_id", ""),
                )
            moved = _outside_finance(paths, logical)
            if moved:
                return PhotoResolution(
                    path=None, logical_path=moved, via="moved_out",
                    txn_id=target.get("txn_id", ""),
                    redirect=attachment_preview_url(moved),
                )
            recorded_but_missing = True

    drafts = await _drafts_naming(paths, filename)
    if drafts:
        recorded_but_missing = True
        if ledger is not None:
            found = await _from_draft_records(paths, ledger, drafts)
            if found is not None:
                return found

    return PhotoResolution(
        path=None,
        reason=REASON_FILE_MISSING if recorded_but_missing else REASON_NOT_RECORDED,
    )


# ── internals ────────────────────────────────────────────────────────


def _direct_hit(paths: VaultPaths, filename: str) -> PhotoResolution | None:
    for sub in _DIRECT_DIRS:
        hit = _served_file(paths, f"{sub}/{filename}")
        if hit is not None:
            return PhotoResolution(path=hit, logical_path=f"{sub}/{filename}", via="direct")
    library = paths.resolve("finance/library")
    if library.is_dir():
        for child in library.iterdir():
            if not child.is_dir():
                continue
            logical = f"finance/library/{child.name}/{filename}"
            hit = _served_file(paths, logical)
            if hit is not None:
                return PhotoResolution(path=hit, logical_path=logical, via="direct")
    return None


def _served_file(paths: VaultPaths, logical_path: str) -> Path | None:
    """The physical file for ``logical_path`` if it may be served, else None.

    Only a photo-extension file under ``finance/inbox`` or ``finance/library``,
    resolved and confined to that root. A record holding any other path —
    tampered, or written by a bug — is treated as no record.
    """
    logical = (logical_path or "").replace("\\", "/").strip()
    if not logical or Path(logical).suffix.lower() not in PHOTO_EXTS:
        return None
    parts = logical.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return None
    for root_logical in _SERVED_ROOTS:
        if not logical.startswith(root_logical + "/"):
            continue
        try:
            root = paths.resolve(root_logical)
            candidate = paths.resolve(logical)
        except Exception:  # noqa: BLE001 — an unresolvable record is no record
            return None
        if not is_inside(candidate, root):
            return None
        return candidate if candidate.is_file() else None
    return None


def _outside_finance(paths: VaultPaths, logical_path: str) -> str:
    """Where a recorded photo outside finance is now, as the preview route
    would find it, or ``""``.

    Asks the preview route's own resolver (its allowlist, its confinement,
    and its walk from an inbox to the library a pipeline moved the file
    into) rather than deciding here, so the redirect can only point at
    something that route will serve. A finance path never qualifies: a
    finance file is served by this route or not at all.
    """
    logical = (logical_path or "").replace("\\", "/").strip()
    if not logical or logical.startswith("finance/"):
        return ""
    try:
        found = resolve_attachment_preview(paths, logical)
    except (PathEscape, PreviewNotAllowed, PreviewNotFound, UnsupportedPreviewType):
        return ""
    return found.logical_path


async def _from_draft_records(
    paths: VaultPaths, ledger: Any, drafts: list[tuple[str, str]],
) -> PhotoResolution | None:
    for draft_id, content_hash in drafts:
        if draft_id:
            txn = await ledger.get_transaction(draft_id)
            source = getattr(txn, "source_file", "") if txn is not None else ""
            hit = _served_file(paths, source)
            if hit is not None:
                return PhotoResolution(
                    path=hit, logical_path=source, via="draft_record", txn_id=draft_id,
                )
        if content_hash:
            for txn_id, source in await ledger.attachments_for_content_hash(content_hash):
                hit = _served_file(paths, source)
                if hit is not None:
                    return PhotoResolution(
                        path=hit, logical_path=source, via="content_twin", txn_id=txn_id,
                    )
    return None


# The draft markdown index: intake file name -> [(draft_id, content_hash)].
# Built once per change of the pending/ + rejected/ listings (a directory's
# mtime moves when a file is added, removed or atomically replaced), so a
# chat page loading fifty photos parses the drafts once, not fifty times.
# One build at a time per event loop: the rest wait on the lock instead of
# each parsing the same files in its own worker thread. A lock per loop,
# because an asyncio.Lock that once waited in one loop refuses another.
_index_locks: weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, asyncio.Lock] = (
    weakref.WeakKeyDictionary()
)
_index_cache: dict[str, tuple[tuple, dict[str, list[tuple[str, str]]]]] = {}


async def _drafts_naming(paths: VaultPaths, filename: str) -> list[tuple[str, str]]:
    loop = asyncio.get_running_loop()
    lock = _index_locks.get(loop)
    if lock is None:
        lock = _index_locks[loop] = asyncio.Lock()
    async with lock:
        index = await asyncio.to_thread(_draft_index, paths)
    return index.get(filename, [])


def _draft_index(paths: VaultPaths) -> dict[str, list[tuple[str, str]]]:
    dirs: list[Path] = []
    for logical in _DRAFT_DIRS:
        try:
            dirs.append(paths.resolve(logical))
        except Exception:  # noqa: BLE001 — a missing layout is an empty index
            continue
    signature = tuple(
        (str(d), d.stat().st_mtime_ns) if d.is_dir() else (str(d), 0) for d in dirs
    )
    key = "|".join(str(d) for d in dirs)
    cached = _index_cache.get(key)
    if cached is not None and cached[0] == signature:
        return cached[1]

    index: dict[str, list[tuple[str, str]]] = {}
    for directory in dirs:
        if not directory.is_dir():
            continue
        for md in directory.glob("*.md"):
            try:
                meta, _ = load_frontmatter(md.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            source = str(meta.get("source_file") or "").replace("\\", "/").strip()
            if not source:
                continue
            name = source.rsplit("/", 1)[-1]
            entry = (str(meta.get("draft_id") or md.stem), str(meta.get("content_hash") or ""))
            index.setdefault(name, []).append(entry)
    _index_cache[key] = (signature, index)
    return index
