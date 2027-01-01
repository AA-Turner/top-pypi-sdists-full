# <!-- @scry.entry
# id: code.dispatch-wake-cap~b12652c1
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dispatch", "dispatch", "topic:wake-cap", "wake-cap", "topic:load-gate", "load-gate", "scope:reflect-worker"]
# summary: >
#   The box's cap on running wakes. The dispatcher starts no new wake while
#   this many are alive on the box, counting every track, instance and
#   linked project (hand-started wakes count but are never held). Set by
#   max_wakes in agent/runtime/state/load-gate-settings.json, else env
#   REFLECT_DISPATCH_MAX_WAKES, else 5; 0 or off means no cap. Held mail
#   stays queued; free slots go first to holders with an unread answer (a
#   kind: decision message from the originator), then to the holder whose
#   unread mail is oldest.
#   The count and the pid write share one box lock in the start check.
#   State in dispatch-wake-cap-hold.json, heartbeat slug
#   _dispatch-wake-cap-hold. Also: per box wake limit, max concurrent
#   wakes, holding new wakes 5 of 5 running, fairness, start order,
#   REFLECT_DISPATCH_WAKE_CAP, kick held, what holds a wake, answers
#   start first, decision message delay.
# rationale: >
#   The load gate reads a lagging average, so many wakes could start on calm
#   ticks and push the box far over once their tests and browsers began.
# applies: >
#   changing how many wakes may run at once, asking why a track with mail
#   does not start, changing the dispatcher's start order, changing what
#   holds a wake
# seeded_questions:
#   - "How many wakes may run at once on the box?"
#   - "How do I raise or turn off the wake cap?"
#   - "Which waiting track starts first when a slot frees?"
#   - "max concurrent wakes setting"
#   - "Does an answer to a question start before older mail?"
# @scry.entry.end -->
"""The box's cap on wakes running at the same time.

The dispatcher builds one :class:`CapRound` per run.  It hands every start
check the cap through the environment, holds back the checks of holders
with waiting work and starts them oldest mail first.  The check itself
(``agent.lib.tick.fire_if_signal_cli``) enforces the cap inside
:func:`slot`, so parallel checks cannot pass it together.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import tempfile
import time
from pathlib import Path

#: The setting in the environment (reflect.env or cron).
MAX_ENV = "REFLECT_DISPATCH_MAX_WAKES"
#: What the dispatcher hands a start check: "<cap>:<box root>".
CHECK_ENV = "REFLECT_DISPATCH_WAKE_CAP"
DEFAULT_MAX_WAKES = 5
HEARTBEAT_SLUG = "_dispatch-wake-cap-hold"
#: A state older than this was written by a dispatcher that has stopped.
STALE_AFTER_S = 180
#: Longest a start check waits for the box lock before it holds its wake.
LOCK_WAIT_S = 10.0
#: Longest the ordered starts wait for one check, and for all of them.
ONE_WAIT_S = 10.0
ORDER_BUDGET_S = 15.0


def _parse(value) -> int | None:
    """A cap (0 means off), or None when ``value`` sets nothing."""
    text = str("" if value is None else value).strip().lower()
    if text == "off":
        return 0
    return int(text) if text.isdecimal() else None


def resolve(root: Path, env=None) -> tuple[int | None, str]:
    """(cap, source): cap None means no cap.  The settings file wins over
    the environment, as for the load gate's numbers."""
    env = os.environ if env is None else env
    from agent.runtime.lib import load_settings  # noqa: PLC0415

    for value, source in (
        (load_settings.raw(root).get("max_wakes"), "setting"),
        (env.get(MAX_ENV), "env"),
    ):
        cap = _parse(value)
        if cap is not None:
            return (cap or None), source
    return DEFAULT_MAX_WAKES, "default"


def _state_dir(root: Path) -> Path:
    return Path(root) / "agent" / "runtime" / "state"


def state_path(root: Path) -> Path:
    return _state_dir(root) / "dispatch-wake-cap-hold.json"


