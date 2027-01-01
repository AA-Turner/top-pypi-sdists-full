"""The SDK's one non-raising warning channel: ``warnings.warn`` that cannot kill or hang a caller.

Stdlib-only, importing only `signal_safe` (stdlib-only too) from the package at load (the enqueue path). DESIGN.md.
"""

from __future__ import annotations

import collections
import contextlib
import linecache
import os
import sys
import threading
import warnings
from probe.foundation.agent_command import SIGN_IN_HINT, to_person_commands
from probe.foundation.signal_safe import post_to_caller

#: Never swallowed: Ctrl-C and a deliberate exit. Anything else (a warnings-as-errors filter, a
#: broken hook, a torn-down interpreter) is ours to absorb.
_STOPS = (KeyboardInterrupt, SystemExit)

#: How long a warning waits for the source of the line it names (`_hold_source_line`), then prints without it.
SOURCE_WAIT_S = 0.2

_thread = threading.local()
#: Code of wrappers a warning's ``stacklevel`` reaches past, as if absent: the SDK guard's (`skip_frames_of`).
_WRAPPER_CODE: set = set()
#: Files whose source a reader still waits on -> the stand-ins listed for them meanwhile. No lock: a signal handler
#: that logs may warn in the middle of a warning.
_reading: dict[str, list[tuple | None]] = {}


@contextlib.contextmanager
def streams_off_limits():
    """While inside, this thread's warnings (and :func:`streams_allowed`'s callers) never touch
    ``sys.stdout``/``sys.stderr``: another thread may hold their locks for good (SIGTERM close)."""
    before = getattr(_thread, "off_limits", False)
    _thread.off_limits = True
    try:
        yield
    finally:
        _thread.off_limits = before


def streams_allowed() -> bool:
    """False on a thread inside :func:`streams_off_limits`."""
    return not getattr(_thread, "off_limits", False)


@contextlib.contextmanager
def print_messages_only():
    """While inside, a warning of ours (`probe: ...`) prints as its sentence alone: in the CLI the file and line it
    would name are the CLI's own, and mean nothing to the person who typed the command. Any other's is unchanged."""
    before = warnings.formatwarning

    def format_warning(message, category, filename, lineno, line=None) -> str:
        text = str(message)
        return f"{text}\n" if text.startswith("probe: ") else before(message, category, filename, lineno, line)

    warnings.formatwarning = format_warning
    try:
        yield
    finally:
        warnings.formatwarning = before


def to_reader_words(text: str) -> str:
    """A line written for an agent, as whoever reads this process's stderr needs it: a person at their own terminal gets
    the command they type (`to_person_commands`). The rule is the SDK's, never imported from here: a signal may warn."""
    said = to_person_commands(text)
    if said == text:
        return text
    rule = sys.modules.get("probe.sdk.agent_session")
    return said if rule is not None and rule.is_person(sys.stderr) else text


def warn(message: str, *, stacklevel: int = 2) -> None:
    """Emit a warning that cannot raise, whatever the warning filters say.

    ``stacklevel`` counts from this function's CALLER, as ``warnings.warn`` did. The broad
    ``except BaseException`` is the point (warnings-as-errors, a broken ``showwarning``, a
    ``__del__``-time call after teardown). Ctrl-C and ``sys.exit`` (`_STOPS`) still
    propagate: swallowing one mid-warning (a DDP worker's death signal) let training carry on.
    From work kept out of a signal handler's way, the thread that waits for it warns, naming the user's line.
    """
    if post_to_caller(lambda: warn(message, stacklevel=get_user_stacklevel())):
        return
    try:
        message = to_reader_words(message)
        stacklevel = _skip_wrapper_frames(stacklevel)
        if not streams_allowed():
            _write_fd2(message, stacklevel + 1)
            return
        temporary = _hold_source_line(stacklevel + 1)
        try:
            warnings.warn(message, stacklevel=stacklevel + 1)
        finally:
            if temporary is not None:
                _drop_stand_in(*temporary)
    except _STOPS:
        raise
    except BaseException:  # noqa: BLE001 -- a diagnostic may never be fatal
        pass


