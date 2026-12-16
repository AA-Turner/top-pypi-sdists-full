"""HomeCopyKeeper: a drain worker's copy of its queue in the home, kept on a thread of its own, and the proof that a
service took it, which makes the copy the one sender of what it holds. Details: DESIGN.md."""

from __future__ import annotations

import contextlib
import sys
import threading
import time
from pathlib import Path

from .home_copy import (
    COPIES_DIRNAME, RECORD_DIRNAME, SAVE_EVERY_SECONDS, CopyFate, HomeCopy, hand_off_queue, read_taken_names,
)

#: How long a worker waits before its first pass for the first look at a copy a worker before it left: a slower home
#: is looked at again each save, and until then this machine keeps sending (it cannot know the copy was taken).
FIRST_LOOK_SECONDS = 20.0
#: How long a worker's exit waits for its copy's removal (the home may not answer: then the copy stays).
_REMOVE_WAIT_SECONDS = 2.0
#: A keeper says why a save failed, or why its copy waits, at most this often (the worker's log, `drainer.log`).
_SAY_EVERY_SECONDS = 3600.0


class HomeCopyKeeper:
    """Saves the queue's copy once a pass finds Probe unreachable, every `SAVE_EVERY_SECONDS` after while the queue
    holds writes, and removes it once the queue is empty. Each save first reads where the copy is (`read_fate`): only
    proof that a service took it (its taken name, which the taker's rename writes once the scheduler said its jobs
    ended) hands the copy's writes to it (`hand_off_if_due`, on the worker's thread); never this machine's own word
    on its job, never a copy merely missing. A worker on a queue that can have no copy (`HomeCopy.find`) keeps no
    thread."""

    def __init__(self, queue: str | Path) -> None:
        self.queue = Path(queue)
        self._is_wanted = False
        self._is_removal_due = False
        self._is_hand_off_due = False
        #: The base names the copy held when it was taken (`read_taken_names`): only those leave here.
        self._taken_names: set[str] = set()
        #: The copy was handed off: the next save finds a new one (a new name), never the handed one again.
        self._is_found_again_due = False
        self._wake = threading.Event()
        #: How many steps the thread finished: a waiter waits for one begun after its ask.
        self._steps = 0
        self._is_in_step = False
        self._stepped = threading.Condition()
        self._looked = threading.Event()
        self._thread: threading.Thread | None = None
        #: Why this machine still sends what the copy holds, as the last look found (`probe outbox status` looks too).
        self.why = ""
        self._said: dict[str, float] = {}

    def hand_off_first(self) -> None:
        """Before the worker's first pass: when a worker before this one left a copy, look whether a service took it,
        waiting at most `FIRST_LOOK_SECONDS` (the look runs on the keeper's thread: a frozen home costs that wait), and
        hand off if one did."""
        if not (self.queue / RECORD_DIRNAME / "owners.json").exists():
            return
        self._start()
        self._wake.set()
        self._looked.wait(FIRST_LOOK_SECONDS)
        self.hand_off_if_due()

    def hand_off_if_due(self) -> bool:
        """On the worker's thread, between passes: a service took the copy, so its writes leave this queue
        (`hand_off_queue`). Whether this machine may send now: False while a hand-off is due but could not run (a
        drain held the queue past 30 s); the worker then sends nothing and leaves it to the next worker."""
        if not self._is_hand_off_due:
            return True
        try:
            removed = hand_off_queue(self.queue, self._taken_names)
        except Exception as error:  # noqa: BLE001 -- the next worker tries again
            self._say("hand-off", f"probe: could not hand this queue's copied writes to the copy in the home: "
                                  f"{type(error).__name__}")
            return False
        self._is_found_again_due = True
        self._is_hand_off_due = False
        self._say("handed", f"probe: a Probe service sharing the home took this queue's copy (its job ended): the "
                            f"copy sends the {removed} queued file(s) it holds; this machine sends only what it was "
                            "never given")
        return True

    def note_pass(self, *, is_outage: bool, remaining: int) -> None:
        """After each pass: an outage starts the copy; an empty queue removes it. Never blocks."""
        if is_outage and remaining and not self._is_wanted:
            self._is_wanted, self._is_removal_due = True, False
            self._start()
            self._wake.set()
        elif remaining == 0 and self._is_wanted:
            self._is_wanted, self._is_removal_due = False, True
            self._wake.set()

    def close(self, *, remaining: int) -> None:
        """At the worker's exit: an empty queue's copy is removed, waiting at most `_REMOVE_WAIT_SECONDS`."""
        if self._thread is None or not self._thread.is_alive():
            return
        self.note_pass(is_outage=False, remaining=remaining)
        if not self._is_removal_due:
            return
        with self._stepped:
            target = self._steps + (2 if self._is_in_step else 1)
            self._wake.set()
            self._stepped.wait_for(lambda: self._steps >= target, timeout=_REMOVE_WAIT_SECONDS)

    def _start(self) -> None:
        if self._thread is None:
            self._thread = threading.Thread(target=self._run, name="probe-home-copy", daemon=True)
            self._thread.start()

    def _run(self) -> None:
        copy: HomeCopy | None = None
        is_found = False
        while True:
            self._wake.wait(SAVE_EVERY_SECONDS)
            with self._stepped:
                self._wake.clear()
                self._is_in_step = True
            try:
                if (self._is_found_again_due and not self._is_hand_off_due) or (copy is not None and copy.is_spent):
                    # Handed off or removed: the queue's next copy has a new name, never the old one's.
                    self._is_found_again_due, is_found = False, False
                if not is_found:
                    copy, is_found = HomeCopy.find(self.queue), True
                    if copy is not None and not self._is_wanted and copy.read_owners():
                        # An earlier worker's (restarted, or a later job's on a shared /tmp): kept, and removed once
                        # the queue is empty (review on #7300), unless its jobs ended.
                        self._is_wanted, self._is_removal_due = True, False
                if copy is not None:
                    self._step(copy)
            except Exception as error:  # noqa: BLE001 -- a copy is a second chance, never a failed pass
                self._say("failed", f"probe: could not save the outbox's copy in the home: {type(error).__name__}: "
                                    f"{str(error)[:200]}")
            self._looked.set()
            with self._stepped:
                self._steps += 1
                self._is_in_step = False
                self._stepped.notify_all()
            if copy is None and is_found:
                return

    def _step(self, copy: HomeCopy) -> None:
        if self._is_hand_off_due:
            return
        if self._is_removal_due and not copy.has_work():
            # Empty: whatever became of the copy, nothing here is left to hand off or keep.
            self._is_removal_due = not copy.remove()  # the home did not answer: the next wake tries again
            return
        fate = copy.read_fate()
        if fate is CopyFate.TAKEN:
            assert copy.taken_folder is not None
            try:
                self._taken_names = read_taken_names(copy.taken_folder)  # here, not on the worker's thread (S6)
            except (OSError, ValueError) as error:
                # Never "took nothing", never a guess: this machine keeps sending every write (at worst twice, which
                # the keys absorb) and reads the list again next look.
                self.why = (f"a Probe service sharing the home took its copy, but its list of what it took cannot be "
                            f"read ({type(error).__name__})")
                self._say("unlisted", f"probe: {self.why}; this machine keeps and sends every queued write")
                return
            self.why = "a Probe service sharing the home took its copy"
            self._is_hand_off_due, self._is_wanted, self._is_removal_due = True, False, False
            return
        if fate is CopyFate.TAKING:
            self.why = "a Probe service sharing the home is taking its copy, or holds it after a take it undid"
            return  # saves nothing into it, hands nothing off: the service's next look settles it
        if fate is CopyFate.GONE:
            self.why = _describe_gone(copy)
            self._say("gone", f"probe: {self.why}; this machine keeps and sends every queued write, and makes no new "
                              "copy until its queue is empty")
            return
        self.why = ""
        if self._is_removal_due:
            self._is_removal_due, self._is_wanted = False, True  # held back or dead-lettered, not sent: still kept
        if self._is_wanted:
            copy.save()
        if copy.notice:
            self._say("notice", f"probe: the outbox's copy in the home: {copy.notice}")

    def _say(self, kind: str, line: str) -> None:
        """One line to the worker's log (its stderr, `drainer.log`), each kind at most every `_SAY_EVERY_SECONDS`."""
        moment = time.monotonic()
        if moment - self._said.get(kind, float("-inf")) < _SAY_EVERY_SECONDS:
            return
        self._said[kind] = moment
        with contextlib.suppress(Exception):
            print(line, file=sys.stderr, flush=True)


def _describe_gone(copy: HomeCopy) -> str:
    """Why a copy this machine made is nowhere in the home, as far as it can tell."""
    if not (copy.folder.parent.parent / COPIES_DIRNAME).is_dir():
        return "the copies' folder in the home was removed (an uninstall?), with this queue's copy"
    return ("this queue's copy in the home was removed (by hand, or taken and sent so long ago its queue was pruned), "
            "and no Probe service holds it")
