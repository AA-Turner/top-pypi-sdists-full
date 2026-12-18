"""StallWatch: the service's own timer on its drain children (G1b). One that has not taken its lease STALL_S after its
start is STUCK: named, told (service log, the hand-off's answer, `service.status`, one `background` report per
episode) and never killed here. Stdlib only. Why: DESIGN.md beside this file ("Stuck drains")."""

from __future__ import annotations

import contextlib
import os
import threading
import time
from collections.abc import Callable

from probe.foundation.service_api.vocabularies import STUCK_FIELD, BackgroundState, DrainEnded, StallCause

#: How often the timer looks at the live drain children.
STALL_LOOK_S = 5.0
#: A look at a folder (a lease, the home) with no answer in this long: it did not answer (`run_bounded_look`).
LOOK_ANSWER_S = 1.5
#: The `background` report's reasons and its job (`app/ops/diagnostics/notify.py` words them).
STUCK_REASON = "stuck"
RECOVERED_REASON = "recovered"
DRAIN_KIND = "outbox_drain"

#: The mount table's look (`get_fstype`): its import may load from the home, so the timer makes it once at its start.
MOUNTS_LOOK = "mounts"
#: Folders as callers named them -> the drain key they resolved to, kept at most this many (`note_alias`).
MAX_ALIASES = 256
#: Folder -> the look still waiting on it and when it began: one look per folder in flight, never a pile of stuck threads.
_looks_in_flight: dict[str, tuple[threading.Thread, float]] = {}
_looks_lock = threading.Lock()
#: The last look that could not start a thread (RLIMIT_NPROC), not yet told (`take_no_thread_error`).
_no_thread: list[BaseException] = []


def run_bounded_look(
    folder: str, look: Callable[[], object], *, timeout: float | None = None,
) -> tuple[bool | None, object]:
    """``look()`` on a daemon thread of its own, waited for at most ``timeout`` (default LOOK_ANSWER_S): (answered,
    its value). False only when ``folder`` left a look unanswered LOOK_ANSWER_S (this one, or one still waiting from
    before, waited for first: one look per folder in flight; sink.run_on_home's rule: the service imports none of
    it). None when not known: ``timeout`` ran out before that, or no thread would start. A slow folder is never
    called silent."""
    called = time.monotonic()
    deadline = called + (LOOK_ANSWER_S if timeout is None else timeout)
    box: list = []

    def run() -> None:
        try:
            box.append(look())
        except Exception:  # noqa: BLE001 -- an error is an answer
            box.append(None)

    has_waited = False
    while True:
        with _looks_lock:  # started under the lock: a second caller never finds it not yet alive
            waiting = _looks_in_flight.get(folder)
            if waiting is None or not waiting[0].is_alive():
                try:
                    thread = threading.Thread(target=run, name="probe-stall-look", daemon=True)
                    thread.start()
                except RuntimeError as exc:
                    _no_thread[:] = [exc]
                    return None, None
                # Its age counts from this call when nothing was waited for first: a full timeout is a full look.
                mine = _looks_in_flight[folder] = (thread, time.monotonic() if has_waited else called)
                break
        if not _is_look_over(waiting, deadline):
            return _get_silence(waiting, deadline), None
        has_waited = True  # the earlier look answered: the folder does; this one's own look now
    if not _is_look_over(mine, deadline):
        return _get_silence(mine, deadline), None
    with _looks_lock:  # answered: nothing of it is kept (no folder history piles up)
        if _looks_in_flight.get(folder) is mine:
            del _looks_in_flight[folder]
    return True, box[0]


def take_no_thread_error() -> BaseException | None:
    """The last look's no-thread error since the last call, else None: the timer tells it (`StallWatch`)."""
    with _looks_lock:
        return _no_thread.pop() if _no_thread else None


def _is_look_over(look: tuple[threading.Thread, float], deadline: float) -> bool:
    """Waits for ``look`` until it is LOOK_ANSWER_S old or ``deadline``, whichever comes first: has it ended?"""
    thread, began = look
    thread.join(max(0.0, min(began + LOOK_ANSWER_S, deadline) - time.monotonic()))
    return not thread.is_alive()


def _get_silence(look: tuple[threading.Thread, float], deadline: float) -> bool | None:
    """A look not over: False (its folder did not answer) once it was waited for its whole LOOK_ANSWER_S, else None
    (the caller's deadline came first: not known)."""
    return False if look[1] + LOOK_ANSWER_S <= deadline else None


def ask_folder(folder: str) -> bool:
    """One question to the filesystem ``folder`` is on: `statvfs`, never `stat` (an NFS client answers a `stat` from
    its cache while the server is gone; sink.is_answering's rule). Any answer counts. A test seam."""
    with contextlib.suppress(OSError):
        getattr(os, "statvfs", os.stat)(folder)
    return True


