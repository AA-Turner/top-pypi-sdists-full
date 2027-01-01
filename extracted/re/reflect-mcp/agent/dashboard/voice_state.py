# @scry.entry
# id: code.voice-state-owner~35e91db9
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "topic:voice"
#   - "voice"
#   - "topic:dashboard"
#   - "dashboard"
#   - "topic:shared-state"
#   - "shared-state"
#   - "topic:file-lock"
#   - "file-lock"
#   - "scope:dashboard"
# summary: >
#   Decides which dashboard process may write the live /voice state files
#   in agent/runtime/state/. The first process to take an exclusive flock
#   on voice-state.lock in that folder is the owner and keeps the lock
#   until it exits. Every other process (a --no-login preview on another
#   port, a pytest run, a script that imports the app) gets a private
#   temp folder instead: path(p) returns p for the owner and
#   <temp folder>/<file name> for everyone else. voice_page (job store,
#   music event log), voice_turn_log and voice_music_search (search
#   cache, played log) ask path() each time they read or write. Only the
#   owner runs the dashboard's background loops that write live state or
#   call a model (app._when_owner). A process
#   that is not the owner asks for the lock again at most every two
#   seconds, so it takes over once the owner has exited. Files outside
#   the live folder (a test's tmp_path, REFLECT_VOICE_JOBS_FILE) are
#   returned unchanged and take no lock. Also: voice_state, voice state
#   owner, voice-state.lock, second dashboard, throwaway dashboard,
#   --no-login preview, running asks marked lost, voice-jobs.json,
#   scratch folder, reflect-dash-voice temp dir, flock, LIVE_DIR.
# rationale: >
#   voice_page._load_jobs() runs when the app is imported and rewrites
#   every running ask in voice-jobs.json as lost in a restart. A second
#   dashboard process did that to asks the live dashboard was still
#   running. The rule that prevented it (set REFLECT_VOICE_JOBS_FILE
#   first) depended on each wake remembering it and was missed on
#   2026-12-17.
# applies: >
#   starting a second reflect-dash, adding a /voice state file, changing
#   the voice job store, debugging asks that are not saved to
#   voice-jobs.json, debugging a missing voice turn log
# seeded_questions:
#   - "Which dashboard process owns the voice job store?"
#   - "Why does a second dashboard not write voice-jobs.json?"
#   - "voice-state.lock"
#   - "Is a --no-login preview safe for running voice asks?"
#   - "Why is the live dashboard writing voice state to a temp folder?"
# @scry.entry.end
"""Which dashboard process owns the live /voice state files.

See the marker above for the rule. The public surface is ``path(p)``,
``is_owner()``, ``holds_lock()`` and ``owner_pid()``.
"""
from __future__ import annotations

import atexit
import logging
import os
import tempfile
import threading
import time
from pathlib import Path

from agent.lib.root import resolve_project_root

_log = logging.getLogger(__name__)

# The folder the lock guards. Files anywhere else are never redirected.
LIVE_DIR = resolve_project_root() / "agent" / "runtime" / "state"
LOCK_NAME = "voice-state.lock"

# A process that is not the owner asks again at most this often.
RETRY_S = 2.0

_guard = threading.Lock()
_lock_fh = None            # open lock file; held until the process exits
_no_lock = False           # no flock here, or the lock file cannot be opened
_last_try = 0.0
_scratch: Path | None = None


def _try_claim() -> bool:
    """Take the lock if it is free. Caller holds _guard."""
    global _lock_fh, _no_lock, _last_try
    if _lock_fh is not None or _no_lock:
        return True
    now = time.monotonic()
    if _last_try and now - _last_try < RETRY_S:
        return False
    _last_try = now
    try:
        import fcntl  # noqa: PLC0415
    except ImportError:  # no flock on this platform: behave as one process
        _no_lock = True
        return True
    try:
        LIVE_DIR.mkdir(parents=True, exist_ok=True)
        fh = open(LIVE_DIR / LOCK_NAME, "a+")  # noqa: SIM115
    except OSError as exc:
        _log.warning("voice_state: cannot open %s: %s", LIVE_DIR / LOCK_NAME, exc)
        _no_lock = True
        return True
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        fh.close()
        return False
    try:
        fh.seek(0)
        fh.truncate()
        fh.write(f"{os.getpid()}\n")
        fh.flush()
    except OSError:
        pass  # the pid is for people reading the file; the lock is held
    _lock_fh = fh
    if _scratch is not None:
        _log.warning(
            "voice_state: this process (pid %s) now owns the /voice state in "
            "%s; what it wrote to %s stays there", os.getpid(), LIVE_DIR, _scratch)
    return True


def owner_pid() -> int | None:
    """The pid written by the process that last took the lock, if readable."""
    try:
        return int((LIVE_DIR / LOCK_NAME).read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return None


def is_owner() -> bool:
    """True when this process may write the live /voice state files."""
    with _guard:
        return _try_claim()


def holds_lock() -> bool:
    """True when this process already owns the live folder. Unlike
    is_owner() it never tries to take the lock, so a process that waits
    for ownership cannot take it from a dashboard that is restarting."""
    with _guard:
        return _lock_fh is not None or _no_lock


def _drop_empty(folder: Path) -> None:
    """At exit: remove the private folder if nothing was written to it."""
    try:
        folder.rmdir()
    except OSError:
        pass


def _scratch_dir() -> Path:
    """This process's private folder. Caller holds _guard."""
    global _scratch
    if _scratch is None:
        _scratch = Path(tempfile.mkdtemp(prefix=f"reflect-dash-voice-{os.getpid()}-"))
        atexit.register(_drop_empty, _scratch)
        _log.warning(
            "voice_state: another dashboard process (pid %s) owns the /voice "
            "state in %s; this process (pid %s) keeps its /voice asks, logs "
            "and cache in %s", owner_pid(), LIVE_DIR, os.getpid(), _scratch)
    return _scratch


def path(p: Path) -> Path:
    """Where this process reads and writes the state file p.

    p itself when p is outside the live folder, or when this process owns
    the live folder. Otherwise the same file name in this process's
    private temp folder.
    """
    p = Path(p)
    if p.parent != LIVE_DIR:
        return p
    with _guard:
        if _try_claim():
            return p
        return _scratch_dir() / p.name
