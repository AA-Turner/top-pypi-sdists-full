"""How long a caller waits for a Probe service that is still starting, not hung (D13 a): read from the records a
start already leaves (`starts.json`, `service.lock`, `service.pidns`), never a new file format."""

from __future__ import annotations

import os
import time

from . import paths, procid, start

#: Per root, the lock record (its holder, or () for none) an accepting socket with no live holder was first met
#: under, and when (monotonic): one OS activation has one end however many requests ask. A later one under another
#: holder has its own; one under the same dead holder (no service took the lock between) shares the first's end, so
#: past it it gets no wait and is silent at once: accepted, as its service never started either. Dropped once a
#: holder runs.
_first_seen: dict = {}


def get_start_end(*, is_accepted: bool) -> float | None:
    """When (monotonic) the wait for this root's starting service ends; None when it is not starting, or this process
    cannot tell (another node, another pid namespace, an older service's lock: today's behaviour). Starting: its
    newest spawn is younger than SPAWN_SETTLE_S and runs; the socket `is_accepted` with no live `service.lock` holder
    (the OS took it before a service did); or the holder is younger than SPAWN_SETTLE_S. Read on a home helper of
    this machine's service folder (S6), not the one a start runs on (it may take seconds): a home that stopped
    answering is not starting, never a hold on the caller. Never raises."""
    from ..durable import home_look

    try:
        end = home_look.run_home_look(lambda: _read_start_end_safely(is_accepted), None, paths.service_dir())
    except Exception:  # noqa: BLE001 -- unreadable: not starting
        return None
    return end if end is not None and end > time.monotonic() else None


def wait_for_start(timeout: float):
    """D13 b: a service still starting (`get_start_end`) is looked for again until its start's end, this attempt's
    `timeout` or the caller's deadline, whichever is first; never spawned again. None: not starting, or not up by then."""
    from . import service_api
    from .transports import get_answer_deadline

    asked, starting_until = time.monotonic(), get_start_end(is_accepted=False)
    if starting_until is None:
        return None
    end = min(each for each in (asked + timeout, starting_until, get_answer_deadline()) if each is not None)
    while time.monotonic() < end:
        time.sleep(min(start.get_poll_s(asked), max(0.0, end - time.monotonic())))
        left = end - time.monotonic()
        if left <= 0:  # its end passed while it slept: nothing is sent past it
            break
        connection = service_api.connect(min(0.5, left))
        if connection is not None:
            return connection
    return None


def _read_start_end_safely(is_accepted: bool) -> float | None:
    try:
        return _read_start_end(is_accepted)
    except Exception:  # noqa: BLE001 -- unreadable: not starting
        return None


def _read_start_end(is_accepted: bool) -> float | None:
    now, now_monotonic = time.time(), time.monotonic()
    spawn = start.get_last_spawn()
    if start.is_spawn_starting(spawn, now):
        return now_monotonic + float(spawn["at"]) + start.SPAWN_SETTLE_S - now
    holder = _read_holder()
    if holder is None:
        return None
    root = str(paths.root_dir())
    alive = procid.alive(*holder) if holder else False
    if alive is False:  # no live holder: the OS took the socket before a service took the lock
        if not is_accepted:
            return None
        seen = _first_seen.get(root)
        if seen is None or seen[0] != holder:  # the same dead holder keeps its first end (see `_first_seen`)
            seen = _first_seen[root] = (holder, now_monotonic)
        return seen[1] + start.SPAWN_SETTLE_S
    _first_seen.pop(root, None)
    if alive is not True:  # it runs, but whether it is the process the lock names cannot be read here
        return None
    age = get_process_age(holder[1])
    return None if age is None or age >= start.SPAWN_SETTLE_S else now_monotonic + start.SPAWN_SETTLE_S - age


def _read_holder() -> tuple[int, str] | tuple[()] | None:
    """`service.lock`'s `<pid> <start>`, only when `service.pidns` beside it names the same pair in this process's
    pid namespace: a pid means the same process only there. `()` when no service ever named itself there (no lock
    file, or an empty one): no holder at all, wherever it would run."""
    try:
        holder = paths.lock_path().read_text(encoding="utf-8").split()
    except FileNotFoundError:
        return ()
    except (OSError, ValueError):  # ValueError: not UTF-8
        return None
    if not holder:
        return ()
    try:
        beside = paths.get_pidns_path().read_text(encoding="utf-8").split()
        pid = int(holder[0])
    except (OSError, ValueError, IndexError):  # ValueError: not UTF-8, or no pid
        return None
    namespace = procid.get_pid_namespace()
    if len(holder) != 2 or len(beside) != 3 or beside[:2] != holder or not namespace or beside[2] != namespace:
        return None
    return pid, holder[1]


def get_process_age(started: str) -> float | None:
    """Seconds since a process with this kernel start time (`procid.start_time`: clock ticks since boot) began, on
    the boot clock /proc uses; None where it is not that (macOS) or will not read."""
    if not started.isdigit() or not hasattr(time, "CLOCK_BOOTTIME"):
        return None
    try:
        return time.clock_gettime(time.CLOCK_BOOTTIME) - int(started) / os.sysconf("SC_CLK_TCK")
    except (OSError, ValueError):
        return None
