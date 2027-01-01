"""The retired mark: no service starts for background work on this computer until a new sign-in. Probe refused its
login for good (alerting audit T6), or it left a shared home (`UNINSTALLED_HERE`, F1 N-D7). One file per computer,
`<service root>/retired-<machine key>.json`."""

from __future__ import annotations

import contextlib
import errno
import hashlib
import json
import os
import shutil
import time
import uuid
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path

from ..agent_command import SIGN_IN_HINT, TURN_ON_HINT
from ..durable.durable import file_lock, write_json_atomic
from ..service_api import paths

#: A this-computer uninstall (F1 N-D7): off until `probe login` on this computer. No key's fingerprint matches its
#: own, so no accepted call, stale-key look or later refusal clears or replaces it.
UNINSTALLED_HERE = "uninstalled_here"
#: What every surface says while Probe is off here by its own uninstall: the key may still work, so never "refused".
OFF_HERE_NOTICE = f"Probe is switched off on this computer. To turn it on, {TURN_ON_HINT}."
#: The mark's other cause.
LOGIN_REFUSED_NOTICE = ("Probe refused this computer's login for good (its key was revoked, the computer removed, or its "
                        f"team or account deleted). To record here again, {SIGN_IN_HINT}")
#: A folder that cannot be locked at all (no lock daemon on a network folder): the mark is looked at and changed
#: unlocked, as `transcripts.capture_gate._lock` does, rather than every login failing and every refusal dropped.
UNLOCKABLE_ERRNOS = frozenset({errno.ENOLCK, errno.ENOTSUP, errno.EOPNOTSUPP})
#: How long a mark write or clear waits for another process's (each holds it for one read and at most two renames
#: or unlinks: the sign-in's clear sets the hook queue folder aside, then removes the mark).
LOCK_WAIT_S = 5.0


@dataclass(frozen=True)
class RetiredMark:
    """Which login was refused (its key's sha256, never the key), why, by which server, and when."""

    fingerprint: str
    reason: str
    base_url: str
    at: float

    @property
    def is_uninstalled_here(self) -> bool:
        return self.reason == UNINSTALLED_HERE


def get_fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def save_retired_mark(token: str, reason: str, base_url: str) -> None:
    """Write the mark for `token` (a uniquely named temp file, then a rename). Never over `UNINSTALLED_HERE`: a 401
    after the uninstall's revoke would turn it into a refusal. Never raises: the next refusal writes it."""
    with contextlib.suppress(OSError), _hold_lock():
        if not is_uninstalled_here():
            _write(RetiredMark(get_fingerprint(token), reason, base_url, time.time()))


def save_uninstalled_here_mark(device_id: str) -> None:
    """Turn Probe off on this computer until `probe login` here (F1 N-D7). Raises OSError when it cannot be
    written: the uninstall stops before anything else changes."""
    with _hold_lock():
        _write(RetiredMark(_get_uninstalled_fingerprint(device_id), UNINSTALLED_HERE, "", time.time()))


def _get_uninstalled_fingerprint(device_id: str) -> str:
    return get_fingerprint(f"{UNINSTALLED_HERE}:{device_id}")


def _write(mark: RetiredMark) -> None:
    write_json_atomic(paths.get_retired_mark_path(), asdict(mark), indent=None, mode=0o600)


@contextlib.contextmanager
def _hold_lock() -> Iterator[None]:
    """One process at a time looks at the mark and then writes or removes it (`retired-<machine key>.lock`): a
    refusal or a clear that read the mark before an `UNINSTALLED_HERE` landed never replaces or removes it. A folder
    that cannot be locked (UNLOCKABLE_ERRNOS) goes on unlocked. Raises OSError (`AppendLockBusy` past LOCK_WAIT_S)."""
    path = paths.get_retired_mark_path()
    paths.private_dir(path.parent)
    with contextlib.ExitStack() as stack:
        try:
            stack.enter_context(file_lock(path.with_suffix(".lock"), timeout=LOCK_WAIT_S, should_make_parent=False))
        except OSError as exc:
            if exc.errno not in UNLOCKABLE_ERRNOS:
                raise
        yield


def load_retired_mark() -> RetiredMark | None:
    """The mark, or None (none, or one that cannot be read: it is written whole, so that is not ours)."""
    return _read_mark(paths.get_retired_mark_path())


def _read_mark(path: Path) -> RetiredMark | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return RetiredMark(str(data["fingerprint"]), str(data["reason"]), str(data["base_url"]), float(data["at"]))
    except (OSError, ValueError, TypeError, KeyError):
        return None


@dataclass(frozen=True)
class DepartedComputers:
    """The computers that left this shared home (`UNINSTALLED_HERE`): they never count as another user of it."""

    machine_keys: frozenset[str]
    fingerprints: frozenset[str]

    def has_machine_key(self, machine_key: str) -> bool:
        return machine_key in self.machine_keys

    def has_device(self, device_id: str) -> bool:
        return _get_uninstalled_fingerprint(device_id) in self.fingerprints


