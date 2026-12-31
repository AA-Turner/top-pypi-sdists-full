"""The document-agnostic half of syncing a note as a local file (three paths, a base copy, an atomic 0600 commit, a local diff3 merge); the conflict protocol is NOT shared. Details: DESIGN.md beside this file."""

from __future__ import annotations

import contextlib
import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path

from probe.foundation.durable.durable import write_text_atomic
from probe.generated.units import BYTES_PER_MIB
from probe.sdk.merge3 import merge3


@dataclass(frozen=True, slots=True)
class Paths:
    document: Path
    base: Path
    meta: Path
    lock: Path
    #: Which backend+credential the DOCUMENT on disk belongs to.
    owner: str
    #: Where that answer is recorded, beside the document rather than in the
    #: per-owner state directory -- it has to be readable when the current
    #: owner is NOT the one that wrote the file, which is the whole point.
    stamp: Path


@dataclass(frozen=True, slots=True)
class Report:
    """What one reconcile did, in terms a status line or a hook can render."""

    pushed: bool = False
    pulled: bool = False
    merged: bool = False
    conflicted: bool = False
    version: int = 0
    detail: str = ""
    #: Probe could not be reached and the push waits in the outbox; the file keeps its edits.
    is_queued: bool = False
    #: There was text to send and it was not saved (refused, not sent, not readable); `detail` says why.
    is_failed: bool = False
    #: The error behind `is_failed`, whose `status` and `code` `--json` prints; None for a failure on this machine.
    cause: Exception | None = None


def make_failed_report(why: str | Exception, version: int = 0) -> Report:
    """A push that saved nothing, and why; or, when the answer to it was lost, that it may have saved it."""
    from probe.sdk.delivery.transport.failures import is_possibly_landed

    answer = getattr(why, "detail", None)
    said = str(answer["message"] if isinstance(answer, dict) and answer.get("message") else why)
    if isinstance(why, Exception) and is_possibly_landed(why):
        said = f"Probe did not confirm this save, so it may be saved: read it back before you try again ({said})"
    elif not said.startswith("Not saved"):
        said = f"Not saved: {said}"
    return Report(is_failed=True, version=version, detail=said, cause=why if isinstance(why, Exception) else None)


class Unreadable(Exception):
    """The file is there and cannot be read. NOT the same as absent.

    Collapsing the two is how a dirty document with one bad byte becomes "no
    local edits": push finds nothing to send and pull then overwrites it with
    the server's copy. Absence is a fact; unreadable is an unknown, and an
    unknown must stop the reconcile rather than be treated as the empty case.
    """