def read_state(root: Path) -> dict:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def held_now(root: Path, now: float | None = None) -> dict:
    """The state of the last dispatcher run when it held someone, else {}."""
    state = read_state(root)
    at = state.get("at")
    now = time.time() if now is None else now
    fresh = isinstance(at, (int, float)) and now - at <= STALE_AFTER_S
    return state if fresh and state.get("held") else {}


def running(root: Path) -> int:
    """Wakes alive on the box, counted as the dashboard counts them."""
    from agent.cli.ops.wake import list_running_wakes  # noqa: PLC0415
    from agent.runtime.lib.linked_projects import (  # noqa: PLC0415
        each_linked_project_root,
    )

    dirs = {
        (Path(r) / "agent" / "runtime" / "tracks").resolve()
        for r in each_linked_project_root(Path(root))
    }
    return sum(len(list_running_wakes(d)) for d in dirs if d.is_dir())


def apply_to_env(env: dict, cap: int | None, root: Path) -> None:
    """Set or clear the cap in the environment of a start check."""
    if cap is None:
        env.pop(CHECK_ENV, None)
    else:
        env[CHECK_ENV] = f"{cap}:{root}"


@contextlib.contextmanager
def slot():
    """Held by a start check around taking its wake lock.  Yields True when
    the wake may start.  No cap in the environment (not started by the
    dispatcher): always True.  An error counting never stops a start."""
    cap_s, _, root_s = os.environ.get(CHECK_ENV, "").partition(":")
    if not (cap_s.isdecimal() and root_s):
        yield True
        return
    fh = None
    free = True
    try:
        _state_dir(Path(root_s)).mkdir(parents=True, exist_ok=True)
        fh = open(_state_dir(Path(root_s)) / "dispatch-wake-cap.lock", "a+")
        deadline = time.monotonic() + LOCK_WAIT_S
        while free:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    free = False  # try again at the next tick
                else:
                    time.sleep(0.05)
        if free:
            free = running(Path(root_s)) < int(cap_s)
    except Exception as exc:  # noqa: BLE001
        print(f"wake-cap: not counted, starting anyway: {exc}", flush=True)
    try:
        yield free
    finally:
        if fh is not None:
            fh.close()  # releases the lock


def _lock_alive(holder_dir: Path) -> bool:
    try:
        pid = int((holder_dir / "wake.lock").read_text().split()[0])
        os.kill(pid, 0)
    except PermissionError:
        return True
    except (OSError, ValueError, IndexError):
        return False
    return True