def get_fstype(folder: str) -> str | None:
    """The type of the filesystem holding ``folder``, from the mount table alone (nothing under it is touched): the
    one thing a report says of where it is, never a path."""
    from probe.foundation.os_backend.filesystems import get_mount_without_touching, refresh

    refresh()  # read now: a mount that came after this service started is named, not its parent's
    found = get_mount_without_touching(folder)
    return found[1] if found is not None else None


class _Watched:
    __slots__ = ("child", "seen_free_at", "has_held", "stuck_at", "stuck_wall")

    def __init__(self, child) -> None:
        self.child = child
        #: When its key's lease was first seen free since STALL_S (else None; held resets it): the timer's own, never
        #: the hand-off's.
        self.seen_free_at: float | None = None
        #: Seen holding its lease (held while it was its folder's only live drain): it sends, and one that lets it go
        #: again (before it exits, or to wait for a login) is never stuck. Two drains of a folder: neither is marked,
        #: so one hung beside the holder is still found once the holder ends.
        self.has_held = False
        self.stuck_at: float | None = None
        #: Its start, wall clock: the home went quiet then at the latest.
        self.stuck_wall: float | None = None


def _get_pid_words(pid: int, *, is_over: bool = False) -> str:
    """A drain in a log line: its pid, or a start waiting on its interpreter (`background._Starting`), still or (once
    ``is_over``) no more."""
    if pid > 0:
        return f"pid {pid}"
    return "its start waited on its interpreter" if is_over else "its start still waits on its interpreter"


