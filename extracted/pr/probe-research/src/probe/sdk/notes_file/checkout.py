"""Where a checked-out note lives on this machine, and what a delivered queued push of it records there."""

from __future__ import annotations

import contextlib
import json
import logging
import os
import stat
import time
from collections.abc import Iterator

from probe.foundation.durable.durable import write_text_atomic
from probe.foundation.os_backend import os_backend as oscompat
from probe.foundation.version_policy.version_policy import state_dir

from .notes_file import (Paths, Unreadable, commit, get_file_mark, read_meta, read_plain, replace_unchanged_document,
                         stamp_matches)

log = logging.getLogger(__name__)

#: The state-dir folder each kind of checked-out document lives under: an
#: entity's note, and a project's or experiment's summary (`probe summary`).
NOTES_ROOT = "notes"
SUMMARIES_ROOT = "summaries"
#: How long a landing waits for its checkout's lock. A command holds it for one write; a process a jailed child left
#: behind may hold it for good, and the sender never waits on that (review of #6886 N2).
LOCK_WAIT_SECONDS = 3.0
_LOCK_PAUSE_SECONDS = 1.0
#: A landing whose lock stayed held, kept beside the checkout until the next holder of the lock records it.
LANDED_SUFFIX = ".landed"


class CheckoutBusy(Exception):
    """The checkout's lock stayed held past `LOCK_WAIT_SECONDS`: `record_delivery` leaves the landing beside it."""


def get_checkout_paths(
    settings,
    kind: str,
    entity_id: str,
    sub_note_id: str | None = None,
    *,
    root: str = NOTES_ROOT,
    draft: str | None = None,
    ext: str = ".md",
) -> Paths:
    """Where one entity note's three files live.

    ENTITY-ADDRESSED on purpose: `push` then finds the file from `--run <slug>`
    alone, with no path to remember and nothing to mistype. The cost is that two
    sessions resolve the same path, which `claim` answers rather than the layout.

    NOT the working directory. A note keeps "customer and commercial facts, legal
    status, incident history" verbatim, and cwd is usually a git work tree on a
    shared host -- one `git add -A` from committing a customer's prose. 0600 in
    the state dir is the same answer `team_note_file` already gives.

    `root` names the folder under the state dir (`summaries` for `probe
    summary`), and `draft` the file's stem in place of `note`: a summary is one
    draft PER SESSION (`<session id>.md`), because two sessions on one machine
    could both check out a clean shared file and overwrite each other before
    either pushes -- `claim` refuses only a dirty one.

    `ext` is the document's extension (`.html` for a summary checked out as
    a full page); the base, version and lock beside it are named by the stem
    alone, so one stem holds one draft in one format at a time.
    """
    folder = state_dir() / root / kind / entity_id
    stem = sub_note_id or draft or "note"
    base_dir = folder if sub_note_id is None else folder / "sub"
    document = base_dir / f"{stem}{ext}"
    return Paths(
        document=document,
        base=base_dir / f"{stem}.base",
        meta=base_dir / f"{stem}.meta.json",
        lock=base_dir / f"{stem}.lock",
        owner=getattr(settings, "base_url", "") or "",
        stamp=base_dir / f"{stem}.owner",
    )


def record_delivery(where: Paths, *, text: str, sent_version: int, version: int, queued_version: int) -> bool:
    """A queued push of this checkout landed: `text` sent against `sent_version` is now the note at
    `version`. Advance the base to it while the checkout is still at `sent_version`, so the next push
    is not read as a conflict with itself; `queued_version` (the version the push was queued at) is
    kept for `is_own_delivery`. The document is never touched. Whether it advanced. When the lock stays held (a
    process a jailed child left behind, review of #6886 R3-2), the landing is written beside the checkout instead and
    recorded by the next holder of the lock (`apply_landed`): the write is delivered and holds no queue, and the next
    push still goes on top of it, never merging the page against its own text (which `merge3` writes twice)."""
    landing = {"text": text, "sent_version": sent_version, "version": version, "queued_version": queued_version}
    try:
        if not _is_plain_checkout(where):
            return False
        try:
            with _lock_plain(where.lock):
                apply_landed(where)
                return _commit_landing(where, landing)
        except CheckoutBusy:
            write_text_atomic(_get_landed_path(where), json.dumps(landing), mode=0o600)
            return False
    except (OSError, Unreadable, UnicodeDecodeError):
        return False


def refresh_if_clean(where: Paths, *, text: str, version: int) -> bool:
    """A write of Probe's own (`notes edit|append|write`, sent or queued) landed: the note is `text` at
    `version`. A checkout with no unsaved edits (its document is its base) is rewritten to it, so the next
    edit copied from it matches (anthrogen 12-17 K); one with edits is left for `probe notes push` to merge.
    Whether it was. Never raises."""
    try:
        meta = read_meta(where.meta)
        if (not meta or str(meta.get("owner") or "").rstrip("/") != where.owner.rstrip("/")
                or not _is_plain_checkout(where)):
            return False
        with _lock_plain(where.lock):
            apply_landed(where)
            meta = read_meta(where.meta)
            checked_out = meta.get("version")
            if not isinstance(checked_out, int) or isinstance(checked_out, bool) or checked_out >= version:
                return False
            seen = get_file_mark(where.document)
            base, document = _read_base(where), read_plain(where.document)
            if base is None or document is None or document.decode("utf-8") != base:
                return False
            if not stamp_matches(where, (read_plain(where.stamp) or b"").decode("utf-8") or None):
                return False
            if not replace_unchanged_document(where, text, seen):
                return False  # an editor saved it since it was read (editors take no lock): its edits stay
            commit(where, body=text, version=version, write_document=False)
            return True
    except Exception:  # noqa: BLE001 -- the write landed already: a refresh that cannot run never fails it
        return False


