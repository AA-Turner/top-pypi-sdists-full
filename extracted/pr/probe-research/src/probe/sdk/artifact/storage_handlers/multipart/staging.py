"""Stage an immutable file copy within the outbox's disk budget, verify it is unchanged, delete unread copies."""

from __future__ import annotations
import os
import shutil
import stat
import time
from pathlib import Path
from typing import Any

from probe.generated.units import BYTES_PER_MIB, SECONDS_PER_HOUR

from .... import errors
from .....foundation.durable.durable import file_lock, fsync_directory, try_clone
from probe.sdk.artifact.storage_handlers.multipart.queue import _live_op_ids, list_letters, list_letters_waiting_for_run
#: An orphaned staged copy (its op gone) is kept this long before gc.
_ORPHAN_GRACE_SECONDS = SECONDS_PER_HOUR


def staged_dir(journal: Any) -> Path:
    return Path(journal.dir) / "multipart" / "staged"


def _private(path: Path) -> Path:
    """``path`` and ``multipart/`` above it, owner-only (0700) whatever the umask."""
    Path(path.parent.parent).mkdir(parents=True, exist_ok=True)
    for level in (path.parent, path):
        try:
            level.mkdir(mode=0o700)
        except FileExistsError:
            pass
        try:
            os.chmod(level, 0o700)
        except OSError:
            pass
    return path


def _identity(st: os.stat_result) -> dict:
    # Not ctime: making the hardlink itself changes it.
    return {
        "dev": st.st_dev,
        "ino": st.st_ino,
        "size": st.st_size,
        "mtime_ns": st.st_mtime_ns,
    }


def _free_bytes(directory: Path) -> int:
    return shutil.disk_usage(directory).free


def _floor(journal: Any) -> int:
    """The outbox's own free-space floor (#2054), 0 when it has none."""
    try:
        return max(0, int(journal._free_floor()))
    except Exception:  # noqa: BLE001 -- no floor known: no floor
        return 0


def _pinned(journal: Any, directory: Path) -> tuple[int, int]:
    """(bytes, count) of the staged copies of uploads still queued (`<op id>.src`, or a rename's `<op id>.<tag>.src`)."""
    live = _live_op_ids(journal)
    total = count = 0
    try:
        names = [name for name in os.listdir(directory) if name.endswith(".src") and name.split(".", 1)[0] in live]
    except OSError:
        return 0, 0
    for name in names:
        try:
            total += (directory / name).stat().st_size
            count += 1
        except OSError:
            continue
    return total, count


class StageRefused(Exception):
    """Could not stage within the budget; the caller records a reference row and warns."""


def stage(journal: Any, src: str, op_id: str, *, allow_copy: bool = True, can_link: bool = True,
          staged_name: str | None = None) -> dict:
    """Make the immutable copy the upload reads. Returns the op's ``multipart`` staging
    fields; raises `StageRefused` with the reason.

    ``allow_copy=False`` refuses rather than copy: output capture stages at run close
    on the caller's thread, where a gigabyte cross-filesystem copy has no deadline (D18); it keeps a pointer.
    ``can_link=False`` never hardlinks: a private copy (reflink or copy) the caller's later writes cannot change,
    for bytes whose digest is pinned (`probe outbox rename`). ``staged_name``: the copy's file name stem when not
    ``op_id`` (`<op id>.<tag>`: a renamed letter keeps its op id, and `<op id>.src` may be the copy it is staged from)."""
    directory = _private(staged_dir(journal))
    stem = staged_name or op_id
    dest = directory / f"{stem}.src"
    size = os.stat(src).st_size
    floor = _floor(journal)
    free = _free_bytes(directory)
    pinned, waiting = _pinned(journal, directory)
    if free - floor < pinned + size:
        mib = BYTES_PER_MIB
        raise StageRefused(
            f"it could not be staged for a later upload: {free // mib} MiB free on the outbox's "
            f"disk, less its {floor // mib} MiB floor, does not cover its {size // mib} MiB"
            + (f" and the {pinned // mib} MiB of {waiting} upload(s) still waiting" if waiting else "")
        )
    mode = "hardlink"
    try:
        if not can_link:
            raise OSError("a private copy is asked for")
        os.link(src, dest)
    except OSError:
        temporary = directory / f".{stem}.tmp"
        temporary.unlink(missing_ok=True)
        try:
            if try_clone(src, str(temporary)):
                mode = "reflink"
            elif not allow_copy:
                raise StageRefused(
                    "it is on another filesystem than the outbox, and output capture does not "
                    "copy a big file at a run's close"
                )
            else:
                shutil.copyfile(src, temporary)
                mode = "copy"
            os.chmod(temporary, 0o600)
            with open(temporary, "rb+") as handle:  # its bytes durable before its name (as `snapshot_file`)
                os.fsync(handle.fileno())
            os.replace(temporary, dest)
        finally:
            temporary.unlink(missing_ok=True)
    fsync_directory(directory)
    return {
        "staged_path": str(dest),
        "stage_mode": mode,
        "identity": _identity(os.stat(dest)),
        "staged_at": time.time(),
    }