class StallWatch:
    """The timer's thread and the stuck drains' books. ``list_children()``: the live drain children (`_Child`);
    ``is_lease_held(key)``: its lease looked at; ``home_folder``: the folder the drains load their code from."""

    def __init__(self, *, log: Callable[[str], None], incident: Callable[..., None],
                 list_children: Callable[[], list], is_lease_held: Callable[[str], bool], home_folder: str | None,
                 stall_s: Callable[[], float], confirm_s: Callable[[], float]) -> None:
        self.log = log
        self.incident = incident
        self._list_children = list_children
        self._is_lease_held = is_lease_held
        self.home_folder = home_folder
        self._stall_s, self._confirm_s = stall_s, confirm_s
        self._lock = threading.Lock()
        self._watched: dict[int, _Watched] = {}
        #: The open episode (one report for it, one recovery), else None.
        self._episode: dict | None = None
        #: The home answered its last look (None: not looked at since nothing was stuck).
        self._is_home_answering: bool | None = None
        #: Drain folders (keys) whose last look did not answer: an outbox on a frozen home whose code is elsewhere.
        self._frozen_keys: set[str] = set()
        #: A look's no-thread error was logged in this episode (`_log_no_thread`).
        self._has_told_no_thread = False
        #: A folder as a caller named it -> its key (resolved while it answered): a symlinked home is found frozen
        #: without resolving it again.
        self._aliases: dict[str, str] = {}
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

    # -- the thread ----------------------------------------------------------------------------

    def start(self) -> None:
        """Run the timer (a drain child just started). Idempotent; a thread that will not start leaves the hand-off's
        own rule (`BackgroundHost._stop_stalled`), as before."""
        with self._lock:  # started under the lock: two drains starting at once make one thread
            if self._stop.is_set() or (self._thread is not None and self._thread.is_alive()):
                return
            thread = threading.Thread(target=self._run, name="probe-stall-watch", daemon=True)
            try:
                thread.start()
            except RuntimeError as exc:
                error = exc
            else:
                self._thread, error = thread, None
        if error is not None:
            self.log(f"background: could not start the stall watch: {error!r}")

    def close(self) -> None:
        self._stop.set()

    def _run(self) -> None:
        # Imported now, while the home (likely) answers, never first during a freeze: bounded either way.
        run_bounded_look(MOUNTS_LOOK, lambda: __import__("probe.foundation.os_backend.filesystems"))
        while not self._stop.wait(STALL_LOOK_S):
            try:
                self.check_children()
            except Exception as exc:  # noqa: BLE001 -- one bad look never stops the next
                self.log(f"background: stall watch failed: {exc!r}")
            with self._lock:  # under the lock: a drain started meanwhile finds no thread and starts one
                if not self._watched and self._episode is None and not self._list_children():
                    self._thread = None
                    return

    # -- one look ------------------------------------------------------------------------------

    def check_children(self) -> None:
        """One pass: books the children, finds the newly stuck (two free-lease looks `confirm_s` apart, `stall_s`
        after the start) and the recovered, names the cause, and opens or closes the episode."""
        now = time.monotonic()
        children = [c for c in self._list_children() if c.popen.poll() is None]
        live = {c.pid for c in children}
        ended = []
        with self._lock:
            for pid in [pid for pid in self._watched if pid not in live]:
                gone = self._watched.pop(pid)
                if gone.stuck_at is not None:  # a waiting start that ends has forked its drain (or failed to)
                    how = DrainEnded.STARTED if getattr(gone.child, "has_started", False) else DrainEnded.EXITED
                    ended.append((gone, how))
            watched = [self._watched.setdefault(c.pid, _Watched(c)) for c in children]
        newly = []
        held_by_key: dict[str, bool | None] = {}
        for item in watched:
            child = item.child
            if item.has_held or (item.stuck_at is None and now - child.started < self._stall_s()):
                continue
            if child.key not in held_by_key:
                answered, held = run_bounded_look(child.key, lambda key=child.key: self._is_lease_held(key))
                # Not known (a slow folder, no thread): neither held nor free; the next pass looks again.
                held_by_key[child.key] = None if answered is None else answered and held is True
                if answered is not None:
                    with self._lock:
                        (self._frozen_keys.discard if answered else self._frozen_keys.add)(child.key)
            if held_by_key[child.key] is None:
                continue
            if held_by_key[child.key]:
                item.seen_free_at = None
                item.has_held = sum(1 for other in watched if other.child.key == child.key) == 1
                if item.stuck_at is not None:
                    ended.append((item, DrainEnded.TOOK_LEASE))
            elif item.stuck_at is None:
                if item.seen_free_at is None:
                    item.seen_free_at = now
                elif now - item.seen_free_at >= self._confirm_s():
                    newly.append(item)
        with self._lock:
            is_stuck = any(w.stuck_at is not None for w in self._watched.values())
        # Not known (a slow home, no thread): no decision; none is newly stuck and no cause is chosen this pass.
        if (newly or is_stuck) and self.look_at_home() is None:
            newly = []
        for item in newly:
            self._mark_stuck(item, now, self._get_frozen_fstype(item.child.key))
        for item, how in ended:
            self._mark_unstuck(item, now, how)
        self._close_episode_if_over()
        self._log_no_thread()

    def _log_no_thread(self) -> None:
        """A look that could not start a thread: said once per episode (a look not known is otherwise silent)."""
        error = take_no_thread_error()
        if error is None or self._has_told_no_thread:
            return
        self._has_told_no_thread = True
        self.log(f"background: a folder look could not start a thread ({error!r}): not known, looked at again later")

    def _get_frozen_fstype(self, key: str) -> str | None:
        """The filesystem type of the folder that did not answer (the drain's own, else the code's)."""
        with self._lock:
            folder = key if key in self._frozen_keys else self.home_folder
        if not folder:
            return None
        return run_bounded_look(MOUNTS_LOOK, lambda: get_fstype(folder))[1]

    def _get_cause(self, key: str) -> str:
        """Under the lock: home_frozen when the code's folder or ``key``'s did not answer their last look."""
        frozen = self._is_home_answering is False or key in self._frozen_keys
        return StallCause.HOME_FROZEN if frozen else StallCause.START_HUNG

    def _mark_stuck(self, item: _Watched, now: float, fs: str | None) -> None:
        child = item.child
        waited = now - child.started
        with self._lock:
            cause = self._get_cause(child.key)
            item.stuck_at, item.stuck_wall = now, time.time() - waited
            is_first = self._episode is None
            if is_first:
                self._episode = {
                    "cause": cause, "since": item.stuck_wall, "fs": fs, "consent": child.consent, "late_s": 0.0,
                }
        if is_first:  # one report per episode, however many drains it holds; noted first: it reads no file
            self.incident(STUCK_REASON, None, {
                "kind": DRAIN_KIND, "cause": cause, "waited_s": round(waited), "fs": fs,
            }, env=child.consent)
        words = "the folder its code loads from does not answer" if cause == StallCause.HOME_FROZEN else \
            "its start hangs"
        # No folder named: the service log's tail goes with automatic reports. Last: the log may sit on that home.
        self.log(f"background: a drain ({_get_pid_words(child.pid)}) has not begun sending in {waited:.0f} s: {words}; left to go "
                 "on by itself")

    def _mark_unstuck(self, item: _Watched, now: float, how: DrainEnded) -> None:
        late = now - item.child.started
        with self._lock:
            item.stuck_at = None
            if self._episode is not None:
                self._episode["late_s"] = max(self._episode["late_s"], late)
                self._episode["ended"] = how
        said = {DrainEnded.TOOK_LEASE: "began sending", DrainEnded.STARTED: "started"}.get(
            how, "exited" if item.child.pid > 0 else "did not start")
        self.log(f"background: the stuck drain ({_get_pid_words(item.child.pid, is_over=True)}) {said}, {late:.0f} s late")

    def _close_episode_if_over(self) -> None:
        with self._lock:
            episode = self._episode
            if episode is None or any(w.stuck_at is not None for w in self._watched.values()):
                return
            self._episode = None
            self._is_home_answering = None
            self._frozen_keys.clear()
            self._has_told_no_thread = False
        late = round(episode["late_s"])
        self.incident(RECOVERED_REASON, None, {
            "kind": DRAIN_KIND, "cause": episode["cause"], "late_s": late, "fs": episode["fs"],
            "ended": episode.get("ended", DrainEnded.EXITED),
        }, env=episode["consent"])
        self.log(f"background: no drain is stuck any more ({late} s late)")

    # -- what others ask -----------------------------------------------------------------------

    def look_at_home(self, key: str | None = None) -> bool | None:
        """One bounded look at the folder the drains load their code from (and ``key``'s, when given): do they answer?
        (No folder known: yes.) False when either was left unanswered LOOK_ANSWER_S; None when neither was but one is
        not known (a slow folder, no thread): no decision yet, the caller asks again later. What is known is kept for
        `is_home_frozen`, `get_stuck` and `get_public` until the episode ends."""
        folder = self.home_folder
        answered = True if not folder else run_bounded_look(folder, lambda: ask_folder(folder))[0]
        is_key_answering = True if key is None else run_bounded_look(key, lambda: ask_folder(key))[0]
        with self._lock:
            if answered is not None:
                self._is_home_answering = answered
            if key is not None and is_key_answering is not None:
                (self._frozen_keys.discard if is_key_answering else self._frozen_keys.add)(key)
        if answered is False or is_key_answering is False:
            return False
        return None if answered is None or is_key_answering is None else True

    def note_alias(self, directory: str, key: str) -> None:
        """``directory`` as a caller named it resolved to ``key`` (while it answered)."""
        with self._lock:
            self._aliases.pop(os.path.abspath(directory), None)
            self._aliases[os.path.abspath(directory)] = key
            while len(self._aliases) > MAX_ALIASES:
                del self._aliases[next(iter(self._aliases))]

    def _is_code_frozen(self) -> bool:
        """Under the lock: a drain is stuck and the folder the drains load their code from did not answer."""
        return self._episode is not None and self._is_home_answering is False

    def is_home_frozen(self, key: str) -> bool:
        """A drain of ``key`` is stuck and its folder or the code's did not answer, or any drain is stuck and the
        code's did not (every new drain loads from it): a new drain would hang the same way, and a stopped one would
        lose nothing it could not resume. Neither is started nor stopped."""
        with self._lock:
            if self._is_code_frozen():
                return True
            return self._get_cause(key) == StallCause.HOME_FROZEN and any(
                w.stuck_at is not None and w.child.key == key for w in self._watched.values())

    def get_frozen_answer(self, directory: str) -> dict | None:
        """`outbox.drain`'s answer for ``directory`` (as the caller named it, never resolved: that is a read of it)
        while its drain is stuck on a home that does not answer, else None: answered before any read of the folder,
        the interpreter or the package, each of which would hang the hand-off on the frozen home."""
        with self._lock:
            key = self._aliases.get(os.path.abspath(directory), os.path.abspath(directory))
        if not self.is_home_frozen(key):
            return None
        return {"accepted": True, "state": BackgroundState.RUNNING, STUCK_FIELD: self.get_stuck(key)}

    def get_stuck(self, key: str) -> dict | None:
        """`outbox.drain`'s `stuck` for ``key``: the cause and since when (epoch s), or None."""
        with self._lock:
            starts = [w.stuck_wall for w in self._watched.values() if w.stuck_at is not None and w.child.key == key]
            if self._episode is None:
                return None
            if not starts:  # no drain of its own: one waits for the code's folder all the same
                return {"cause": StallCause.HOME_FROZEN, "since": round(self._episode["since"], 1)} \
                    if self._is_code_frozen() else None
            return {"cause": self._get_cause(key), "since": round(min(starts), 1)}

    def get_public(self) -> dict | None:
        """`service.status`'s `background.stuck`: the open episode, or None."""
        with self._lock:
            episode = self._episode
            if episode is None:
                return None
            stuck = [w for w in self._watched.values() if w.stuck_at is not None]
            count = len(stuck)
            frozen = any(self._get_cause(w.child.key) == StallCause.HOME_FROZEN for w in stuck)
            cause = StallCause.HOME_FROZEN if frozen or self._is_home_answering is False else StallCause.START_HUNG
            return {"cause": cause, "since": round(episode["since"], 1), "fs": episode["fs"], "drains": count}