def find_stale_checkout(where: Paths, version: int) -> int | None:
    """The version this machine's checkout of the note is at, when it is behind `version` (the note's now);
    None when there is none, or it is current."""
    meta = read_meta(where.meta)
    checked_out = meta.get("version")
    if (str(meta.get("owner") or "").rstrip("/") != where.owner.rstrip("/") or not isinstance(checked_out, int)
            or isinstance(checked_out, bool) or checked_out >= version):
        return None
    return checked_out


def apply_landed(where: Paths) -> None:
    """Record the landing `record_delivery` left beside the checkout while its lock was held, if any. Caller holds
    the lock."""
    try:
        raw = read_plain(_get_landed_path(where))
    except Unreadable as exc:  # a link or FIFO left there: dropped, so it cannot block every later landing (R4-2)
        log.warning("dropped a landing record that is not a plain file: %s", exc)
        raw = None
        with contextlib.suppress(OSError):
            os.unlink(_get_landed_path(where))  # removes a link itself, never what it points to
    if raw is None:
        return
    with contextlib.suppress(OSError):
        os.unlink(_get_landed_path(where))
    with contextlib.suppress(ValueError, TypeError, KeyError):
        _commit_landing(where, json.loads(raw))


def _commit_landing(where: Paths, landing: dict) -> bool:
    """Advance the base to a landing's text, while the checkout is still at the version it was sent against."""
    meta = read_meta(where.meta)
    if (str(meta.get("owner") or "").rstrip("/") != where.owner.rstrip("/") or not isinstance(landing["text"], str)
            or meta.get("version") != landing["sent_version"] or not isinstance(landing["version"], int)
            or _read_base(where) is None):
        return False
    commit(where, body=landing["text"], version=landing["version"], write_document=False,
           extra={"op_key": None, "delivered_from": landing["queued_version"]})
    return True


def _get_landed_path(where: Paths):
    return where.base.with_name(where.base.stem + LANDED_SUFFIX)


def _read_base(where: Paths) -> str | None:
    """The checkout's base text (`read_plain`: never a link or FIFO, whenever it was swapped in)."""
    raw = read_plain(where.base)
    return None if raw is None else raw.decode("utf-8")


def is_own_delivery(where: Paths, *, queued_version: int, document: str | None, version: int) -> bool:
    """Whether the note moved past `queued_version` only by this checkout's own queued pushes: its
    base is the note as it is now (`document` at `version`), advanced by `record_delivery` from a push
    queued at that same version. A later push queued there may then go out on top of them. `document`
    None: the version alone says it (a summary page, whose stored text is the server's spelling of what
    was sent; any later write would have moved the version, and any other commit drops `delivered_from`)."""
    if not _is_plain_checkout(where):
        return False
    meta = read_meta(where.meta)
    try:
        base = _read_base(where)
    except (Unreadable, UnicodeDecodeError):
        return False
    return (str(meta.get("owner") or "").rstrip("/") == where.owner.rstrip("/")
            and meta.get("delivered_from") == queued_version and meta.get("version") == version
            and base is not None and (document is None or base == document))


def _is_plain_checkout(where: Paths) -> bool:
    """Whether every folder from the state dir down to the checkout is a real folder, and its lock, meta and base
    plain files or absent. A jailed daemon child may write `notes/` and `summaries/`, and the host's sender records
    deliveries there: never through a link it planted, nor into a FIFO that would hang the sender (#6886 R5). A
    file swapped in after this check is caught where it is read (`read_plain`, F2); a folder swapped for a link in
    that gap is still followed, but its write needs the meta's owner and version to match and lands only the
    session's own draft names (a walk by folder fds would close it: review of #6886 F2, left)."""
    root = state_dir()
    try:
        parts = where.base.parent.relative_to(root).parts
        for depth in range(1, len(parts) + 1):
            if not stat.S_ISDIR(os.lstat(root.joinpath(*parts[:depth])).st_mode):
                return False
        for path in (where.lock, where.meta, where.base):
            with contextlib.suppress(FileNotFoundError):
                if not stat.S_ISREG(os.lstat(path).st_mode):
                    return False
    except (ValueError, OSError):
        return False
    return True


@contextlib.contextmanager
def _lock_plain(path) -> Iterator[None]:
    """`file_lock` on `path`, opened never through a link and never waiting on a FIFO: OSError when not a file,
    `CheckoutBusy` when another holds it past `LOCK_WAIT_SECONDS`."""
    fd = os.open(path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0), 0o600)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(f"{path}: not a file")
        _take_lock(fd, path)
        try:
            yield
        finally:
            oscompat.flock(fd, oscompat.LOCK_UN)
    finally:
        os.close(fd)


def _take_lock(fd: int, path) -> None:
    """The exclusive lock on `fd`, tried until `LOCK_WAIT_SECONDS` pass: `CheckoutBusy` then."""
    deadline = time.monotonic() + LOCK_WAIT_SECONDS
    while True:
        try:
            oscompat.flock(fd, oscompat.LOCK_EX | oscompat.LOCK_NB)
            return
        except BlockingIOError:
            if time.monotonic() >= deadline:
                raise CheckoutBusy(f"{path}: held past {LOCK_WAIT_SECONDS:.0f}s") from None
            time.sleep(_LOCK_PAUSE_SECONDS)