def _hold_source_line(stacklevel: int) -> tuple[str, tuple] | None:
    """The warning prints its line's source, read from its file (`linecache`): read here on a thread of its own, one
    a file, waited for SOURCE_WAIT_S at most. A file not read in time (a venv on a home that stopped answering,
    cluster smoke S6) is listed empty until its reader ends, so warnings print without the line and never hold the
    caller (a job's `finish()`). With no thread to read with (the interpreter exiting), listed empty for this one
    warning: that stand-in, for the caller to drop; else None."""
    try:
        filename = sys._getframe(stacklevel).f_code.co_filename  # warnings.warn's level, counted from `warn`
    except ValueError:
        return None
    entry = linecache.cache.get(filename)
    if (entry is not None and len(entry) != 1) or (filename.startswith("<") and filename.endswith(">")):
        return None  # read (a 1-item entry is lazy: it reads the file on use), or never a file
    mine: list[tuple | None] = []
    stand_ins = _reading.setdefault(filename, mine)
    if stand_ins is not mine:  # its reader still waits: listed empty again (a `clearcache` dropped it)
        _list_until_read(filename, stand_ins)
        return None
    reader = threading.Thread(target=_read_lines, args=(filename,), name="probe-warning-source", daemon=True)
    try:
        reader.start()
    except RuntimeError:
        _reading.pop(filename, None)
        stand_in = _list_stand_in(filename)
        return None if stand_in is None else (filename, stand_in)
    reader.join(SOURCE_WAIT_S)
    _list_until_read(filename, mine)
    return None


def _list_until_read(filename: str, stand_ins: list[tuple | None]) -> None:
    """``filename`` listed empty while its reader, which drops ``stand_ins`` once it ends, still waits."""
    if _reading.get(filename) is not stand_ins:
        return
    stand_in = _list_stand_in(filename)
    stand_ins.append(stand_in)
    if stand_in is not None and _reading.get(filename) is not stand_ins:  # it ended meanwhile
        _drop_stand_in(filename, stand_in)


def _read_lines(filename: str) -> None:
    """`_hold_source_line`'s reader: the file into `linecache`, then its stand-in dropped (read, or still unread)."""
    try:
        linecache.getlines(filename)
    except Exception:  # noqa: BLE001 -- unread: the next warning tries again
        pass
    finally:
        for stand_in in _reading.pop(filename, ()):
            if stand_in is not None:
                _drop_stand_in(filename, stand_in)


def _list_stand_in(filename: str) -> tuple | None:
    """`filename` listed empty in `linecache` unless read meanwhile: the stand-in, or None. No modification time:
    `checkcache` never looks at the file for it."""
    stand_in = (0, None, [], filename)
    entry = linecache.cache.get(filename)
    if entry is not None and len(entry) != 1:
        return None
    linecache.cache[filename] = stand_in
    return stand_in


def _drop_stand_in(filename: str, stand_in: tuple) -> None:
    if linecache.cache.get(filename) is stand_in:
        with contextlib.suppress(KeyError):
            del linecache.cache[filename]


def skip_frames_of(code: object) -> None:
    """Count frames running ``code`` (a wrapper such as the SDK guard's) as absent from every ``stacklevel``, so a
    warning still names the line that called the wrapped function."""
    _WRAPPER_CODE.add(code)


def find_level_outside(packages: tuple[str, ...]) -> int:
    """The ``stacklevel`` for `warn` (1 = the caller of the function calling this) of the first frame outside
    ``packages`` (import names: "probe", "torch"), or the outermost when every one is inside. A wrapper frame
    (`skip_frames_of`) counts as absent, as `warn` reaches past it: counting it here too would land a frame too far."""
    roots = tuple(
        os.path.dirname(os.path.abspath(module.__file__)) + os.sep
        for module in (sys.modules.get(name) for name in packages)
        if getattr(module, "__file__", None)
    )
    frame = sys._getframe(2)
    level = 1
    while frame.f_back is not None and os.path.abspath(frame.f_code.co_filename).startswith(roots):
        frame = frame.f_back
        if frame.f_code not in _WRAPPER_CODE:
            level += 1
    return level


def get_user_stacklevel(*packages: str) -> int:
    """The ``stacklevel`` for `warn` (counted from this function's caller, as ``warn``'s is) of the user's own line:
    the first frame outside probe and each of ``packages`` (a trainer integration names its framework, so the line is
    the user's ``trainer.train()``), however deep the SDK's path to the warning. Never raises (2 when frames are
    unread)."""
    try:
        return find_level_outside(("probe", *packages))  # its caller's caller is this function's caller
    except Exception:  # noqa: BLE001 -- a warning's location, never a failure
        return 2


def is_wrapper_code(code: object) -> bool:
    """Whether ``code`` is a wrapper's (`skip_frames_of`), which every ``stacklevel`` reaches past."""
    return code in _WRAPPER_CODE


