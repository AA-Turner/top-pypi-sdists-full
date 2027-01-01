# <!-- @scry.entry
# id: code.chrome-slots~40088d75
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:testing", "testing", "topic:playwright", "playwright",
#        "topic:load", "load", "scope:all-tracks", "all-tracks",
#        "topic:chrome-slots", "chrome-slots"]
# summary: >
#   Box-wide limit on headless-Chrome test sessions. At most N (default
#   2) Chromium browsers started by Playwright run at once across every
#   wake, worktree and shell on the machine. A slot is a flock on one of
#   N files in /tmp/reflect-chrome-slots; a process that dies frees its
#   slot at once. install() wraps BrowserType.launch and
#   launch_persistent_context (sync and async) so a launch waits for a
#   slot and the slot is freed when the browser closes. tests/conftest.py
#   installs it, so every pytest run is covered. A script that is not a
#   pytest run uses `chromium_slot()` or `bin/reflect-chrome-slot run --`.
#   The land lock's holder goes first: bin/reflect-land marks the test
#   steps it runs under the lock (REFLECT_CHROME_SLOT_FIRST), and while
#   a marked process waits no unmarked one takes a freed slot. Every
#   wait over 5 s is one JSON line in
#   ~/.local/state/reflect/chrome-slot-waits.log.
#   Also: chrome slots, headless Chrome limit, Playwright concurrency,
#   two at a time, load average, chromium.launch wait, REFLECT_CHROME_SLOTS,
#   priority waiter, lock holder first, slot wait log, chrome-slot-waits.log,
#   REFLECT_CHROME_SLOT_WAIT, chromium_slot, reflect-chrome-slot.
# rationale: >
#   On 2026-12-23 and 2026-12-24 the load average reached 25 to 34 on an
#   8-core box because many wakes ran Playwright Chrome and pytest at
#   once; the dashboard answered in up to 10 s. The originator chose a
#   limit of 2 concurrent Chrome test runs (question answer j).
# applies: >
#   writing a test or script that launches Playwright Chromium, changing
#   the number of concurrent Chrome sessions, debugging a test that
#   waits for a Chrome slot, running a screenshot script
# seeded_questions:
#   - "How many Chrome test runs may run at once?"
#   - "Why does my Playwright test wait before launching?"
#   - "How do I take a Chrome slot in a script?"
#   - "REFLECT_CHROME_SLOTS limit"
#   - "Does the land lock's holder get a Chrome slot first?"
#   - "Where are Chrome slot waits logged?"
# @scry.entry.end -->
"""At most N headless-Chrome sessions at once, box-wide.

A *slot* is an exclusive ``flock`` on ``<dir>/slot-<k>`` for ``k < N``.
The kernel drops the lock when the holding process exits or crashes, so
a dead holder never keeps a slot.  A process holds one slot however many
browsers it has open (a count of open browsers decides when it lets go),
so two processes can never each hold one slot while waiting for a second.

Settings (environment):

- ``REFLECT_CHROME_SLOTS``      the limit N, default 2; the value in
  ``<dir>/limit`` is used when the variable is unset.
- ``REFLECT_CHROME_SLOT_WAIT``  longest wait in seconds, default 1800.
  Past it the launch raises ``ChromeSlotTimeout``: a test fails with a
  clear message instead of running Chrome beyond the limit.
- ``REFLECT_CHROME_SLOTS_DIR``  the slot folder, default
  ``/tmp/reflect-chrome-slots``.  Tests of this module set it.
- ``REFLECT_CHROME_SLOT_HELD``  set by ``bin/reflect-chrome-slot run``;
  the process then already holds a slot and takes none.
- ``REFLECT_NO_CHROMIUM``       set by ``bin/reflect-land`` for its run of
  the runtime set, which holds the land lock: a Chromium start raises
  ``ChromiumNotAllowed`` at once instead of waiting for a slot.
- ``REFLECT_CHROME_SLOT_FIRST``  the pid of a land that holds the land
  lock, set by ``bin/reflect-land`` for its test steps only. While that
  process runs, a waiter with this mark goes first (below).
- ``REFLECT_CHROME_SLOT_WAITS_FILE``  set by the same steps; the seconds
  of each wait are appended to it, for the land's ``steps`` line.
- ``REFLECT_CHROME_SLOT_LOG``  the log of waits (``log_path()``).

**Who goes first.** A marked process that finds no free slot holds an
``flock`` on ``<dir>/first-<pid>-<thread>`` for as long as it waits, and
an unmarked waiter takes no slot while any such file is locked. The
kernel drops that lock with the process, so a file left behind by a
killed waiter holds nobody back. The limit is the same for everyone and
a slot that is held stays held.
"""
from __future__ import annotations

