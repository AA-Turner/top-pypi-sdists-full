"""Point a queued big-file upload at bytes on the machine that sends it: the pod spill's import (its spilled copy) and a
taken home copy (the file's own path). Either way the bytes are hashed again before a part goes."""

from __future__ import annotations

import errno
import os
import socket
import stat
import time
from pathlib import Path
from typing import Any, Callable

from .... import errors

#: On a home copy's upload state (`outbox.home_copy`): what its node logged, so the machine that takes the copy sends
#: the file only when its own copy of it has those bytes (`resume_from_source`). `host`, `sha256`, `size`; `on`: the
#: machine that pointed the upload at the file, which a different one does again (its stat differs).
HOME_COPY_KEY = "home_copy"
#: On `rebase_from`: the bytes hashed again must have its sha256, or the upload is a dead letter (`_finish_rebase`).
MUST_MATCH_KEY = "must_match"
#: A stat that fails with one of these says the file is not there for this machine: a dead letter. Any other (an NFS
#: timeout, a stale handle, EIO) is the storage now, not the file: the upload waits and asks again.
NOT_HERE_ERRNOS = frozenset({errno.ENOENT, errno.ENOTDIR, errno.EACCES, errno.EPERM, errno.ELOOP, errno.ENAMETOOLONG})
#: How long an upload waits after a stat that failed for a reason that may pass.
_STAT_RETRY_SECONDS = 60.0


def set_staged_bytes(state: dict, path: str | Path, found: os.stat_result | None) -> bool:
    """``state`` reads ``path`` (stat ``found``, None when it cannot be read). Its identity is that file's when its
    length is the logged one (`identity.size`), else the logged one is kept and the drain's check refuses it (a dead
    letter). Whether the length matched."""
    state["staged_path"] = str(path)
    identity = state.get("identity") if isinstance(state.get("identity"), dict) else {}
    if found is None or found.st_size != identity.get("size"):
        return False
    state["identity"] = {"dev": found.st_dev, "ino": found.st_ino, "size": found.st_size,
                         "mtime_ns": found.st_mtime_ns}
    return True


def reset_hash(op: dict, state: dict, *, expected: str | None = None) -> None:
    """Hash ``op``'s bytes again before any part goes (`_run_steps`), then `_finish_rebase` keeps its server upload
    only when they have its sha256 (a part already sent is never sent again). ``expected``: the sha256 they must have,
    else the upload is a dead letter, never a new upload of other bytes (a home copy)."""
    upload = op["upload"]
    if expected is not None:
        # The server upload is kept only when it was made for these bytes: one the node made before a change in place
        # (its own `rebase_from`, mid-rehash) holds another version's parts (Codex on #7334).
        # An upload left for other bytes is never aborted from here: the server sweeps it once idle.
        pending = state.get("rebase_from")
        if isinstance(pending, dict):
            made_for, kept_id = pending.get("blob"), pending.get("upload_id")
            if not pending.get(MUST_MATCH_KEY):  # its node's `start_rebase` counted a rehash this one replaces
                state["rebases"] = max(0, int(state.get("rebases") or 0) - 1)
        else:
            made_for, kept_id = upload.get("blob"), state.get("upload_id")
        state["rebase_from"] = {"blob": expected, "upload_id": kept_id if made_for == expected else None,
                                MUST_MATCH_KEY: True}
        for key in ("changed_seen", "changed_since", "kept_across_change"):
            state.pop(key, None)  # the node's settle after a change in place: these are other bytes now
    elif state.get("upload_id") and not isinstance(state.get("rebase_from"), dict):
        state["rebase_from"] = {"blob": upload["blob"], "upload_id": state["upload_id"]}
    state["state"] = "staged"
    upload["blob"] = None