def load_departed_computers() -> DepartedComputers:
    """Every `UNINSTALLED_HERE` mark under the service root, by machine key (its file name) and by device id (its
    fingerprint). Never raises: a root that cannot be listed has none."""
    keys, fingerprints = set(), set()
    try:
        names = [entry.name for entry in os.scandir(paths.root_dir())]
    except OSError:
        names = []
    for name in names:
        if not (name.startswith(paths.RETIRED_MARK_PREFIX) and name.endswith(".json")):
            continue
        mark = _read_mark(paths.root_dir() / name)
        if mark is not None and mark.is_uninstalled_here:
            keys.add(name[len(paths.RETIRED_MARK_PREFIX):-len(".json")])
            fingerprints.add(mark.fingerprint)
    return DepartedComputers(frozenset(keys), frozenset(fingerprints))


def is_uninstalled_here() -> bool:
    """Is Probe off on this computer by its own uninstall (`UNINSTALLED_HERE`)?"""
    mark = load_retired_mark()
    return mark is not None and mark.is_uninstalled_here


def get_off_here_notice() -> str | None:
    """`OFF_HERE_NOTICE` while Probe is off on this computer by its own uninstall, else None. Never raises."""
    try:
        return OFF_HERE_NOTICE if is_uninstalled_here() else None
    except Exception:  # noqa: BLE001 -- a status line never breaks the command
        return None


def get_retired_notice() -> str:
    """Why a retired computer records nothing, and what turns it on. Never raises."""
    return get_off_here_notice() or LOGIN_REFUSED_NOTICE


def explain_no_service() -> str:
    """Why no service was started on a retired computer, for the SDK's line. Never raises."""
    return get_off_here_notice() or (f"Probe refused this machine's login for good, so none is started. To sign in again, "
                                     f"{SIGN_IN_HINT}")


def describe_retired(is_off_here: bool | None = None) -> str:
    """Why this computer is retired, for a log line: its own switch, or a refused login. Never raises."""
    is_off = bool(get_off_here_notice()) if is_off_here is None else is_off_here
    return ("Probe is switched off on this computer" if is_off
            else "Probe refused this machine's login for good")


def clear_retired_mark(fingerprint: str | None = None) -> None:
    """Services start again (a new sign-in, or the key taken again). With `fingerprint`, only while the mark
    still names that key: a refusal another process just wrote for the current login stays. Never an
    `UNINSTALLED_HERE` mark (`clear_uninstalled_here_mark`). Never raises."""
    with contextlib.suppress(OSError), _hold_lock():
        mark = load_retired_mark()
        if mark is not None and mark.is_uninstalled_here:
            return
        if fingerprint is not None and (mark is None or mark.fingerprint != fingerprint):
            return
        paths.get_retired_mark_path().unlink()


@dataclass(frozen=True)
class TurnedOnHere:
    """What `clear_uninstalled_here_mark` did. `still_off_reason`: why the mark stays ("could not remove <path>
    (<reason>)"), None once Probe is on here. `queue_kept`: why the hook queue could not be set aside (its old
    events may replay). `leftover`: the set-aside folder that could not be deleted, and why (nothing reads it; the
    service deletes it at its next start)."""

    still_off_reason: str | None = None
    queue_kept: str | None = None
    leftover: str | None = None

    @property
    def is_still_off(self) -> bool:
        return self.still_off_reason is not None


def clear_uninstalled_here_mark() -> TurnedOnHere:
    """`probe login` on this computer: Probe is on here again. Only that sign-in calls this. Under the lock, while the
    mark still stands, this computer's hook queue folder is renamed aside (one rename): no service starting before
    the mark goes replays events spooled while it was off. The set-aside folder is deleted after the lock. Never
    raises: a mark that stays is `still_off_reason`, for the sign-in to say."""
    path = paths.get_retired_mark_path()
    aside: Path | None = None
    queue_kept = still_off_reason = leftover = None
    try:
        with _hold_lock():
            mark = load_retired_mark()
            if mark is None or not mark.is_uninstalled_here:
                return TurnedOnHere()
            aside, queue_kept = _set_queue_aside()
            path.unlink(missing_ok=True)
    except OSError as exc:
        still_off_reason = f"could not remove {path} ({exc.strerror or exc})"
    if aside is not None:
        leftover = _delete_set_aside(aside)
    return TurnedOnHere(still_off_reason, queue_kept, leftover)


def _delete_set_aside(aside: Path) -> str | None:
    """Delete the set-aside queue folder. None once it is gone: a service starting meanwhile may delete it, or part
    of it, first (`HookQueue._remove_dropped`), and a missing file is no failure. Else what is left, and why."""
    for _attempt in range(3):
        try:
            shutil.rmtree(aside)
            return None
        except FileNotFoundError:
            if not aside.exists():
                return None
        except OSError as exc:
            return f"{aside} ({exc.strerror or exc})"
    return f"{aside} (files kept disappearing while it was deleted)"


def _set_queue_aside() -> tuple[Path | None, str | None]:
    """Rename this computer's hook queue folder to a sibling no service reads. (where it went, None when there was
    none or it could not move; why it could not)."""
    queue = paths.hook_queue_dir()
    aside = queue.with_name(f"{queue.name}{paths.DROPPED_HOOK_QUEUE_INFIX}{uuid.uuid4().hex}")
    try:
        os.rename(queue, aside)
    except FileNotFoundError:
        return None, None
    except OSError as exc:
        return None, f"could not set {queue} aside ({exc.strerror or exc})"
    return aside, None
