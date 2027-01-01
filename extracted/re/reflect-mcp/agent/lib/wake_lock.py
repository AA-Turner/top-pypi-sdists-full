# @scry.entry
# id: code.wake-lock-guard~91256dea
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:wake-lock"
#   - "wake-lock"
#   - "wake.lock"
#   - "topic:wake-lifecycle"
#   - "wake-lifecycle"
#   - "topic:multi-instance"
#   - "multi-instance"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The start guard and the exit rule for an instance's wake.lock.
#   check_start reads the pid in wake.lock before a wake process writes
#   any state: the wake starts when the file is absent, holds no pid,
#   holds this process's pid (the dispatcher wrote it before the exec),
#   holds a dead pid, or holds the pid of a launcher that is an ancestor
#   of this process (uv run). It refuses when the pid is a running wake
#   this process was started from inside (the inherited
#   REFLECT_WAKE_PID names it) or any other live process. release_own
#   deletes wake.lock at exit only when the pid in it is this
#   process's. Also holds the shared read_lock_pid and pid_alive.
#   Also: second wake of one instance, duplicate wake, reflect-wake
#   --help started a wake, wake.lock overwritten, wake.lock removed
#   while running, REFLECT_WAKE_PID, launcher ancestor, is_ancestor,
#   parent_pid, mark_running_wake, refusal_line, exit code 3.
# rationale: >
#   wake.py wrote its pid over wake.lock without reading it and deleted
#   the file at exit without checking whose pid it held. A wake process
#   started from a shell inside a running wake became a second wake of
#   the same instance, and its exit left the first wake with no lock
#   (lesson.reflect-wake-any-argument-starts-a-second-wake~0420d817).
# applies: >
#   changing how a wake is started, changing what a launcher writes to
#   wake.lock before it execs, debugging a wake that refuses to start,
#   debugging two wakes of one instance, reading wake.lock from new code
# seeded_questions:
#   - "Why did reflect-wake refuse to start?"
#   - "What stops a second wake of the same instance?"
#   - "When does a wake delete wake.lock?"
#   - "wake.lock holds another live pid"
#   - "REFLECT_WAKE_PID what sets it"
#   - "reflect-wake exit code 3"
# @scry.entry.end
"""Start guard and exit rule for an instance's ``wake.lock``.

``wake.lock`` holds one pid.  Three kinds of process write it:

* the dispatcher's tick (``agent/lib/tick.py``) writes its own pid and
  then execs the wake, so the wake has the pid already in the file, or
  is a child of it when the exec goes through ``uv run``;
* ``start_wake`` (``agent/cli/ops/wake.py``) writes the pid of the wake
  process it has just started;
* the wake itself (``agent/runtime/wake.py``) writes its own pid once
  it is running.

A wake process calls :func:`check_start` before it writes anything.
"""
from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping, Optional

# A running wake puts its own pid here.  Every process started from
# inside the wake inherits it, which is how a wake process tells "the
# pid in wake.lock is a running wake I was started from" apart from
# "the pid in wake.lock is the launcher that started me".
WAKE_PID_ENV = "REFLECT_WAKE_PID"

# Exit status of a wake process that refused to start over a live lock.
# 2 is taken (human.flag track, bad arguments).
EXIT_LOCK_HELD = 3

_MAX_ANCESTOR_HOPS = 64


def read_lock_pid(lock_path: Path) -> Optional[int]:
    """Return the pid ``lock_path`` holds, or None when it holds none."""
    try:
        content = Path(lock_path).read_text()
    except (OSError, ValueError):
        return None
    for line in content.splitlines():
        line = line.strip()
        if line.isdigit():
            return int(line)
    return None


def pid_alive(pid: int) -> bool:
    """Return True when a process with ``pid`` exists and is ours to signal."""
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ProcessLookupError):
        return False


