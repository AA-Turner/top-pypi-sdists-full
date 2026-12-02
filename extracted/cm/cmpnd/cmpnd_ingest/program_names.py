"""The program ids serve gave for the program names this process sent.

A trace can declare the name of its program instead of its id. A trace that declares
neither carries a name the SDK generated for its program instead. Either name never goes
on the wire: the transport asks serve for the name's program id with
``PUT /api/v1/programs/by-name/{name}``, once per name per process, and writes the id
into each trace body before it sends it. A generated name's request says so, with the
body ``{"generated": true}``, and serve then does not count the program toward the
plan's program limit. Otherwise the two kinds of name resolve, settle and fork alike.
This module keeps the answers. The transport makes the requests, because they ride its
client and its retry budget.

An answer is kept for the life of the process. A name that serve later points at
another program reaches a process only when the process starts again. A rename frees
the old name, so a process that resolved it before the rename keeps sending to the
renamed program, and a process started after it gets a new program under that name.

A name settles in one of two ways. Serve gives an id, or serve refuses the name, as a
server without program names does with ``405``. A refused name sends its traces without
an id for the rest of the process. A name that could not be resolved because serve was
unreachable stays unsettled, and the transport tries it again for later traces.

A trace keeps the decision its first body carried. Serve refuses a trace whose started
fact changes between sends, so a trace whose start went without an id during an outage
sends every later body without one too, even after the name resolves.
The producer's shared ``ExportContext`` retains that decision for its trace and spans.
This process cache keeps only answers by name, never unfinished trace identities.
"""

from __future__ import annotations

import threading
from collections.abc import Iterable
from typing import NamedTuple


class ProgramName(NamedTuple):
    """The program name a trace carries, and whether the SDK generated it.

    A name the SDK generated is one its user never gave. Serve learns only that, and
    gives the name no other meaning.
    """

    name: str
    generated: bool = False


class ProgramNames:
    """Resolved and refused names for this process.

    Keyed by the name alone: serve gives a name one program, whichever kind of name
    asked for it.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Settled names: the id serve gave, or None for a name serve refused.
        self._ids: dict[str, str | None] = {}
        self._warned: set[str] = set()

    def copy(self) -> ProgramNames:
        """The same answers in a new store with its own lock, for a forked child.

        The ids are still right in the child, so it does not ask again. The parent's
        lock may have been held by another thread at the fork, and a held lock stays
        held in the child, so the child never takes it. It reads the answers without
        it: no thread of the child writes the parent's store.
        """
        fresh = ProgramNames()
        fresh._ids = dict(self._ids)
        fresh._warned = set(self._warned)
        return fresh

    def unsettled(self, names: Iterable[str]) -> list[str]:
        """The names among ``names`` that have no answer yet, each once, in order."""
        with self._lock:
            return list(dict.fromkeys(name for name in names if name not in self._ids))

    def settle(self, name: str, program_id: str | None) -> None:
        """Record serve's answer for a name: its id, or None when serve refused it."""
        with self._lock:
            self._ids[name] = program_id

    def program_id(self, name: str) -> str | None:
        """The id serve gave for a settled name, or None for a refused or unsettled one."""
        with self._lock:
            return self._ids.get(name)

    def first_warning(self, name: str) -> bool:
        """True the first time this is asked for a name, so each name warns once."""
        with self._lock:
            if name in self._warned:
                return False
            self._warned.add(name)
            return True
