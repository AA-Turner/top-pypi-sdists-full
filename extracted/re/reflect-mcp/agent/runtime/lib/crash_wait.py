# @scry.entry
# id: code.crash-wait~a07c2cfb
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:crash-wait"
#   - "crash-wait"
#   - "topic:crash-backoff"
#   - "crash-backoff"
#   - "topic:wake-lock"
#   - "wake-lock"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The crash wait of the dispatcher, kept in a file. When a wake's
#   process is killed it leaves a wake.lock that names a process that is
#   no longer alive (a dead lock). Whoever removes a dead lock (the
#   holder's check process in agent.lib.tick.fire_if_signal_cli, the
#   routing pass in agent.runtime.dispatch._is_instance_busy, or the
#   status reader in agent.cli.ops.track._resolve_runtime_state) calls
#   reap_dead_lock here. Under an exclusive flock on the holder's folder
#   it writes .crash-backoff.timestamp beside the lock, reads the lock
#   once more, removes it, and then emits one track.recovered event.
#   The mark is written before the lock is removed, so a holder whose
#   wake was killed always has its dead lock or its mark. The dispatcher
#   does not start that holder for 300 seconds from the second in which
#   the mark was written, even with unread mail, an open followup or a
#   next-wake-by in the past, and routing rule 4 gives it no new mail.
#   The holder's check process prints one tick-log line per wait. A lock
#   that names no process (empty, unreadable) is not a death. A wake
#   started by hand is not held. Also: .crash-backoff.timestamp, crash
#   back-off, dead lock, stale lock, orphaned wake.lock, dead pid,
#   reap_dead_lock, current, note_once, WAIT_S, track.recovered,
#   dead_pid_in_wake_lock, found_by, crash_wait_until, tick log
#   "crash wait", killed wake, OOM kill, started every minute, mark
#   first, mark before the removal, third read, flock, _guard,
#   _lock_state, one owner of a death.
# rationale: >
#   Before reflect-mcp 0.10.210 the mark was written only when a routing
#   pass read the dead lock before the holder's own check process did,
#   and nothing read instance 0's mark, so a holder whose wake was
#   killed every time was started every minute (crimes-worker,
#   2026-12-01 to 2026-12-05: 7,197 starts, one a minute).
# applies: >
#   changing how long the dispatcher waits after a wake was killed,
#   reading why a holder with backlog was not started, adding a reader
#   that removes a dead wake.lock, counting wake deaths from the events
#   log, clearing a crash wait by hand
# seeded_questions:
#   - "Why did the dispatcher not start a holder for five minutes after its wake died?"
#   - "Where is the crash wait stored?"
#   - "What writes .crash-backoff.timestamp?"
#   - "How do I count wakes that were killed?"
#   - "How do I clear a crash wait by hand?"
#   - "crash wait tick log line"
#   - "dead wake.lock removed"
# @scry.entry.end
"""File-backed crash wait for a holder whose wake process died.

A holder is one instance of one track.  Its ``wake.lock`` and its mark
``.crash-backoff.timestamp`` lie side by side in the holder's folder:
``tracks/<track>/`` for instance 0, ``tracks/<track>/.instances/<n>/``
for the others.

The first line of the mark holds the epoch second in which the mark was
written, directly before the dead lock is removed.  ``key=value`` lines
follow::

    1797532000
    pid=12345
    found_by=check
    logged=1

``pid`` is the process the dead lock named.  ``found_by`` is the reader
that removed it: ``check`` (the holder's check process), ``routing``
(the dispatcher's routing pass) or ``status-read`` (a track listing).
``logged`` is 1 once the tick-log line of this wait was printed, so one
wait gets one line (see ``note_once``).  A mark with the first line
only is the form written before reflect-mcp 0.10.210; it is read as a
wait whose line was already printed.

One death gives one wait.  A reader changes a holder's lock and mark
only while it holds an exclusive ``flock`` on the holder's folder
(``_guard``).  Inside it the reader reads the lock again: the first
reader finds the dead pid, writes the mark, reads the lock a third
time, removes the lock and owns the death; every later reader finds no
lock and does nothing.

The order is: the mark, the third read, the removal.  The mark is
written before the lock is removed, so at every moment a holder whose
wake was killed has its dead lock or its mark, and a check process that
looks between the steps of another reader starts no wake.

The third read is for the processes that do not take the guard.  It
has three results.  The lock names the dead process still: it is
removed.  The lock file is not there (a process running code older
than the guard removed it): the mark stays, and nothing else is done.
The lock file is there and does not name the dead process (a wake
started by hand wrote its own lock over the dead one; an empty or
unreadable file counts as that): the mark is put back as it was before
the call and the lock is left.  See ``reap_dead_lock``.

This is not the rate-limit hold (``rate-limit-hold.json``,
code.rate-limit-hold~694bcb7c): a reader of either file can tell a
crash from a refusal.  A holder under both is started when both have
ended.

A wake killed by ``reflect panic`` gets no crash wait: it was killed
on the originator's order.  The dispatcher is halted under panic and its
first run after ``reflect panic clear`` deletes the dead locks itself;
the track listing, the one reader that runs in between, asks
``agent.lib.killswitch.panic_in_effect`` and starts no wait.

Every function swallows file errors.  A mark that cannot be read counts
as no wait, which costs one wake start.
"""
from __future__ import annotations

