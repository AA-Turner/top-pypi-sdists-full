"""The windows that jobs under another host name left in the same state folder: a pod that was replaced on its volume, or
another machine of a shared home, whose jobs may be live. Which of them are over (DESIGN.md)."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from .....foundation.durable.run_lock import FOREIGN_STALE_SECONDS, ask_run_lock
from .....foundation.os_backend.filesystems import LockReach
from ..host_registry import _is_from_another_host, _record_alive, _registry
from ..log import RETAIN_SECONDS
from .leases import AT_WORK, Answer, LeaseBook, LeaseState
from .liveness import get_life_lock_path, have_same_reach, is_locked


#: Probe's server counts a run as dead once its processes were silent for this long (`app/runs/lifecycle`, the reaper).
SILENT_SECONDS = 900


class LockWord(Enum):
    """What the locks of a job say here."""

    HELD = "held"
    FREE = "free"  # but its machine may have lost it to the network
    GONE = "gone"  # free, on a disk that only one machine has: the job is dead
    NOTHING = "nothing"  # none is here, or a free one may be held where this machine cannot see it


class Fate(Enum):
    """Whether the job of a window is over."""

    OVER = "over"
    GOING = "going"
    MAYBE_GOING = "maybe going"  # it was at work a moment ago, and nothing here says that it died since
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Verdict:
    fate: Fate
    #: Why it is not known.
    why: str = ""
    #: Whether a later look may know more.
    can_change: bool = False
    is_unreachable: bool = False


@dataclass(frozen=True)
class Window:
    path: Path
    record: dict

    @property
    def run_id(self) -> str:
        return str(self.record["run_id"])

    @property
    def has_forked(self) -> bool:
        """Whether a process forked from the job wrote the run (`mark_forked_writer`). It may go on, and may have closed
        the lock it got from the job."""
        return any(self.path.parent.glob(f"{self.path.name}.writer-*"))

    def ask_locks(self) -> LockWord:
        if not (_is_from_another_host(self.record) or self.has_forked):  # this machine, renamed: its pids are here
            return LockWord.HELD if _record_alive(self.record) else LockWord.GONE
        life_lock = get_life_lock_path(self.path)
        is_held = is_locked(life_lock)
        if is_held:
            return LockWord.HELD
        if "lock_reach" not in self.record:  # an older package's job has its run's lock, which one process of a run holds
            is_held = ask_run_lock(self.run_id)
            return LockWord.NOTHING if is_held is None else LockWord.HELD if is_held else LockWord.FREE
        reach = self.record["lock_reach"]
        if is_held is None or not have_same_reach(life_lock, reach):
            return LockWord.NOTHING
        return LockWord.GONE if reach == LockReach.MACHINE and not self.has_forked else LockWord.FREE


class OtherHosts:
    """From look to look of one command: read in full once, then only the windows that are over or not known. The records
    of live jobs are left alone. It removes nothing."""

    def __init__(self, run_id: str | None, is_ours: Callable[[Window], bool], load_key: Callable[[dict], dict | None]) -> None:
        self._run_id, self._is_ours, self._load_key = run_id, is_ours, load_key
        self._book = LeaseBook()
        self._windows: dict[Path, Window] | None = None
        self._over: set[Path] = set()
        #: Session -> its last beat as the first answer had it.
        self._first_beats: dict[str, object] = {}
        #: Those whose job is over.
        self.over: list[Window] = []
        #: Those nobody can judge, or not yet.
        self.unknown: dict[Path, tuple[Window, Verdict]] = {}
        #: Records, or folders, that cannot be read.
        self.unreadable: list[str] = []

    def look(self, now: float) -> bool:
        """Whether one of them became known."""
        before = set(self.unknown)
        self._windows = self._read() if self._windows is None else self._read_again()
        words = {path: window.ask_locks() for path, window in self._windows.items() if path not in self._over}
        undecided = [self._windows[path] for path, word in words.items() if word in (LockWord.FREE, LockWord.NOTHING)]
        self._book.ask([(window.record, self._load_key(window.record)) for window in undecided], now)
        verdicts = {path: self._decide_fate(self._windows[path], word) for path, word in words.items()}
        self._over |= {path for path, verdict in verdicts.items() if verdict.fate is Fate.OVER}
        # Without a run named, another machine's job that was at work a moment ago is none of the command's business.
        live = (Fate.GOING,) if self._run_id else (Fate.GOING, Fate.MAYBE_GOING)
        for path, verdict in verdicts.items():
            if verdict.fate in live:
                del self._windows[path]
        self.over = [window for path, window in self._windows.items() if path in self._over]
        self.unknown = {path: (self._windows[path], verdict) for path, verdict in verdicts.items()
                        if verdict.fate not in (Fate.OVER, *live)}  # fmt: skip
        return bool(before - set(self.unknown))

    def _decide_fate(self, window: Window, word: LockWord) -> Verdict:
        """Over: its lock is free and could not get lost, or Probe's server knows of its death, or has not heard from it
        for long. A free lock across a network is not enough: a machine that is cut off loses it and works on."""
        if word in (LockWord.HELD, LockWord.GONE):
            return Verdict(Fate.GOING if word is LockWord.HELD else Fate.OVER)
        answer = self._book.get(window.run_id) or Answer(can_come_later=True)
        if answer.is_unreachable:
            return Verdict(Fate.UNKNOWN, "Probe's server cannot be reached", can_change=True, is_unreachable=True)
        session_id = str((window.record.get("writer") or {}).get("session_id"))
        leases = [lease for lease in answer.leases or () if lease.session_id == session_id
                  or (window.has_forked and lease.host == window.record.get("host"))]  # fmt: skip
        if not any(lease.session_id == session_id for lease in leases):
            return Verdict(Fate.UNKNOWN, "neither its lock nor Probe's server says it", can_change=answer.can_come_later)
        for lease in leases:
            if lease.state in AT_WORK and lease.last_beat_at > self._first_beats.setdefault(lease.session_id, lease.last_beat_at):
                return Verdict(Fate.GOING)  # it beat since the command began
        if any(lease.state in AT_WORK for lease in leases):
            fate = Fate.UNKNOWN if word is LockWord.FREE else Fate.MAYBE_GOING
            return Verdict(fate, "Probe's server heard from it a moment ago", can_change=True)
        long_enough = SILENT_SECONDS if word is LockWord.FREE else FOREIGN_STALE_SECONDS
        if all(lease.state == LeaseState.GONE or lease.get_silent_seconds() >= long_enough for lease in leases):
            return Verdict(Fate.OVER)
        return Verdict(Fate.UNKNOWN, f"Probe's server heard from it less than {long_enough / 60:.0f} minutes ago")

    # -- reading ---------------------------------------------------------------------------

    def _read(self) -> dict[Path, Window]:
        found: dict[Path, Window] = {}
        try:
            own = _registry()
        except OSError:
            return found  # no state folder: `list_unfinished` says so when it matters
        for folder in self._scan(own.parent):
            if folder.path == str(own) or not folder.is_dir(follow_symlinks=False):
                continue
            for file in self._scan(folder.path):
                if not file.name.endswith(".json") or (self._run_id and not file.name.startswith(f"{self._run_id}.")):
                    continue
                path = Path(file.path)
                try:
                    if time.time() - file.stat().st_mtime > RETAIN_SECONDS:
                        continue  # its own machine would have dropped it (`log._prune`)
                    window = self._load(path)
                except FileNotFoundError:
                    continue  # over meanwhile
                except (OSError, ValueError):
                    self.unreadable.append(str(path))
                    continue
                if window is not None and self._is_ours(window):
                    found[path] = window
        return found

    def _read_again(self) -> dict[Path, Window]:
        found = {}
        for path, window in self._windows.items():
            try:
                found[path] = self._load(path) or window
            except FileNotFoundError:
                self._over.discard(path)
            except (OSError, ValueError):
                found[path] = window
        return found

    def _scan(self, folder: Path | str) -> list[os.DirEntry]:
        try:
            with os.scandir(folder) as entries:
                return list(entries)
        except FileNotFoundError:
            return []
        except OSError:
            self.unreadable.append(str(folder))
            return []

    def _load(self, path: Path) -> Window | None:
        record = json.loads(path.read_text())
        if not isinstance(record, dict) or not record.get("run_id") or self._run_id not in (None, record["run_id"]):
            return None
        return Window(path, record)