def read_text(path: Path) -> str | None:
    """The file's text, or None when it does not exist. Raises `Unreadable`
    when it exists but cannot be decoded or opened."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as exc:
        raise Unreadable(f"{path}: {exc}") from exc


#: Meta keys a checkout writes that later commits keep: the refs the note was checked out by, and a
#: sub-note's title (`notes.find_checkout`, a push while Probe is unreachable).
KEPT_META = ("refs", "note")


#: The most bytes `read_plain` reads: Probe takes no write body over 32 MiB (`MAX_CONTENT_BYTES`), so no base, meta
#: or landing written from its answers is near this, and a file a jailed child grew past it is never read whole
#: (review of #6886 R4-4).
MAX_PLAIN_BYTES = 64 * BYTES_PER_MIB


def read_plain(path: Path) -> bytes | None:
    """The bytes of `path` when it is a regular file, None when it does not exist. Opened never through a link and
    never waiting on a FIFO, and checked on the opened file, so a swap after any earlier check changes nothing: a
    jailed daemon child may write a checkout's folder, and the host's sender reads it (review of #6886 F2). Raises
    `Unreadable` for a link, any other file, or one over `MAX_PLAIN_BYTES`."""
    try:
        fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0))
    except FileNotFoundError:
        return None
    except OSError as exc:
        raise Unreadable(f"{path}: {exc}") from exc
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise Unreadable(f"{path}: not a file")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(MAX_PLAIN_BYTES + 1) if info.st_size <= MAX_PLAIN_BYTES else b""
        if info.st_size > MAX_PLAIN_BYTES or len(raw) > MAX_PLAIN_BYTES:  # grown after the fstat too
            raise Unreadable(f"{path}: over {MAX_PLAIN_BYTES} bytes, past any note Probe stores")
        return raw
    except OSError as exc:
        raise Unreadable(f"{path}: {exc}") from exc
    finally:
        os.close(fd)


def read_meta(path: Path) -> dict:
    """The checkout's meta, {} when absent, not a plain JSON file (`read_plain`) or not a JSON object."""
    try:
        meta = json.loads(read_plain(path) or b"{}")
    except (Unreadable, ValueError, RecursionError):  # not JSON or not UTF-8 (ValueError), a huge number, deep nesting
        return {}
    return meta if isinstance(meta, dict) else {}


def commit(
    where: Paths,
    *,
    body: str,
    version: int,
    write_document: bool,
    extra: dict | None = None,
) -> None:
    """Record `body` as the base copy at `version`. Caller holds the lock.

    Base and meta are written in that order on purpose. A crash between them
    leaves a base copy whose version is stale, which makes the next push send a
    correct document with an old base version -- a merge, which is safe. The
    other order would claim a version for a body it does not have, which is a
    silent wrong merge.

    THE DOCUMENT GOES FIRST when this call writes it (a checkout), for the same
    reason: a crash after the meta but before the document would pair the OLD
    file with the NEW version, and the next push would send text the server
    erased since (a summary's `erased_since_checkout`) as if it were fresh.
    Document first, a crash anywhere leaves an old version beside newer text,
    which the server refuses or merges.

    THE STAMP FOLLOWS THE DOCUMENT, never the base. It answers "whose text is in
    the file", so writing it while leaving another credential's document in place
    is how one tenant's note becomes labelled as another's -- and the next push
    then reads that label as permission and sends it. Stamping only when this
    call also writes the document keeps the label and the bytes in step.
    """
    if write_document:
        where.document.parent.mkdir(parents=True, exist_ok=True)
        # 0600 like the other two. This is the team's private prose and the
        # machine is shared; inheriting the umask default would leave the whole
        # document world-readable on exactly the hosts where that matters.
        write_text_atomic(where.document, body, mode=0o600)
        write_text_atomic(where.stamp, where.owner, mode=0o600)
    where.base.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(where.base, body, mode=0o600)
    # What a checkout recorded about the file (`KEPT_META`) stays through every later commit.
    kept = {key: value for key, value in read_meta(where.meta).items() if key in KEPT_META}
    write_text_atomic(
        where.meta,
        json.dumps({**kept, "version": version, "owner": where.owner, **(extra or {})}, indent=2),
        mode=0o600,
    )


def get_file_mark(path: Path) -> tuple[int, int, int] | None:
    """What changes when a file is saved (inode, size, mtime in ns), None when it is not there."""
    try:
        found = os.stat(path)
    except OSError:
        return None
    return found.st_ino, found.st_size, found.st_mtime_ns


def replace_unchanged_document(where: Paths, body: str, seen: tuple[int, int, int] | None) -> bool:
    """Make the checkout's document `body` only while it is still the file read as `seen` (`get_file_mark`), then
    stamp it as `commit` does; whether it did. An editor takes no lock and may save at any moment: the document is
    moved aside first and the moved file checked, so a save before the move is put back, and one after it lands
    on a free path and is kept (never written over). Caller holds the lock."""
    import uuid

    folder, name = where.document.parent, where.document.name
    new, aside = folder / f".{name}.{uuid.uuid4().hex}.new", folder / f".{name}.{uuid.uuid4().hex}.orig"
    write_text_atomic(new, body, mode=0o600)
    try:
        if seen is None or get_file_mark(where.document) != seen:
            return False
        os.replace(where.document, aside)  # what is there now, an editor's last save included
        if get_file_mark(aside) != seen:
            _place_if_free(aside, where.document)  # an editor saved since it was read: its text goes back
            return False
        if not _place_if_free(new, where.document):
            return False  # an editor saved into the free path: its file stays (the one aside was the clean copy)
        write_text_atomic(where.stamp, where.owner, mode=0o600)
        return True
    finally:
        for left in (new, aside):  # a placed file keeps its other name (a hard link), so these only drop names
            with contextlib.suppress(OSError):
                left.unlink()


def _place_if_free(source: Path, target: Path) -> bool:
    """`source` at `target` unless a file is there now (False then): a hard link, never over another file; a
    rename where the filesystem has no hard links."""
    try:
        os.link(source, target)
        return True
    except FileExistsError:
        return False
    except OSError:
        if os.path.lexists(target):
            return False
        os.replace(source, target)
        return True


def stamp_matches(where: Paths, stamp: str | None) -> bool:
    """Is the document at this path ours?

    An UNSTAMPED document is ours: it predates the stamp, and refusing to touch
    it would wedge every machine that upgraded rather than re-installed.

    WHAT THIS CANNOT ANSWER, deliberately. `commit` writes the document and
    then the stamp, so a process killed between the two leaves one credential's
    bytes under another's label, and this returns True for it. Hashing the body
    into the stamp does NOT close that: the agent edits the document constantly
    and every edit would read as a mismatch, so the check would have to treat
    "edited" and "written by someone else" as the same thing -- which turns the
    ordinary case into a refusal to sync. The window is one process death
    between two adjacent atomic writes; the cost of closing it is a
    write-ahead protocol, and it is not worth one here.
    """
    return stamp is None or stamp.strip() == where.owner


def one_trailing_newline(text: str) -> str:
    """`text` ending in exactly one newline, or empty if it was empty."""
    if not text:
        return text
    return text.rstrip("\n") + "\n"


@dataclass(frozen=True, slots=True)
class Merged:
    """What one local three-way merge did to the document.

    `wrote` is the load-bearing one. The base copy may only advance to the
    server's head when the FILE now derives from that head -- when the merge
    could not be written, the file is still derived from the OLD base, and
    recording the head as its base is precisely how the next push deletes
    everything the head added: it would carry `base_version == current`, and
    the server applies that straight.
    """

    conflicted: bool = False
    detail: str = ""
    wrote: bool = False


def merge_into_file(
    where: Paths,
    *,
    base: str,
    theirs: str,
    theirs_version: int,
    current: str,
    label: str = "note",
    merge=None,
) -> Merged:
    """Merge `theirs` into the document. Caller holds the lock.

    `merge` defaults to `merge3`, the server's own diff3, so a document this
    writes is one the server would have produced from the same three texts. It is
    injectable because each document's module owns the name its tests patch --
    moving the call in here must not silently disarm those patches. A clean merge lands
    silently; a real conflict lands WITH markers, because the alternative is
    choosing a side, and the agent that is about to read this file is the only
    thing on the machine that can tell which side is right.
    """
    # ONE TRAILING NEWLINE ON ALL THREE, before diff3 sees them. A missing final
    # newline is not an edit anybody made -- but to a line-based merge it makes
    # the document's LAST line differ on that side, so two paragraphs appended
    # at the same point come back as a conflict instead of both landing.
    #
    # It is not hypothetical: `brief()` is `body.strip()`, and every base copy
    # written from a brief before this release is on disk stripped. Those
    # machines would each hit one spurious conflict on their first merge.
    on_disk = current
    base, current, theirs = (one_trailing_newline(s) for s in (base, current, theirs))
    try:
        result = (merge or merge3)(base, current, theirs, theirs_version=theirs_version)
    except Exception as exc:  # noqa: BLE001 - MergeTooLarge, and anything else, must not lose text
        # THE FILE IS LEFT EXACTLY AS IT IS. Its edits are unsent, not lost, and
        # the next reconcile tries again against a fresher head.
        return Merged(detail=f"could not merge the {label} locally ({exc}); left as it is")
    # Against the file as it was read, not its newline-normalized copy: a file
    # with no final newline (an HTML summary draft) otherwise reads as moved.
    if read_text(where.document) != on_disk:
        # It moved again inside the lock's own window. Writing now would drop
        # whatever arrived; the next reconcile merges from a newer base.
        return Merged(detail="file changed while merging; next reconcile will merge it")
    write_text_atomic(where.document, result.text, mode=0o600)
    if result.conflicted:
        return Merged(
            conflicted=True,
            wrote=True,
            detail=(
                f"{result.conflict_count} conflict(s) written into {where.document}; "
                "resolve the markers and they sync next session"
            ),
        )
    return Merged(wrote=True)
