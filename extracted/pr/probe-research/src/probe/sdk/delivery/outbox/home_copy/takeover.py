"""take_ended_copies: a Probe service sharing the home sends a copy once the scheduler of every job whose writes it
holds says that job ended; until then it waits and says why. Details: DESIGN.md."""

from __future__ import annotations

import contextlib
import json
import os
import secrets
import shutil
import time
from pathlib import Path
from typing import NamedTuple

from probe.foundation.compat.compat import StrEnum

from .home_copy import (
    TAKEN_LIST_FILE, TAKEN_PREFIX, TAKING_PREFIX, TEMP_DIRNAME, DESCRIPTOR_FILE, list_home_copies, read_descriptor,
)

#: A copy with no descriptor holds no write (its owners go in before any): removed once this old.
_BARE_KEEP_SECONDS = 7 * 86_400.0
#: How long a `probe outbox status` read waits for the home's copies and their scheduler's answer, all in: past it (a
#: home that stopped answering, a slow slurmctld) the read says so and goes on; a later read finds the answer or says
#: so at once while that look is still stuck (S6). `run_on_home` adds up to two hand-backs to the look's own bound.
STATUS_LOOK_SECONDS = 5.0
#: Why a copy held after a take it undid waits, until the next look puts it back.
_HELD_WHY = "a take was undone and its copy could not be put back yet; the next look puts it back"


class _Taken(StrEnum):
    TAKEN = "taken"
    #: Not taken: another service took or put it back, its machine removed it, or it went back to the copies.
    NOT_TAKEN = "not_taken"
    #: Not taken and not put back: held in `.taking-`, where no drain reads it and its machine finds it.
    HELD = "held"


class CopyLook(NamedTuple):
    #: How many copies were taken (now `rank-copy-*` queues the stranded look drains).
    taken: int
    #: Each copy still waiting (by its name, held mid-take too) -> why, in plain words.
    waiting: dict[str, str]


def take_ended_copies(now: float | None = None) -> CopyLook:
    """Take each copy whose every owner ended (`job_state`) by renames (`_take`), so two services never both take one
    and a copy's machine removing it never races a half-taken one; a copy left mid-take (`.taking-`) is finished when
    its owners ended, else put back. Unknown (no Slurm here, another cluster, an error, a timeout) waits. Blocking
    (the scheduler's commands): a thread."""
    from probe.foundation.outbox_root import get_home_outbox_root

    home = get_home_outbox_root()
    moment = time.time() if now is None else now
    taken, waiting = 0, {}
    for folder, owners, why in _read_copy_verdicts(moment, should_prune=True):
        name = _split_taking_name(folder.name)[0] if folder.name.startswith(TAKING_PREFIX) else folder.name
        if why is not None:
            if folder.name.startswith(TAKING_PREFIX) and _put_back(folder) is _Taken.HELD:
                why = f"{why}; {_HELD_WHY}"
            waiting[name] = why
            continue
        outcome = _take(folder, home, owners) if home is not None else _Taken.NOT_TAKEN
        if outcome is _Taken.TAKEN:
            taken += 1
        elif outcome is _Taken.HELD:
            waiting[name] = _HELD_WHY
    return CopyLook(taken, waiting)


def describe_home_copies() -> dict:
    """`probe outbox status`'s fields on the home's copies: `home_copies`, each copy with the jobs it waits on and why
    it waits (None: due to be taken), or `home_copies_unread` when the home or the scheduler did not answer within
    `STATUS_LOOK_SECONDS` (less when the read's deadline is nearer) or an earlier look is still stuck (S6); {} when
    there is none. Asks the scheduler like a takeover look, on a thread of the home's own; takes nothing; never
    raises."""
    from probe.foundation.outbox_root import get_home_outbox_root

    from ...journal.hung_mount.hung_mount import HAND_BACK_SECONDS
    from ...sink import run_on_home
    from ...transport.deadlines import deadline_remaining

    def look() -> list[dict]:
        try:
            judged = _read_copy_verdicts(time.time(), should_prune=False)
        except Exception:  # noqa: BLE001 -- a status read never fails on the home's copies
            return []
        return [{"copy": str(folder), "jobs": [owner.describe() for owner in owners], "waits_for": why}
                for folder, owners, why in judged]

    home = get_home_outbox_root()
    if home is None:
        return {}
    bound = deadline_remaining(STATUS_LOOK_SECONDS) - 2 * HAND_BACK_SECONDS
    found = run_on_home(look, None, home, bound=bound) if bound > 0 else None
    if found is None:
        return {"home_copies_unread": "the home or its job scheduler did not answer in time"}
    return {"home_copies": found} if found else {}