import contextlib
import fcntl
import functools
import json
import os
import random
import sys
import threading
import time
from pathlib import Path

DEFAULT_LIMIT = 2
DEFAULT_WAIT = 1800.0
LOG_EVERY = 30.0
POLL = 0.5
FIRST_ENV = "REFLECT_CHROME_SLOT_FIRST"
WAITS_ENV = "REFLECT_CHROME_SLOT_WAITS_FILE"
LOG_OVER = 5.0  # a wait longer than this writes one line to log_path()


class ChromeSlotTimeout(RuntimeError):
    """No Chrome slot came free within the longest wait."""


class ChromiumNotAllowed(BaseException):
    """A run that may start no Chromium tried to start one.

    Not an ``Exception``: a test that skips on any launch error
    (``except Exception: pytest.skip(...)``) must fail, not skip.
    """


def refuse_if_not_allowed() -> None:
    if not os.environ.get("REFLECT_NO_CHROMIUM"):
        return
    # "path::test (call)" while a test runs
    test = os.environ.get("PYTEST_CURRENT_TEST", "").rsplit(" (", 1)[0]
    who = f"the test {test}" if test else "this process"
    raise ChromiumNotAllowed(
        f"Chromium may not start in this run, and {who} tried to start it. "
        "This is the run of agent/runtime/tests/ that a land makes under the "
        "land lock, where nothing may wait for a Chrome slot. Mark the test "
        "as a browser test with @pytest.mark.browser (a whole file: "
        "pytestmark = pytest.mark.browser). The pretest and "
        "bin/reflect-suite-run then run it outside the lock.")


def slots_dir() -> Path:
    return Path(os.environ.get("REFLECT_CHROME_SLOTS_DIR") or "/tmp/reflect-chrome-slots")


def limit() -> int:
    raw = os.environ.get("REFLECT_CHROME_SLOTS", "").strip()
    if not raw:
        try:
            raw = (slots_dir() / "limit").read_text().strip()
        except OSError:
            raw = ""
    try:
        return max(1, int(raw))
    except ValueError:
        return DEFAULT_LIMIT


def max_wait() -> float:
    try:
        return float(os.environ.get("REFLECT_CHROME_SLOT_WAIT", ""))
    except ValueError:
        return DEFAULT_WAIT


def set_limit(n: int) -> None:
    """Write the box-wide limit (read by every process that does not set
    REFLECT_CHROME_SLOTS)."""
    d = _ensure_dir()
    (d / "limit").write_text(f"{max(1, int(n))}\n")
    with contextlib.suppress(OSError):
        os.chmod(d / "limit", 0o666)


def log_path() -> Path:
    """The log of waits: one file for the box, outside /tmp. A run with
    a slot folder of its own (tests) logs into that folder."""
    raw = os.environ.get("REFLECT_CHROME_SLOT_LOG")
    if raw:
        return Path(raw)
    if os.environ.get("REFLECT_CHROME_SLOTS_DIR"):
        return slots_dir() / "waits.log"
    state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state"
    return Path(state) / "reflect" / "chrome-slot-waits.log"


def is_first() -> bool:
    """This process runs a test step of a land that holds the land lock.
    The mark is that land's pid; it ends with the land, so a process left
    running after it goes first no longer."""
    raw = os.environ.get(FIRST_ENV, "")
    if not raw.isdigit() or int(raw) <= 0:
        return False
    try:
        os.kill(int(raw), 0)
    except ProcessLookupError:
        return False
    except OSError:
        pass  # it runs, as another user
    return True


def _ensure_dir() -> Path:
    d = slots_dir()
    d.mkdir(parents=True, exist_ok=True)
    with contextlib.suppress(OSError):
        os.chmod(d, 0o1777)
    return d


# ── one slot per process ────────────────────────────────────────────────

_lock = threading.Lock()
_fd: int | None = None
_users = 0


def _who() -> str:
    return json.dumps({"pid": os.getpid(), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "cmd": " ".join(sys.argv)[:200],
                       "wake": os.environ.get("REFLECT_WAKE_ID", "")})