import contextlib
import fcntl
import os
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from agent.lib.wake_lock import read_lock_pid

FILE_NAME = ".crash-backoff.timestamp"
WAIT_S = 300  # seconds from the second the mark holds
EVENT_REASON = "dead_pid_in_wake_lock"

FOUND_BY_CHECK = "check"
FOUND_BY_ROUTING = "routing"
FOUND_BY_STATUS_READ = "status-read"


@dataclass(frozen=True)
class Wait:
    started_at: int
    pid: int = 0          # 0: not recorded (a mark in the one-line form)
    found_by: str = ""
    logged: bool = False

    @property
    def until(self) -> int:
        return self.started_at + WAIT_S

    def remaining(self, now: Optional[float] = None) -> float:
        now = time.time() if now is None else now
        return max(0.0, self.until - now)


def holder_dir(track_dir: Path, instance_n: int = 0) -> Path:
    """The folder that holds one holder's wake.lock and mark."""
    track_dir = Path(track_dir)
    if instance_n >= 1:
        return track_dir / ".instances" / str(instance_n)
    return track_dir


def instance_of(holder: Path) -> int:
    """The instance number a holder folder belongs to (0 for a track's own)."""
    holder = Path(holder)
    if holder.parent.name == ".instances" and holder.name.isdigit():
        return int(holder.name)
    return 0


def track_dir_of(holder: Path) -> Path:
    holder = Path(holder)
    if holder.parent.name == ".instances" and holder.name.isdigit():
        return holder.parent.parent
    return holder


def runtime_root_for(track_dir: Path) -> Optional[Path]:
    """``<root>/agent/runtime`` for a track folder that lies at
    ``<root>/agent/runtime/tracks/<track>``, else None.

    None keeps a caller that was handed some other folder (a test's
    temp folder) from writing an event into a runtime it does not
    belong to.
    """
    track_dir = Path(track_dir)
    tracks = track_dir.parent
    if tracks.name == "tracks" and tracks.parent.name == "runtime":
        return tracks.parent
    return None


def mark_path(holder: Path) -> Path:
    return Path(holder) / FILE_NAME


def lock_pid(lock: Path) -> Optional[int]:
    """The process a wake.lock names, or None when it names none
    (missing, empty, unreadable, not a positive number).

    Reads the file with the shared reader of wake.lock
    (agent.lib.wake_lock.read_lock_pid), so every reader of a lock
    agrees on the pid it holds.
    """
    pid = read_lock_pid(Path(lock))
    return pid if pid is not None and pid > 0 else None


def pid_alive(pid: int) -> bool:
    """True if a process with this pid exists (signal 0 asks, sends nothing)."""
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True  # exists, owned by another user
    except Exception:  # noqa: BLE001
        return False


def read(holder: Path) -> Optional[Wait]:
    """The stored wait, whether or not it has ended."""
    try:
        lines = mark_path(holder).read_text(encoding="utf-8").splitlines()
        started_at = int(lines[0].strip())
    except Exception:  # noqa: BLE001 (missing, unreadable, wrong shape)
        return None
    fields: dict[str, str] = {}
    for line in lines[1:]:
        key, sep, value = line.partition("=")
        if sep:
            fields[key.strip()] = value.strip()
    if not fields:
        return Wait(started_at=started_at, logged=True)
    try:
        pid = int(fields.get("pid", "0") or 0)
    except ValueError:
        pid = 0
    return Wait(
        started_at=started_at,
        pid=pid,
        found_by=fields.get("found_by", ""),
        logged=fields.get("logged", "0") == "1",
    )