def _is_answer(path: Path) -> bool:
    """A ``kind: decision`` message from the originator: what the question
    registry sends a waiting track when a question is answered."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            lines = fh.read(2048).splitlines()
    except OSError:
        return False
    if not lines or lines[0].strip() != "---":
        return False
    head: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, _, value = line.partition(":")
        head.setdefault(key, value.strip().strip("'\""))
    return head.get("kind") == "decision" and head.get("from") == "originator"


def _unread(dirs: list[Path]) -> list[tuple[float, Path]]:
    """(mtime, path) of every finished message in ``dirs``."""
    from agent.runtime.inbox_ready import is_unfinished  # noqa: PLC0415

    found: list[tuple[float, Path]] = []
    for d in dirs:
        for path in d.glob("*.md"):
            try:
                if not path.name.startswith(".") and not is_unfinished(path):
                    found.append((path.stat().st_mtime, path))
            except OSError:
                continue
    return found


def _oldest(dirs: list[Path]) -> float | None:
    return min((at for at, _ in _unread(dirs)), default=None)


def wait_key(holder_dir: Path, n: int, now: float | None = None):
    """Where a holder stands in the queue (smaller starts first), or None
    when it is running or has no work waiting.  Holders with an unread
    answer from the originator, by their oldest answer; then other unread
    mail by its oldest message, then open followups, then an elapsed
    next-wake-by."""
    if _lock_alive(holder_dir):
        return None
    mail = [holder_dir / "inbox"]
    if n == 0:
        mail.append(holder_dir / "inbox" / ".routing-n0")
    unread = sorted(_unread(mail))
    for at, path in unread:
        if _is_answer(path):
            return (-1, at)
    if unread:
        return (0, unread[0][0])
    at = _oldest([holder_dir / "followup"])
    if at is not None:
        return (1, at)
    try:
        at = int((holder_dir / "next-wake-by.timestamp").read_text().strip())
    except (OSError, ValueError):
        return None
    return (2, at) if at <= (time.time() if now is None else now) else None


class CapRound:
    """The cap for one dispatcher run, across every project's tracks."""

    def __init__(self, cap: int, root: Path) -> None:
        self.cap, self.root = cap, Path(root)
        self._queue: list = []  # (key, holder_dir, starter)
        self._holders: list[Path] = []  # every holder with work waiting

    def apply_to_env(self, env: dict) -> None:
        apply_to_env(env, self.cap, self.root)

    def defer(self, holder_dir: Path, n: int, starter) -> bool:
        """True when the holder has work waiting: its check is started by
        :meth:`start_waiting`, not by the caller."""
        key = wait_key(holder_dir, n)
        if key is None:
            return False
        self._holders.append(holder_dir)
        self._queue.append((key, str(holder_dir), starter, holder_dir))
        return True

    def note_waiting(self, holder_dir: Path) -> None:
        """A holder whose check the planning round starts."""
        if not _lock_alive(holder_dir):
            self._holders.append(holder_dir)

    def start_waiting(self, ordered: bool = True, clock=time.monotonic,
                      sleep=time.sleep) -> list:
        """Start the queued checks, oldest first, each one after the one
        before it has taken its wake lock or exited.  Once the box is full
        (or the time for ordering is spent) the rest start together: the
        cap holds them in :func:`slot`.  ``ordered`` False starts them all
        at once (the load gate holds them anyway)."""
        queue = sorted(self._queue, key=lambda q: q[:2])
        self._queue = []
        procs: list = []
        deadline = clock() + ORDER_BUDGET_S
        while (ordered and queue and clock() < deadline
               and running(self.root) < self.cap):
            _key, _name, starter, holder_dir = queue.pop(0)
            proc = starter()
            procs.append(proc)
            stop = min(deadline, clock() + ONE_WAIT_S)
            while (proc.poll() is None and not _lock_alive(holder_dir)
                   and clock() < stop):
                sleep(0.05)
        procs.extend(q[2]() for q in queue)
        return procs

    def record(self, heartbeat_log: Path | None = None,
               now: float | None = None) -> dict:
        waiting = sum(1 for d in self._holders if not _lock_alive(d))
        return record(self.root, self.cap, running(self.root), waiting,
                      heartbeat_log, now)


def record(root: Path, cap: int | None, count: int, waiting: int,
           heartbeat_log: Path | None = None, now: float | None = None) -> dict:
    """Write the state file and, when the run held someone, one
    heartbeat.log line.  Returns the state.  Never raises."""
    now = time.time() if now is None else now
    try:
        held = cap is not None and count >= cap and waiting > 0
        prev = read_state(root)
        since = prev.get("since") if held and prev.get("held") else None
        state = {"held": held, "running": count, "cap": cap,
                 "waiting": waiting if held else 0,
                 "since": (since or int(now)) if held else None,
                 "at": int(now)}
        path = state_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".wake-cap-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, path)
        if held and heartbeat_log is not None:
            iso = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
            heartbeat_log.parent.mkdir(parents=True, exist_ok=True)
            with open(heartbeat_log, "a", encoding="utf-8") as fh:
                fh.write(f"{iso}\t{HEARTBEAT_SLUG}\t{count}\t{cap}\n")
        return state
    except Exception:  # noqa: BLE001
        return {}


def round_for_run(root: Path, kick: bool) -> "CapRound | None":
    """This dispatcher run's cap, or None when there is none.  A kick starts
    nothing while the last cron tick held someone, so that new mail does not
    take a freed slot ahead of older mail; the next tick starts in order."""
    cap, _source = resolve(root)
    if cap is None:
        if not kick and state_path(root).exists():
            record(root, None, 0, 0)  # the cap was turned off
        return None
    return CapRound(0 if kick and held_now(root) else cap, root)
