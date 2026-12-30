"""SeatMemory: a login's read-only mark as this process last read it, for what must never wait: a job's `log()` and the
service's look at an open chat. A thread of its own reads the mark again, and asks the server once its answer is old
(team-seats D23). Why and when: `foundation/read_only_seat/DESIGN.md`."""

from __future__ import annotations

import _thread
import os
import threading
import time
from collections.abc import Callable
from pathlib import Path

from ....foundation.read_only_seat import SeatMark, claim_seat_question, get_seat_path, load_seat_mark

#: How often a process that goes on writing reads the mark again: another one (the outbox's sender) may have set it.
LOOK_AGAIN_S = 30.0
#: How long one process trusts its own last question (`SeatMemory.fetch`): one `probe.init()` asks once.
ASK_AGAIN_S = 10.0
ASK_TIMEOUT_S = 3.0


class SeatMemory:
    """One login's seat in this process. `get_seat` answers from memory; `load` reads the file; `fetch` asks first."""

    def __init__(self, config: Path, find_token: Callable[[], str | None]) -> None:
        self.config = config
        self._find_token = find_token
        self.was_fetched = False
        self._seat: SeatMark | None = None
        self._next_look_at = float("-inf")
        self._asked_at = float("-inf")
        #: The process and end of the thread now looking or asking: one at a time (a forked child has none).
        self._work: tuple[int, threading.Event] | None = None

    def get_seat(self) -> SeatMark | None:
        """The mark as last read. Touches no disk, lock or server here: a due look runs on its own thread."""
        if time.monotonic() >= self._next_look_at:
            self._next_look_at = time.monotonic() + LOOK_AGAIN_S
            self._start(self._look)
        return self._seat

    def load(self) -> SeatMark | None:
        """The mark as the file says now: one failed `stat` where no login is marked."""
        self._next_look_at = time.monotonic() + LOOK_AGAIN_S
        self._read()
        return self._seat

    def _read(self) -> tuple[SeatMark | None, str | None]:
        """The file's own mark and its key. `_seat` is that mark, unless the server has said since that the key may
        write: the file's readers (`capture_gate`) still go by it, so it is asked about until it is gone."""
        if not get_seat_path(self.config).exists():
            self._seat = None
            return None, None
        token = self._find_token()
        mark = load_seat_mark(self.config, token)
        is_over = mark is not None and mark.at <= _writers.get((str(self.config), token), float("-inf"))
        self._seat = None if is_over else mark
        return mark, token

    def fetch(self) -> SeatMark | None:
        """`load`, and where it says read-only the server's word on it, waited for ASK_TIMEOUT_S. No answer: the mark
        stands."""
        until, self.was_fetched = time.monotonic() + ASK_TIMEOUT_S, True
        if self.load() is not None:
            while time.monotonic() - self._asked_at >= ASK_AGAIN_S:  # after a look already under way, which asks nothing
                work = self._start(self._ask)
                if work is None or not work.wait(max(0.0, until - time.monotonic())):
                    break
        return self._seat

    def _look(self) -> None:
        self._next_look_at = time.monotonic() + LOOK_AGAIN_S
        mark, token = self._read()
        if mark is not None and token and mark.is_answer_old() and claim_seat_question(self.config, token):
            self._ask()

    def _ask(self) -> None:
        self._asked_at = time.monotonic()
        mark, token = self._read()
        if mark is not None and token:
            from .read_only_seat import ask_role

            if ask_role(self.config, token, mark.base_url):
                _writers[str(self.config), token] = max(time.time(), mark.at)  # another machine's clock may be ahead
                _forget_oldest(_writers)
            reload_memories(self.config)

    def _start(self, work: Callable[[], None]) -> threading.Event | None:
        """`work` on a thread of its own, or the end of the one under way; None when no thread can start (the
        interpreter is exiting). A bare thread: `threading.Thread` takes a lock a signal handler may have interrupted."""
        running = self._work
        if running is not None and running[0] == os.getpid():
            return running[1]
        mine = self._work = (os.getpid(), threading.Event())

        def run() -> None:
            try:
                work()
            except Exception:  # noqa: BLE001 -- a home or a server that does not answer: the mark stands
                pass
            finally:
                self._work = None
                mine[1].set()

        try:
            _thread.start_new_thread(run, ())
        except RuntimeError:
            self._work = None
            return None
        return mine[1]


#: Keys remembered: the hosted MCP makes a client for every caller, each with a key of its own.
MAX_KEYS = 64
#: This process's memories, by config file and the key asked about (None: whichever login the file holds).
_memories: dict[tuple[str, str | None], SeatMemory] = {}
#: When the server last said a marked key may write. A mark no newer than that is over, even in a config folder this
#: process cannot write (a container's `:ro` mount), where the file keeps saying read-only.
_writers: dict[tuple[str, str | None], float] = {}


def get_seat_memory(config: Path, token: str | None, find_token: Callable[[], str | None]) -> SeatMemory:
    key = (str(config), token)
    memory = _memories.get(key)
    if memory is None:
        memory = _memories.setdefault(key, SeatMemory(config, find_token))
        _forget_oldest(_memories)
    return memory


def forget_writer(config: Path, token: str) -> None:
    """The server says `token`'s person may not write (again): the mark counts, however old the file's is."""
    _writers.pop((str(config), token), None)


def _forget_oldest(kept: dict) -> None:
    """Drop the oldest keys over MAX_KEYS. No lock: each step is one dict operation."""
    for key in list(kept)[:-MAX_KEYS]:
        kept.pop(key, None)


def reload_memories(config: Path) -> None:
    """The mark was just written here: what this process remembers of it is read again."""
    for (name, _token), memory in list(_memories.items()):
        if name == str(config):
            memory.load()