def _try_take(d: Path, n: int) -> int | None:
    order = list(range(n))
    random.shuffle(order)
    for k in order:
        fd = os.open(d / f"slot-{k}", os.O_RDWR | os.O_CREAT, 0o666)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            os.close(fd)
            continue
        with contextlib.suppress(OSError):
            os.ftruncate(fd, 0)
            os.write(fd, _who().encode())
            os.fchmod(fd, 0o666)
        return fd
    return None


def _give_back(fd: int) -> None:
    with contextlib.suppress(OSError):
        os.ftruncate(fd, 0)
    os.close(fd)  # closing the descriptor drops the flock


# ── the land lock's holder goes first ───────────────────────────────────

def _announce(d: Path) -> tuple[int, Path]:
    """Say that a marked waiter waits, until _withdraw or the process ends."""
    p = d / f"first-{os.getpid()}-{threading.get_ident()}"
    fd = os.open(p, os.O_RDWR | os.O_CREAT, 0o666)
    fcntl.flock(fd, fcntl.LOCK_EX)  # a reader holds it for microseconds
    with contextlib.suppress(OSError):
        os.ftruncate(fd, 0)
        os.write(fd, _who().encode())
        os.fchmod(fd, 0o666)
    return fd, p


def _withdraw(announced: tuple[int, Path]) -> None:
    fd, p = announced
    with contextlib.suppress(OSError):
        p.unlink()
    os.close(fd)


def first_waiters() -> list[str]:
    """What each marked process that is waiting now wrote about itself."""
    out = []
    for p in sorted(slots_dir().glob("first-*")):
        try:
            fd = os.open(p, os.O_RDONLY)
        except OSError:
            continue
        try:
            fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)  # its waiter is gone
        except OSError:
            out.append(os.pread(fd, 4096, 0).decode(errors="replace"))
        finally:
            os.close(fd)
    return out


def _record(waited: float, first: bool, outcome: str, holders: list) -> None:
    """Write a wait down. A failure to write never fails the caller."""
    with contextlib.suppress(Exception):
        path = os.environ.get(WAITS_ENV)
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"{waited:.1f}\n")
    if waited <= LOG_OVER:
        return
    with contextlib.suppress(Exception):
        me = json.loads(_who())
        line = json.dumps({
            "at": me["at"], "waited_s": round(waited, 1), "pid": me["pid"],
            "wake": me["wake"], "cmd": me["cmd"], "first": first,
            "outcome": outcome, "holders": holders}) + "\n"
        p = log_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o666)
        try:
            os.write(fd, line.encode())
        finally:
            os.close(fd)


def _holders() -> list:
    """Who holds the slots now, as each holder wrote it."""
    out = []
    with contextlib.suppress(Exception):
        for s in status():
            if s["held"]:
                try:
                    out.append(json.loads(s["holder"]))
                except ValueError:
                    out.append(s["holder"])
    return out


def acquire(wait: float | None = None) -> None:
    """Take this process's slot (or add a user to the one it holds)."""
    global _fd, _users
    refuse_if_not_allowed()
    if os.environ.get("REFLECT_CHROME_SLOT_HELD"):
        return
    started = time.monotonic()
    deadline = started + (max_wait() if wait is None else wait)
    last_log = started
    first = is_first()
    holders: list | None = None  # set when the first try fails: a wait began
    announced = None
    outcome = "interrupted"
    try:
        while True:
            with _lock:
                if _fd is not None:
                    _users += 1
                    outcome = "got"
                    return
                d = _ensure_dir()
                fd = None
                if first or not first_waiters():
                    fd = _try_take(d, limit())
                    # A marked waiter that arrived meanwhile gets this one.
                    if fd is not None and not first and first_waiters():
                        _give_back(fd)
                        fd = None
                if fd is not None:
                    _fd, _users = fd, 1
                    outcome = "got"
                    if time.monotonic() - started > 1:
                        print(f"[chrome-slots] got a slot after {time.monotonic() - started:.0f}s",
                              file=sys.stderr, flush=True)
                    return
            if holders is None:
                holders = _holders()
                if first:
                    announced = _announce(d)
            now = time.monotonic()
            if now >= deadline:
                outcome = "timeout"
                raise ChromeSlotTimeout(
                    f"no Chrome slot came free in {now - started:.0f}s (limit {limit()}, "
                    f"see `bin/reflect-chrome-slot status`)")
            if now - last_log >= LOG_EVERY:
                print(f"[chrome-slots] waiting for a Chrome slot (limit {limit()}); "
                      f"{now - started:.0f}s so far", file=sys.stderr, flush=True)
                last_log = now
            time.sleep(POLL + random.random() * 0.3)
    finally:
        if announced is not None:
            _withdraw(announced)
        if holders is not None:
            _record(time.monotonic() - started, first, outcome, holders)