def resume_from_source(op: dict, save: Callable[[], None], client: Any = None) -> None:
    """A taken home copy's upload (`HOME_COPY_KEY`): point it at its file on this machine, when that file is readable
    here with the size its node logged, and have it hashed against the logged sha256 before a part goes; the server
    lists the parts it holds, so only the missing ones go. Raises `errors.ValidationError` (a dead letter that says
    which file on which machine and why) otherwise, unless ``client``'s server already holds every byte (`_is_whole`).
    Nothing for any other upload, or one this machine pointed already."""
    state = op.get("multipart") if isinstance(op.get("multipart"), dict) else {}
    copy = state.get(HOME_COPY_KEY)
    if not isinstance(copy, dict):
        return
    from ....delivery.journal.uploads import is_drain_fenced

    if is_drain_fenced():
        # Only an unfenced service takes a copy; a fenced caller naming a path here learns nothing of it (no stat).
        raise errors.ValidationError("a fenced caller's drain sends no home copy's upload", status=422)
    here = socket.gethostname()
    if copy.get("on") == here:
        return
    source = (op.get("upload") or {}).get("src_path")
    expected, size = copy.get("sha256"), copy.get("size")
    from ....delivery.journal.contract import is_blob_name

    if not isinstance(source, str) or not os.path.isabs(source) or not is_blob_name(expected) \
            or not isinstance(size, int):
        raise _refuse(op, "its copy does not say which file or which bytes were logged")
    try:
        found = _find_source(op, state, copy, source, size, here, save)
    except errors.ValidationError:
        if _is_whole(client, op, state, expected, save):
            return  # every byte is on the server: the file is not needed, and its upload is never aborted
        raise
    copy.pop("unreadable_since", None)
    state["stage_mode"] = "none"  # the person's own file: never deleted (`release_staged`)
    set_staged_bytes(state, source, found)
    reset_hash(op, state, expected=expected)
    copy["on"] = here
    save()


def _is_whole(client: Any, op: dict, state: dict, expected: str, save: Callable[[], None]) -> bool:
    """Whether the server holds every byte of this upload already (the node sent its last part; the server verifies
    or verified it): a file gone or changed since is no reason to abort it (Devin on #7334). The server's word for
    the upload decides, never the copy's own `state`, which may be a save older than the node's last part (review of
    #7334). A restart it may need later finds no staged bytes here (`_check_staged`): a dead letter, never a send of
    other bytes."""
    upload_id = state.get("upload_id")
    if client is None or not upload_id or (op.get("upload") or {}).get("blob") != expected:
        return False
    pending = state.get("rebase_from")
    if isinstance(pending, dict) and pending.get("blob") != expected:
        return False  # its upload was made for older bytes (a rehash whose server read failed): never "whole"
    found = get_server_state(client, op)  # a failed read raises: the drain waits
    if found not in HOLDS_EVERY_BYTE:
        return False
    state["state"] = found
    save()
    return True


#: The server's states of an upload that holds every byte: never aborted from a home copy's taker.
HOLDS_EVERY_BYTE = frozenset({"verifying", "verified"})


def get_server_state(client: Any, op: dict) -> str | None:
    """The server's state of ``op``'s upload (`upload_id`); raises what the read raised."""
    from probe.sdk.artifact.storage_handlers.multipart.doors import _status

    return (_status(client, op["upload"], op["multipart"]["upload_id"]) or {}).get("state")


def _find_source(op: dict, state: dict, copy: dict, source: str, size: int, here: str,
                 save: Callable[[], None]) -> os.stat_result:
    """``source``'s stat on this machine: a regular file of the logged ``size`` it may read. Raises `_refuse` else,
    or `OpInProgress` for a read that may pass (for up to 7 days)."""
    try:
        found = os.stat(source)
    except OSError as error:
        if error.errno not in NOT_HERE_ERRNOS:
            from ....delivery.outbox.drain.report import OpInProgress
            from .multipart import STAGED_TTL_SECONDS

            since = copy.setdefault("unreadable_since", time.time())
            if isinstance(since, (int, float)) and time.time() - since < STAGED_TTL_SECONDS:
                state["state"] = "busy"  # waiting, so it never holds the queue's one upload turn (`lanes`)
                save()
                raise OpInProgress(f"{source} cannot be read on {here} right now ({error.strerror}); trying again",
                                   retry_after=_STAT_RETRY_SECONDS) from None
        raise _refuse(op, f"{source} cannot be read on {here} ({error.strerror})") from None
    if not stat.S_ISREG(found.st_mode):
        raise _refuse(op, f"{source} on {here} is not a regular file")
    if found.st_size != size:
        raise _refuse(op, f"{source} on {here} is {found.st_size} bytes, not the {size} logged: it changed since")
    if not os.access(source, os.R_OK):
        raise _refuse(op, f"{source} cannot be read on {here} (permission denied)")
    return found


def describe_unsendable(op: dict, why: str) -> str:
    """A home copy's upload that cannot be sent from here, in plain words: which file, logged on which machine, why."""
    copy = ((op.get("multipart") or {}).get(HOME_COPY_KEY)) or {}
    source = (op.get("upload") or {}).get("src_path") or "a big file"
    node = copy.get("host") or "another machine"
    return (f"{source}, logged on {node} and queued there during an outage, could not be sent from "
            f"{socket.gethostname()}: {why}. Log it again from a machine that has it.")


def _refuse(op: Any, why: str) -> errors.ValidationError:
    return errors.ValidationError(describe_unsendable(op, why), status=422)