def _write(holder: Path, w: Wait) -> bool:
    text = (
        f"{w.started_at}\n"
        f"pid={w.pid}\n"
        f"found_by={w.found_by}\n"
        f"logged={1 if w.logged else 0}\n"
    )
    try:
        holder = Path(holder)
        holder.mkdir(parents=True, exist_ok=True)
        tmp = holder / f"{FILE_NAME}.{os.getpid()}.tmp"
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, mark_path(holder))
        return True
    except Exception:  # noqa: BLE001
        return False


_GUARD_TRIES = 40        # times 25 ms: a reader waits one second at most
_GUARD_SLEEP_S = 0.025


@contextlib.contextmanager
def _guard(holder: Path):
    """One reader at a time changes a holder's lock and mark.

    Takes an exclusive ``flock`` on the holder's folder, so it needs no
    file of its own, and gives it back when the block ends or the
    process dies.  The readers are the holder's check process, the
    routing pass and every track listing (dashboard, CLI, MCP server),
    each in its own process.

    A reader never waits more than a second.  If the folder cannot be
    opened or the lock is not free by then, the block runs without it:
    the mark is still written before the lock is removed, and the
    removal of the lock still lets one reader through.
    """
    fd = None
    try:
        fd = os.open(str(holder), os.O_RDONLY)
        for _ in range(_GUARD_TRIES):
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                time.sleep(_GUARD_SLEEP_S)
    except OSError:
        pass
    try:
        yield
    finally:
        if fd is not None:
            try:
                os.close(fd)  # closing gives the flock back
            except OSError:
                pass


def clear(holder: Path) -> bool:
    """Remove the mark.  True when a file was removed."""
    try:
        mark_path(holder).unlink()
        return True
    except Exception:  # noqa: BLE001 (missing counts as not removed)
        return False


def current(holder: Path, now: Optional[float] = None) -> Optional[Wait]:
    """The wait if it has not ended yet, else None.

    A mark whose wait has ended is removed, so a holder outside a wait
    has no mark.
    """
    w = read(holder)
    if w is None:
        return None
    now = time.time() if now is None else now
    if now < w.until:
        return w
    with _guard(holder):
        # Read again: a reader may have started a new wait since.
        w = read(holder)
        if w is not None and now < w.until:
            return w
        clear(holder)
    return None


_LOCK_SAME = "same"    # the file names the dead process still
_LOCK_GONE = "gone"    # the file is not there
_LOCK_OTHER = "other"  # the file is there and does not name it


def _lock_state(lock: Path, pid: int) -> str:
    """What ``lock`` holds now, against the dead process ``pid``.

    One read of the file tells the three results apart; ``lock_pid``
    cannot, since it gives None for a missing file and for an empty one.
    A file that is there and empty, unreadable, or naming another
    process (alive or dead) is ``_LOCK_OTHER``.
    """
    try:
        text = Path(lock).read_text()
    except FileNotFoundError:
        return _LOCK_GONE
    except (OSError, ValueError):
        return _LOCK_OTHER
    for line in text.splitlines():
        line = line.strip()
        if line.isdigit():
            # The first line of digits is the pid, as in
            # agent.lib.wake_lock.read_lock_pid.
            return _LOCK_SAME if int(line) == pid else _LOCK_OTHER
    return _LOCK_OTHER


def _put_back(holder: Path, before: Optional[Wait]) -> None:
    """Make the mark what it was before this call wrote it."""
    if before is not None:
        _write(holder, before)
    else:
        clear(holder)