def release() -> None:
    global _fd, _users
    if os.environ.get("REFLECT_CHROME_SLOT_HELD"):
        return
    with _lock:
        if _users <= 0:
            return
        _users -= 1
        if _users == 0 and _fd is not None:
            _give_back(_fd)
            _fd = None


@contextlib.contextmanager
def chromium_slot(wait: float | None = None):
    """Hold a slot for the ``with`` block (for scripts that start Chrome)."""
    acquire(wait)
    try:
        yield
    finally:
        release()


def status() -> list[dict]:
    """Each slot: its number, whether it is held and what the holder wrote."""
    d, out = slots_dir(), []
    for k in range(limit()):
        p, held, who = d / f"slot-{k}", False, ""
        if p.exists():
            fd = os.open(p, os.O_RDONLY)
            try:
                # shared, so two readers never see each other as a holder
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
                fcntl.flock(fd, fcntl.LOCK_UN)
            except OSError:
                held = True
                with contextlib.suppress(OSError):
                    who = p.read_text()
            finally:
                os.close(fd)
        out.append({"slot": k, "held": held, "holder": who})
    return out


# ── Playwright patch ────────────────────────────────────────────────────

_INSTALLED = "_reflect_chrome_slots"


def _hold_until_closed(obj, closer_name: str):
    """Release this browser's use of the slot once, on close or disconnect."""
    done = threading.Event()

    def once():
        if not done.is_set():
            done.set()
            release()

    real_close = getattr(obj, closer_name)

    @functools.wraps(real_close)
    def close(*a, **k):
        try:
            return real_close(*a, **k)
        finally:
            once()

    with contextlib.suppress(Exception):
        setattr(obj, closer_name, close)
    with contextlib.suppress(Exception):
        obj.on("disconnected" if closer_name == "close" and hasattr(obj, "is_connected") else "close",
               lambda *_: once())
    return once


def install() -> None:
    """Make every Playwright Chromium launch in this process take a slot."""
    try:
        from playwright import sync_api as sa
    except ImportError:
        return
    if getattr(sa.BrowserType.launch, _INSTALLED, False):
        return

    for name in ("launch", "launch_persistent_context"):
        real = getattr(sa.BrowserType, name)

        def make(real=real, name=name):
            def patched(self, *a, **k):
                if self.name != "chromium":
                    return real(self, *a, **k)
                acquire()
                try:
                    obj = real(self, *a, **k)
                except BaseException:
                    release()
                    raise
                _hold_until_closed(obj, "close")
                return obj
            patched.__wrapped__ = real
            setattr(patched, _INSTALLED, True)
            return patched

        setattr(sa.BrowserType, name, make())

    with contextlib.suppress(ImportError):
        from playwright import async_api as aa
        for name in ("launch", "launch_persistent_context"):
            real = getattr(aa.BrowserType, name)

            def make_async(real=real):
                async def patched(self, *a, **k):
                    import asyncio
                    if self.name != "chromium":
                        return await real(self, *a, **k)
                    refuse_if_not_allowed()
                    await asyncio.to_thread(acquire)
                    try:
                        obj = await real(self, *a, **k)
                    except BaseException:
                        release()
                        raise
                    _hold_until_closed_async(obj)
                    return obj
                setattr(patched, _INSTALLED, True)
                return patched

            setattr(aa.BrowserType, name, make_async())


def _hold_until_closed_async(obj) -> None:
    done = threading.Event()

    def once(*_):
        if not done.is_set():
            done.set()
            release()

    real_close = obj.close

    async def close(*a, **k):
        try:
            return await real_close(*a, **k)
        finally:
            once()

    with contextlib.suppress(Exception):
        obj.close = close
    with contextlib.suppress(Exception):
        obj.on("disconnected" if hasattr(obj, "is_connected") else "close", once)