def _read_copy_verdicts(moment: float, *, should_prune: bool) -> list[tuple[Path, list, str | None]]:
    """``(copy, owners, why it waits or None once every owner ended)``, with one batched scheduler ask. A copy with no
    descriptor (its machine died before its first) is removed once old when ``should_prune``."""
    from probe.foundation.job_state import JobInstance, JobState, read_job_states

    owners_by_copy: dict[Path, list] = {}
    judged: list[tuple[Path, list, str | None]] = []
    for folder in list_home_copies():
        found = read_descriptor(folder)
        if not found:
            if should_prune:
                _remove_if_bare(folder, moment)
                if folder.name.startswith(TAKING_PREFIX):
                    _remove_if_shell(folder)
            continue
        owners = [JobInstance.from_record(record) for record in found.get("owners") or []]
        if not owners or None in owners:
            judged.append((folder, [], "its copy names no job a scheduler can end"))
            continue
        owners_by_copy[folder] = owners
    verdicts = read_job_states(owner for owners in owners_by_copy.values() for owner in owners) \
        if owners_by_copy else {}
    for folder, owners in owners_by_copy.items():
        not_ended = [verdicts[owner] for owner in owners if verdicts[owner].state is not JobState.ENDED]
        judged.append((folder, owners, not_ended[0].why if not_ended else None))
    return judged


def _take(folder: Path, home: Path, owners: list) -> _Taken:
    """Take ``folder`` in two renames. First out of the copies' folder to `.taking-<name>-<token>` (unless a look
    before left it there), where no drain reads it and its machine saves nothing into it; then a check that the
    owners it was judged by are still all of them (its machine may have added a job, a requeued one, while Slurm was
    asked, and a copy's descriptor names a job before any of its writes: `HomeCopy._save_owners`); then the home
    outbox's pause; then the list of what it holds (`_write_taken_list`), which its machine hands off; then the rename
    to `rank-copy-<name>-<token>`, a queue every drain finds and the proof its machine reads before it hands its
    writes off (`HomeCopy.read_fate`). A copy that fails a step goes back, or, when that rename fails too, stays held
    in `.taking-` (round 5 on #7300: a failed back-out once sent a live job's copy)."""
    if folder.name.startswith(TAKING_PREFIX):
        taking = folder
    else:
        taking = folder.with_name(f"{TAKING_PREFIX}{folder.name}-{secrets.token_hex(4)}")
        try:
            os.rename(folder, taking)
        except OSError:
            return _Taken.NOT_TAKEN  # another service took it, or its machine removed it
    if _read_owner_records(taking) != sorted(json.dumps(owner.to_record(), sort_keys=True) for owner in owners):
        return _put_back(taking)  # waits for the job it gained
    try:
        _copy_home_pause(taking, home)
    except Exception:  # noqa: BLE001 -- a pause that cannot be carried over: not taken now, the next look tries
        return _put_back(taking)
    if not (taking / DESCRIPTOR_FILE).exists():
        # Another service's look moved it on before the pause, which then made an empty queue at its name: never a
        # taken queue (its machine would read it as proof), nor put back (review on #7300).
        _remove_if_shell(taking)
        return _Taken.NOT_TAKEN
    try:
        _write_taken_list(taking)
    except FileNotFoundError:
        return _Taken.NOT_TAKEN  # another service's look took it or put it back
    except OSError:
        return _put_back(taking)
    name, token = _split_taking_name(taking.name)
    target = home / f"{TAKEN_PREFIX}{name}-{token}"
    try:
        if os.path.lexists(target):  # a token met twice: a rename onto an empty folder would succeed
            raise FileExistsError(target)
        os.rename(taking, target)
    except FileNotFoundError:
        return _Taken.NOT_TAKEN  # another service's look took it or put it back
    except OSError:
        return _put_back(taking)
    shutil.rmtree(target / TEMP_DIRNAME, ignore_errors=True)
    with contextlib.suppress(OSError):
        (target / DESCRIPTOR_FILE).unlink()
    return _Taken.TAKEN