def gc_staging(journal: Any, *, now: float | None = None) -> int:
    """Delete staged files nothing will read: a copy whose op is gone and a kill-cut
    partial (``.<op>.tmp``), once `_ORPHAN_GRACE_SECONDS` old. A LIVE op's copy is
    left: the op gives up 7 days after its first create (`get_ttl_start`), and one never
    sent keeps it until it is sent or dead-lettered. Ages by ctime (a hardlink's
    mtime is its source's). Returns how many went."""
    directory = staged_dir(journal)
    try:
        names = os.listdir(directory)
    except FileNotFoundError:
        return 0
    now = time.time() if now is None else now
    # Under the queue's append lock, as `outbox/held` moves an op between ops/ and held/: a move
    # between this scan's two listings would read as no op at all and lose the copy (R9).
    with file_lock(Path(journal.dir) / ".append.lock"):
        kept = _live_op_ids(journal) | _list_kept_for_their_run(journal, now) | _list_renames_stopped(journal)
        return _remove_unread(directory, names, kept, now)


def _list_renames_stopped(journal: Any) -> set[str]:
    """Op ids of letters in `multipart/failed/` a stopped `probe outbox rename` owns (`RENAME_PENDING_KEY`): the copy
    it staged is what the next rename sends, its file perhaps gone since."""
    from probe.sdk.delivery.ops.ops import RENAME_PENDING_KEY

    return {str(op.get("op_id")) for _path, op in list_letters(journal) if RENAME_PENDING_KEY in op}


def _list_kept_for_their_run(journal: Any, now: float) -> set[str]:
    """Op ids set aside with their deferred run's refused create (`list_letters_waiting_for_run`) whose copy is kept:
    only within `STAGED_TTL_SECONDS` of `_get_kept_since`, the limit `advance` holds a queued op to, and while the run
    is not discarded (`CREATE_DISCARDED_KEY`). Past either nothing would send the copy, so it goes (#6897 F1)."""
    from probe.sdk.artifact.storage_handlers.multipart.multipart import STAGED_TTL_SECONDS  # call time: it imports this
    from probe.sdk.delivery.ops.ops import CREATE_DISCARDED_KEY

    return {
        str(op.get("op_id")) for _path, op in list_letters_waiting_for_run(journal)
        if not op.get(CREATE_DISCARDED_KEY)
        and now - _get_kept_since(op.get("multipart") or {}) < STAGED_TTL_SECONDS
    }


def get_ttl_start(state: dict) -> float | None:
    """When an upload's `STAGED_TTL_SECONDS` starts: the server first took it (#33), not its staging, so a run that
    lands a week late still sends its bytes. An upload an older release started: its staging. None: not sent yet."""
    if state.get("first_send_at") is not None:
        return float(state["first_send_at"])
    return float(state.get("staged_at") or 0) if state.get("upload_id") else None


def _get_kept_since(state: dict) -> float:
    """A set-aside copy's start: its TTL's, or its staging when never sent (nothing else would end it, #6897 F1)."""
    started = get_ttl_start(state)
    return float(state.get("staged_at") or 0) if started is None else started


def _remove_unread(directory: Path, names: list, live: set, now: float) -> int:
    removed = 0
    for name in names:
        partial = name.startswith(".") and name.endswith(".tmp")
        if not partial and name.split(".", 1)[0] in live:
            continue
        path = directory / name
        try:
            age = now - path.stat().st_ctime
        except FileNotFoundError:
            continue
        if age > _ORPHAN_GRACE_SECONDS:
            path.unlink(missing_ok=True)
            removed += 1
    return removed


def release_discarded(journal: Any, letters: list) -> None:
    """Delete the staged copies of big files' dead letters a person discarded (`discard_failed_counts`): nothing sends
    one again, and `gc_staging` would take it only at a later drain, an hour past its last change. By name, never by a
    letter's ``staged_path``: that is its writer's word (T9.24 C1), and a person's discard is never fenced. A copy a
    live op still names (its op id queued again) stays. Run under the queue's append lock. Never raises."""
    from probe.sdk.delivery.journal.contract import is_plain_name

    try:
        live = _live_op_ids(journal)
        ids = {str(op.get("op_id") or "") for op in letters if isinstance(op, dict)}
        ids = {op_id for op_id in ids if op_id and is_plain_name(op_id) and op_id not in live}
        if ids and _can_walk_without_links():
            _unlink_copies(journal, ids)
    except Exception:  # noqa: BLE001 -- a copy left behind is still `gc_staging`'s
        pass