def parent_pid(pid: int) -> Optional[int]:
    """Return the parent pid of ``pid``, or None when it cannot be read."""
    try:
        stat = Path(f"/proc/{pid}/stat").read_text()
        # "<pid> (<comm>) <state> <ppid> ..."; comm may hold spaces and ")".
        return int(stat.rsplit(")", 1)[1].split()[1])
    except (OSError, ValueError, IndexError):
        pass
    try:  # no /proc (macOS)
        out = subprocess.run(
            ["ps", "-o", "ppid=", "-p", str(pid)],
            capture_output=True, text=True, timeout=5,
        ).stdout.strip()
        return int(out) if out.isdigit() else None
    except (OSError, ValueError, subprocess.SubprocessError):
        return None


def is_ancestor(pid: int, of: Optional[int] = None) -> bool:
    """Return True when ``pid`` is a parent, grandparent, ... of ``of``."""
    current = os.getpid() if of is None else of
    for _ in range(_MAX_ANCESTOR_HOPS):
        parent = os.getppid() if current == os.getpid() else parent_pid(current)
        if parent is None or parent <= 0:
            return False
        if parent == pid:
            return True
        if parent == 1:
            return False
        current = parent
    return False


@dataclass(frozen=True)
class StartCheck:
    """What :func:`check_start` found.

    ``reason`` is one of: ``free`` (no file, or no pid in it), ``own``
    (this process's pid), ``dead`` (a pid that is not running),
    ``launcher`` (a live ancestor that is not a running wake),
    ``running_wake`` (the running wake this process was started from
    inside), ``foreign`` (any other live process).
    """

    ok: bool
    reason: str
    held_pid: Optional[int]


def check_start(
    lock_path: Path,
    *,
    pid: Optional[int] = None,
    environ: Optional[Mapping[str, str]] = None,
) -> StartCheck:
    """Decide whether this process may start a wake over ``lock_path``.

    Reads only.  Never raises: a wake that cannot read the lock starts,
    as it did before this guard existed.
    """
    me = os.getpid() if pid is None else pid
    env = os.environ if environ is None else environ
    try:
        held = read_lock_pid(lock_path)
        if held is None:
            return StartCheck(True, "free", None)
        if held == me:
            return StartCheck(True, "own", held)
        if not pid_alive(held):
            return StartCheck(True, "dead", held)
        if (env.get(WAKE_PID_ENV) or "").strip() == str(held):
            return StartCheck(False, "running_wake", held)
        if is_ancestor(held, of=me):
            return StartCheck(True, "launcher", held)
        return StartCheck(False, "foreign", held)
    except Exception:  # noqa: BLE001 - the guard must not stop a start
        return StartCheck(True, "free", None)


def refusal_line(check: StartCheck, lock_path: Path, *, pid: Optional[int] = None) -> str:
    """The one line a refused wake process prints."""
    me = os.getpid() if pid is None else pid
    if check.reason == "running_wake":
        why = (
            f"a wake of this instance is running (pid {check.held_pid}) "
            f"and this process (pid {me}) was started from inside it"
        )
    else:
        why = (
            f"it holds pid {check.held_pid}, a running process that is "
            f"neither this one (pid {me}) nor the launcher that started it"
        )
    return f"reflect-wake: not started, nothing written: {lock_path}: {why}."


def mark_running_wake(environ: Optional[dict] = None, *, pid: Optional[int] = None) -> None:
    """Record this wake's pid for every process started from inside it."""
    env = os.environ if environ is None else environ
    env[WAKE_PID_ENV] = str(os.getpid() if pid is None else pid)


def release_own(lock_path: Path, *, pid: Optional[int] = None) -> bool:
    """Delete ``lock_path`` when it holds this process's pid.

    Returns True when the file was deleted.  A file that holds another
    pid, or no pid, is left as it is: it is not this wake's lock.
    """
    me = os.getpid() if pid is None else pid
    if read_lock_pid(lock_path) != me:
        return False
    try:
        Path(lock_path).unlink()
        return True
    except FileNotFoundError:
        return False
