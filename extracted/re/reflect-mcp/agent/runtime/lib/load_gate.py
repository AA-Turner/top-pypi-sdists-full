# @scry.entry
# id: code.dispatch-load-gate~3c93af1a
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:dispatch"
#   - "dispatch"
#   - "topic:load"
#   - "load"
#   - "topic:load-gate"
#   - "load-gate"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The dispatcher's load gate. Once per dispatcher tick it reads the
#   1-minute load average (os.getloadavg()[0]). When the load is above
#   the threshold, no new wake starts on that tick: the dispatcher
#   passes the reading to its start checks in the environment variable
#   REFLECT_DISPATCH_LOAD_HOLD ("<load>:<threshold>"), and
#   agent.lib.tick.fire_if_signal_cli returns before it takes a lock or
#   starts a wake, for every instance, pinned or reply mail included.
#   Work stays queued and starts on a later tick when the load is at or
#   below the threshold. The hold touches no running wake; a second,
#   higher threshold pauses their test and build processes
#   (code.dispatch-load-pause~8288430c). The threshold
#   is the number set on the dashboard's Settings page (Load gate,
#   code.dispatch-load-settings), else the environment variable
#   REFLECT_DISPATCH_LOAD_MAX, else 1.5 per CPU (12 on 8 cores). Each held tick
#   writes one line to heartbeat.log, "<ts>\t_dispatch-load-hold\t<load>\t
#   <threshold>", and the file agent/runtime/state/dispatch-load-hold.json
#   (held, load, threshold, since, at) that the dashboard shows. A wake
#   started by hand does not pass the check. The dispatcher's other
#   box-wide hold is the cap on running wakes
#   (code.dispatch-wake-cap~b12652c1). Also:
#   load average gate, hold new wakes, load above 12, 1.5 per core,
#   REFLECT_DISPATCH_LOAD_MAX, REFLECT_DISPATCH_LOAD_HOLD, _dispatch-load-hold,
#   dispatch-load-hold.json, steal time, 2026-12-24 load 34.
# rationale: >
#   On 2026-12-23 and 2026-12-24 the load average on the 8-core dev box
#   reached 25 to 34 and the dashboard took up to 10 s to answer, because
#   wakes started more Playwright Chrome and pytest runs than the box could
#   carry. The originator decided (answer a) that the dispatcher starts no
#   new wake above a load of 12.
# applies: >
#   changing when the dispatcher starts wakes, reading why a track with
#   backlog did not start, changing the load threshold, adding a hold to
#   the dispatcher's start check, showing dispatch state on the dashboard
# seeded_questions:
#   - "Why did the dispatcher not start a wake when a track has mail?"
#   - "What load stops the dispatcher starting wakes?"
#   - "How do I change the dispatcher load threshold?"
#   - "_dispatch-load-hold heartbeat line"
#   - "dispatch-load-hold.json"
# @scry.entry.end
"""Load gate of the dispatcher: no new wakes while the box is overloaded.

Pausing running wakes, far above this threshold, is in load_pause.

The dispatcher reads the load once per tick (:func:`evaluate`), tells
its start checks through the environment (:func:`export_hold`), and
writes the state the dashboard shows (:func:`record`).  The start check
(``agent.lib.tick.fire_if_signal_cli``) asks :func:`held_from_env`.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from agent.runtime.lib import load_settings as ls

#: Environment variable the dispatcher sets for its start checks.
HOLD_ENV = "REFLECT_DISPATCH_LOAD_HOLD"
#: Environment variable that overrides the threshold (a number).
MAX_ENV = ls.HOLD_ENV
#: Threshold per CPU core.
PER_CORE = ls.HOLD_PER_CORE
#: Slug of the heartbeat.log line.
HEARTBEAT_SLUG = "_dispatch-load-hold"


@dataclass(frozen=True)
class LoadReading:
    load: float
    threshold: float

    @property
    def held(self) -> bool:
        return self.load > self.threshold


def threshold(cpu_count: int | None = None, root: Path | None = None) -> float:
    """The load above which no new wake starts.

    The Settings page's number (``root``'s settings file), else
    ``REFLECT_DISPATCH_LOAD_MAX`` when set to a positive number, otherwise
    ``PER_CORE * cpu_count`` so it follows a resized box.
    """
    return ls.resolve(root, cpu_count)["hold"].value


def evaluate(
    load: float | None = None, cpu_count: int | None = None,
    root: Path | None = None,
) -> LoadReading | None:
    """Read the 1-minute load and the threshold.

    Returns None when the load cannot be read: a broken gate never
    stops dispatch.
    """
    if load is None:
        try:
            load = os.getloadavg()[0]
        except (OSError, AttributeError):
            return None
    return LoadReading(load=float(load), threshold=threshold(cpu_count, root))


def apply_to_env(env: dict, reading: LoadReading | None) -> None:
    """Set or clear the hold in ``env``, the copy of the environment a
    start check is given.  The dispatcher never writes its own
    ``os.environ``: a test that runs it in-process would leak the hold
    into every later test."""
    if reading is not None and reading.held:
        env[HOLD_ENV] = f"{reading.load:.2f}:{reading.threshold:.2f}"
    else:
        env.pop(HOLD_ENV, None)


def export_hold(reading: LoadReading | None) -> None:
    """Set or clear the hold in this process's environment (what a start
    check reads).  Used by tests; the dispatcher uses apply_to_env."""
    apply_to_env(os.environ, reading)


def held_from_env() -> LoadReading | None:
    """The reading the dispatcher passed in, when it held this tick."""
    raw = os.environ.get(HOLD_ENV, "").strip()
    if not raw:
        return None
    try:
        load_s, thr_s = raw.split(":", 1)
        return LoadReading(load=float(load_s), threshold=float(thr_s))
    except ValueError:
        return None


def state_path(project_root: Path) -> Path:
    return project_root / "agent" / "runtime" / "state" / "dispatch-load-hold.json"


def read_state(project_root: Path) -> dict:
    """The last state the dispatcher wrote, or {} when there is none."""
    try:
        data = json.loads(state_path(project_root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def record(
    project_root: Path,
    reading: LoadReading | None,
    heartbeat_log: Path | None = None,
    now: float | None = None,
) -> None:
    """Write the state file and, when held, one heartbeat.log line.

    Never raises: this is instrumentation.
    """
    if reading is None:
        return
    now = time.time() if now is None else now
    try:
        prev = read_state(project_root)
        since = prev.get("since") if prev.get("held") and reading.held else None
        state = {
            "held": reading.held,
            "load": round(reading.load, 2),
            "threshold": round(reading.threshold, 2),
            "since": since or int(now) if reading.held else None,
            "at": int(now),
            # The env overrides this tick saw (cron's, not the dashboard's).
            "env": ls.env_overrides(),
        }
        path = state_path(project_root)
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".load-hold-")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, path)
        if reading.held and heartbeat_log is not None:
            iso = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
            heartbeat_log.parent.mkdir(parents=True, exist_ok=True)
            with open(heartbeat_log, "a", encoding="utf-8") as fh:
                fh.write(
                    f"{iso}\t{HEARTBEAT_SLUG}\t"
                    f"{reading.load:.2f}\t{reading.threshold:.2f}\n"
                )
    except Exception:  # noqa: BLE001
        pass