def _can_walk_without_links() -> bool:
    """Whether this platform opens, lists, stats and unlinks by folder fd without following a link (not Windows)."""
    return (hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY") and os.listdir in os.supports_fd
            and {os.open, os.stat, os.unlink} <= os.supports_dir_fd and os.stat in os.supports_follow_symlinks)


def _get_queue_parts(directory: Path) -> tuple[Path, list[str]]:
    """The folder above the outbox root, and the folder names from the root down to the queue's own: `delivery-v1`,
    `credential-v1/<fp>` and `credential-v1/<fp>/delivery-v1` queues sit under the root (`Journal.namespaces`)."""
    from probe.sdk.delivery.ops.ops import CREDENTIAL_NAMESPACE, DELIVERY_NAMESPACE

    base, parts = Path(directory), []
    if base.name == DELIVERY_NAMESPACE:
        base, parts = base.parent, [base.name]
    if base.parent.name == CREDENTIAL_NAMESPACE:
        base, parts = base.parent.parent, [CREDENTIAL_NAMESPACE, base.name, *parts]
    return base.parent, [base.name, *parts]


def _unlink_copies(journal: Any, op_ids: set) -> None:
    """Unlink the regular files `<op id>.*` of ``op_ids`` in `multipart/staged/`. Every folder from the outbox root
    down is opened without following a link: a writer that swapped one for a link to the person's home reaches
    nothing. A name that vanished or changed since the listing is skipped."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    base, parts = _get_queue_parts(Path(journal.dir))
    fds = [os.open(base, os.O_RDONLY | os.O_DIRECTORY)]  # above the outbox: the person's own path, links and all
    try:
        for part in (*parts, "multipart", "staged"):
            fds.append(os.open(part, flags, dir_fd=fds[-1]))
        staged = fds[-1]
        for name in os.listdir(staged):
            if name.split(".", 1)[0] not in op_ids:
                continue
            try:
                if stat.S_ISREG(os.stat(name, dir_fd=staged, follow_symlinks=False).st_mode):
                    os.unlink(name, dir_fd=staged)  # never follows a link, even one swapped in since
            except OSError:
                continue
    finally:
        for fd in fds:
            os.close(fd)


def release_staged(state: dict) -> None:
    """Delete this upload's staged copy (never the caller's own file). A fenced drain deletes only a copy staged in its
    own outbox (`need_staged_bytes`): the op's ``staged_path`` is the caller's word, and may name any file (T9.24 C1)."""
    from probe.sdk.delivery.journal.uploads import need_staged_bytes

    if state.get("stage_mode") not in ("hardlink", "reflink", "copy"):
        return
    path = state.get("staged_path")
    if not path:
        return
    try:
        path = need_staged_bytes(path)
    except errors.ValidationError:
        return
    Path(path).unlink(missing_ok=True)


class StagedChanged(errors.ValidationError):
    """A HARDLINKED staged copy changed: the caller rewrote its file in place. Still a 422 for old callers; the queued
    upload's drain skips it for a newer version, or restarts from the newest bytes (newest wins, DESIGN.md)."""


def get_staged_identity(state: dict) -> dict | None:
    """The staged copy's identity now, or None when it is gone."""
    try:
        return _identity(os.stat(state["staged_path"]))
    except OSError:
        return None


def _check_staged(state: dict) -> None:
    """The staged copy is unchanged, or nothing more is sent (permanent: the drain records a reference row).
    A changed hardlink raises `StagedChanged`; a reflink or copy is private, so a change there is corruption, and the
    sync door (``none``) has its caller waiting. A fenced caller's drain reads only a copy staged in its outbox (H1)."""
    from probe.sdk.delivery.journal.uploads import need_staged_bytes

    need_staged_bytes(state["staged_path"])
    try:
        st = os.stat(state["staged_path"])
    except FileNotFoundError:
        raise errors.ValidationError(
            "the staged copy of this artifact is gone", status=422
        ) from None
    if _identity(st) != state["identity"]:
        changed = StagedChanged if state.get("stage_mode") == "hardlink" else errors.ValidationError
        raise changed(
            "the staged copy of this artifact changed while it was uploading (a hardlink "
            "shares the file the program rewrote in place); nothing more is sent",
            status=422,
        )