def _skip_wrapper_frames(stacklevel: int) -> int:
    """``stacklevel`` (counted from `warn`'s caller) plus one for each wrapper frame on the way to its frame."""
    if not _WRAPPER_CODE:
        return stacklevel
    frame = sys._getframe(2)
    extra = counted = 0
    while frame is not None:
        if frame.f_code in _WRAPPER_CODE:
            extra += 1
        else:
            counted += 1
            if counted >= stacklevel:
                break
        frame = frame.f_back
    return stacklevel + extra


def _write_fd2(message: str, stacklevel: int) -> None:
    """The warning as ``warnings`` would print it, straight to fd 2: no stream object, so no
    lock another thread can hold. Filters are not consulted (that path takes the same stream)."""
    try:
        frame = sys._getframe(stacklevel)
        where = (frame.f_code.co_filename, frame.f_lineno)
    except (AttributeError, ValueError):
        where = ("sys", 1)
    text = f"{where[0]}:{where[1]}: UserWarning: {message}\n"
    os.write(2, text.encode("utf-8", "replace"))


def describe(value: object, *, limit: int = 200) -> str:
    """``repr(value)``, truncated to ``limit`` chars, safe against a raising ``__repr__`` (a
    tensor's can touch a released CUDA context or a closed file)."""
    try:
        text = repr(value)
    except _STOPS:
        raise
    except BaseException:  # noqa: BLE001
        try:
            text = f"<unrepresentable {type(value).__name__}>"
        except _STOPS:
            raise
        except BaseException:  # noqa: BLE001
            return "<unrepresentable>"
    if len(text) > limit:
        return text[: limit - 1] + "…"
    return text


def join(values: object, *, separator: str = ", ") -> str:
    """``separator.join`` over anything, coercing members and never raising: a backend
    returning nulls once made ``str.join`` raise inside a completion warning and kill the run."""
    try:
        return separator.join(str(v) for v in (values or ()))  # type: ignore[union-attr]
    except _STOPS:
        raise
    except BaseException:  # noqa: BLE001
        return describe(values)


class _Trouble:
    """One kind of delivery trouble, as `DeliveryNotices` tracks it."""

    __slots__ = ("total", "printed", "printed_at", "detail", "what", "prints", "causes", "next_steps")

    def __init__(self, what: str) -> None:
        self.prints = 0
        self.total = 0
        self.printed = 0
        self.printed_at: float | None = None
        self.detail: str | None = None
        self.what = what
        #: How many of `total` each cause (plain words) explains, first seen first, and each one's next step.
        self.causes: dict[str, int] = {}
        self.next_steps: dict[str, str] = {}