def reap_dead_lock(
    lock: Path,
    track: str,
    *,
    found_by: str,
    runtime_root: Optional[Path] = None,
    now: Optional[float] = None,
) -> Optional[Wait]:
    """Remove ``lock`` if it names a dead process and start the crash
    wait of its holder.  Returns the wait that was started, else None.

    None means nothing was done: there is no lock, it names no process,
    its process is alive, another reader has this death, or the lock
    cannot be removed.  A caller that gets None goes on as if this
    function had not been called.

    On a death it does four things, in this order, the first three
    under the holder's guard (``_guard``):

      1. writes the mark, 300 seconds from ``now``;
      2. reads the lock a third time (the first read is before the
         guard, the second directly after it is taken);
      3. removes the lock;
      4. emits one ``track.recovered`` event (reason
         ``dead_pid_in_wake_lock``) into ``runtime_root``, or into the
         runtime the lock's track folder lies in.  No event when neither
         is known.

    The mark comes first, so no check process sees a holder with
    neither its dead lock nor its mark.  At the second read a reader
    that finds the lock gone, or naming another process, does nothing,
    so one death gives one mark and one event.

    The third read has three results:

      - the lock names the dead process still: go on to the removal;
      - the lock file is not there: a process that does not take the
        guard removed it while the mark was written.  The mark stays as
        this call wrote it, None is returned, no event is written;
      - the lock file is there and does not name the dead process
        (another process, an empty file, a file that cannot be read): a
        wake started by hand wrote its lock over the dead one.  The
        mark is put back as it was before the call, the lock is left,
        None is returned, no event is written.

    The third read keeps the time between the last read and the removal
    to a few instructions.  It does not close it: a wake started by
    hand does not take the guard.

    A lock that cannot be removed is no death on record: the mark is
    put back as it was before the call.

    The tick-log line is not written here: the holder's check process
    prints it (``note_once``), whichever reader found the lock.
    """
    lock = Path(lock)
    pid = lock_pid(lock)
    if pid is None or pid_alive(pid):
        return None
    holder = lock.parent
    with _guard(holder):
        if lock_pid(lock) != pid:
            return None  # another reader has this death
        before = read(holder)
        started = int(time.time() if now is None else now)
        w = Wait(started_at=started, pid=pid, found_by=found_by, logged=False)
        wrote = _write(holder, w)
        # The third read, directly before the removal.  A process that
        # does not take the guard may have changed the lock while the
        # mark was written.
        third = _lock_state(lock, pid)
        if third == _LOCK_GONE:
            # Removed since the second read, by a process that does not
            # take the guard (code older than this rule) or whose guard
            # was not free in time.  That process has the death and its
            # event.  The mark stays, so the wait holds whether or not
            # that process writes one.
            return None
        if third == _LOCK_OTHER:
            # The file is there and no longer names the dead process: a
            # wake started by hand has written its lock over the dead
            # one (agent/runtime/wake.py empties the file, then writes
            # its pid, so an empty file is such a lock too).  That lock
            # is not this reader's to remove and there is no death to
            # wait for.
            if wrote:
                _put_back(holder, before)
            return None
        try:
            lock.unlink()
        except FileNotFoundError:
            # Removed between the third read and this line.  As for a
            # lock found gone at the third read: the mark stays.
            return None
        except OSError:
            if wrote:
                _put_back(holder, before)
            return None
    instance_n = instance_of(holder)
    root = runtime_root or runtime_root_for(track_dir_of(holder))
    if root is not None:
        try:
            from agent.runtime.events import emit_event  # noqa: PLC0415

            emit_event(
                "track.recovered",
                track=track,
                wake_id="orphan-reap",
                payload={
                    "orphaned_pid": pid,
                    "reason": EVENT_REASON,
                    "instance": instance_n,
                    "found_by": found_by,
                    "crash_wait_until": _iso(w.until),
                },
                runtime_root=Path(root),
            )
        except Exception:  # noqa: BLE001 (an event must never stop a tick)
            pass
    return w


def _iso(epoch: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(epoch))


def holder_name(track: str, instance_n: int = 0) -> str:
    """How a holder is named in a tick-log line: ``track`` or ``track/n2``."""
    return f"{track}/n{instance_n}" if instance_n >= 1 else track


def log_line(holder: str, w: Wait) -> str:
    """The tick-log line for one wait."""
    who = f"wake process {w.pid} died" if w.pid else "wake process died"
    return (
        f"[{holder}] crash wait: {who}, its wake.lock was removed, "
        f"not started before {_iso(w.until)}"
    )


def note_once(holder_path: Path, holder: str, w: Wait) -> Optional[str]:
    """The tick-log line for this wait the first time it is asked for,
    None after that.  One wait, one line, however many ticks skip it.

    The mark is read again under the holder's guard and rewritten with
    ``logged=1``; the rewrite keeps the mark's time.  If the mark now
    holds another wait (a second death since ``w`` was read), nothing is
    written and None is returned: that wait gets its line at the next
    check.  If the mark is gone it is not put back; the line is
    returned, because this check does skip the holder.

    If the mark cannot be rewritten the line is returned again on the
    next tick: a repeated line is better than a wait nobody can see.
    """
    if w.logged:
        return None
    with _guard(holder_path):
        cur = read(holder_path)
        if cur is not None:
            if (cur.started_at, cur.pid) != (w.started_at, w.pid):
                return None
            if cur.logged:
                return None
            _write(holder_path, replace(cur, logged=True))
    return log_line(holder, w)