def _put_back(taking: Path) -> _Taken:
    """``taking`` back to its name in the copies' folder, where its machine saves into it again; HELD when it cannot
    go (that name taken, a rename that failed): it stays in `.taking-`, never under a name a drain reads."""
    name, _token = _split_taking_name(taking.name)
    back = taking.with_name(name)
    if not os.path.lexists(taking):
        return _Taken.NOT_TAKEN  # another service's look moved it on
    if not (taking / DESCRIPTOR_FILE).exists():
        return _Taken.NOT_TAKEN if _remove_if_shell(taking) else _Taken.HELD
    try:
        if os.path.lexists(back):
            return _Taken.HELD
        os.rename(taking, back)
    except FileNotFoundError:
        return _Taken.NOT_TAKEN  # another service's look moved it on
    except OSError:
        return _Taken.HELD
    return _Taken.NOT_TAKEN


def _write_taken_list(taking: Path) -> None:
    """Write at ``taking``'s top every file it holds (`TAKEN_LIST_FILE`), the writes its machine then hands off: in
    `.taking-` no save lands, so the list is exactly what this take sends, whatever its drain has sent by the time the
    machine looks (review of round 5 fixes on #7300). Rewritten (replaced whole) by each look that finishes a take,
    and never removed while the copy lives: a put-back copy keeps a stale one, which its machine never reads and the
    next take replaces, so a service putting a copy back never strips the list another one's take then carries.
    Staged in the copy's temp folder, which the take removes once renamed: a loser's staged file never outlives a
    take another service finished (it would keep the taken queue from the empty-queue prune). Raises OSError."""
    skipped = {TEMP_DIRNAME, DESCRIPTOR_FILE, TAKEN_LIST_FILE}
    files = sorted(relative.as_posix() for relative in (path.relative_to(taking) for path in taking.rglob("*")
                                                        if not path.is_dir())
                   if relative.parts[0] not in skipped)
    temp = taking / TEMP_DIRNAME
    temp.mkdir(exist_ok=True, mode=0o700)  # raises once another service moved the copy on
    staged = temp / f"taken-{os.getpid()}-{secrets.token_hex(4)}"
    descriptor = os.open(staged, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(descriptor, "w") as handle:
        handle.write(json.dumps({"files": files}) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(staged, taking / TAKEN_LIST_FILE)


def _split_taking_name(taking: str) -> tuple[str, str]:
    """`.taking-<name>-<token>` -> (name, token)."""
    name, _, token = taking[len(TAKING_PREFIX):].rpartition("-")
    return name, token


def _read_owner_records(folder: Path) -> list[str]:
    return sorted(json.dumps(record, sort_keys=True) for record in read_descriptor(folder).get("owners") or [])


def _remove_if_bare(folder: Path, moment: float) -> None:
    """A copy whose machine died before its first descriptor holds no write: gone once old."""
    with contextlib.suppress(OSError):
        if moment - folder.stat().st_mtime > _BARE_KEEP_SECONDS and not (folder / DESCRIPTOR_FILE).exists():
            shutil.rmtree(folder, ignore_errors=True)


def _remove_if_shell(folder: Path) -> bool:
    """Remove ``folder`` when it is an empty queue a pause copy made at a `.taking-` name another service had moved
    on: no descriptor, and no file below its top (a queue's status, lock and pause marker only; a copy's writes,
    producers and credential queues all sit in folders). Whether it is gone."""
    with contextlib.suppress(OSError):
        if (folder / DESCRIPTOR_FILE).exists():
            return False
        if any(path.is_file() or path.is_symlink() for child in folder.iterdir() if child.is_dir()
               for path in child.rglob("*")):
            return False
        shutil.rmtree(folder)
        return True
    return not os.path.lexists(folder)


def _copy_home_pause(folder: Path, home: Path) -> None:
    """Hold ``folder`` under the home outbox's pause before it becomes a queue every drain finds: `probe outbox pause`
    marks the queues it finds and the home's outbox, never a copy (Devin on #7300). Ends when the home's does."""
    from ...journal.journal import Journal

    Journal(folder).copy_pause_from(home)