class DeliveryNotices:
    """Delivery trouble, said in the TRAINING process while it happens (plan 1.7).

    Each KIND prints one line when it first happens, then at most once per `INTERVAL`
    seconds with the running count and its fix; `summary()` prints the rest for `finish()`.
    A no-op in the detached worker (``PROBE_OUTBOX_WORKER=1``): nobody reads its stderr.
    Why: DESIGN.md (DeliveryNotices).
    """

    INTERVAL = 300.0
    #: How long `summary` waits for a note being printed.
    SUMMARY_WAIT_SECONDS = 1.0
    DEAD_LETTER = "dead_letter"
    AUTH_BLOCK = "auth_block"
    DROP = "drop"
    STALLED = "stalled"
    #: A write refused before it was queued, never to be sent (a per-run token's for another run).
    REFUSED = "refused"
    #: A write that may already be in Probe, kept but never resent by itself (no key keeps a resend single).
    SET_ASIDE = "set_aside"
    #: The server slows the team's metric writes (429 `team_write_slowed`): they wait, and may be dropped.
    SLOWED = "slowed"

    _FIX = {
        DEAD_LETTER: "see `probe outbox status --failed`, fix the cause, then `probe outbox retry` (a big file: add it "
                     "again)",
        STALLED: "they stay on disk; see `probe outbox status`",
        REFUSED: "a per-run token writes only its own run, so send another run's writes with its own token",
        SET_ASIDE: "check each is not there, then `probe outbox retry <op id>` sends it (`probe outbox status` "
                   "lists them; a bare retry skips them)",
        SLOWED: "log fewer points a second, or ask Probe to raise the team's allowance",
    }

    def __init__(self, *, prefix: str = "probe", clock=None) -> None:
        import os
        import threading
        import time

        self._lock = threading.Lock()  # writes come from any thread (review of #2055)
        #: What `note` was told and not counted yet. Whoever holds the lock counts it, so a signal handler that notes in
        #: the middle of a note waits on nothing.
        self._noted: collections.deque[tuple] = collections.deque()
        self.prefix = prefix
        #: Monotonic seconds; the client's poller keeps time by it too.
        self.clock = clock or time.monotonic
        self._off = os.environ.get("PROBE_OUTBOX_WORKER") == "1"
        self._kinds: dict[str, _Trouble] = {}

    def note(self, kind: str, what: str, *, count: int = 1, detail: str | None = None, cause: str | None = None,
             next_step: str = "") -> None:
        """Record ``count`` more of ``kind``. ``what`` describes them, with
        ``{n}`` for the running total ("{n} write(s) dropped"). ``cause``: why, in plain words, said with its own
        ``next_step`` (none: "") in place of the kind's fix, each cause on its own (D5)."""
        if self._off:
            return
        try:
            self._noted.append((kind, what, count, detail, cause, next_step))
            self._count_noted()
        except Exception:  # noqa: BLE001 -- a notice may never be fatal
            # Not BaseException: a Ctrl-C or worker death signal mid-notice must still stop it.
            pass

    def _count_noted(self) -> None:
        """Count what `note` was told, unless another call holds the lock: that one counts it."""
        while self._noted and self._lock.acquire(blocking=False):
            try:
                while self._noted:
                    self._note(*self._noted.popleft())
            finally:
                self._lock.release()

    def _note(self, kind: str, what: str, count: int, detail: str | None, cause: str | None, next_step: str) -> None:
        now = self.clock()
        trouble = self._kinds.setdefault(kind, _Trouble(what))
        trouble.total += count
        trouble.what = what
        if detail is not None:
            trouble.detail = detail
        if cause is not None:
            trouble.causes[cause] = trouble.causes.get(cause, 0) + count
            trouble.next_steps[cause] = next_step
        if trouble.printed_at is None or now - trouble.printed_at >= self.INTERVAL:
            self._print(kind, trouble, now)

    def summary(self) -> None:
        """Print, once, each kind with trouble recorded since its last line."""
        if self._off:
            return
        try:
            if not self._lock.acquire(timeout=self.SUMMARY_WAIT_SECONDS):
                return  # held by the note a signal handler's finish() interrupted: it goes on with it after
            try:
                while self._noted:  # told while another call held the lock
                    self._note(*self._noted.popleft())
                for kind, trouble in self._kinds.items():
                    if trouble.total > trouble.printed:
                        self._print(kind, trouble, self.clock(), closing=True)
            finally:
                self._lock.release()
            self._count_noted()
        except Exception:  # noqa: BLE001 -- see `note`
            pass

    def _fix(self, kind: str) -> str:
        if kind == self.AUTH_BLOCK:
            return f"{SIGN_IN_HINT}; the queued writes deliver once it is fixed"
        return self._FIX.get(kind, "see `probe outbox status`")

    def _print(self, kind: str, trouble: _Trouble, now: float, *, closing: bool = False) -> None:
        trouble.printed, trouble.printed_at = trouble.total, now
        line = f"{self.prefix}: {trouble.what.format(n=trouble.total)}"
        if trouble.detail:
            line += f" ({trouble.detail})"
        line += f": {_get_cause_words(trouble)}." if trouble.causes else f"; {self._fix(kind)}."
        if closing:
            line += " (at close)"
        trouble.prints += 1
        if trouble.prints > 1:
            # The default filter shows an identical message from one place once: a reminder
            # must never repeat an earlier one's exact text (review of #2055).
            line = f"{line} (reminder {trouble.prints})"
        warn(line, stacklevel=5)


def _get_cause_words(trouble: _Trouble) -> str:
    """Each cause with its next step: `the disk was full; free disk space…` alone, else
    `2 because the disk was full — free disk space…; 1 because …`, the most frequent first."""
    if len(trouble.causes) == 1:
        (cause,) = trouble.causes
        step = trouble.next_steps[cause]
        return f"{cause}; {step}" if step else cause
    ranked = sorted(trouble.causes.items(), key=lambda item: -item[1])  # stable: ties keep first-seen order
    return "; ".join(
        f"{count:,} because {cause}" + (f" — {trouble.next_steps[cause]}" if trouble.next_steps[cause] else "")
        for cause, count in ranked
    )
