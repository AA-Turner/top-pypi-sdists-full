# @scry.entry
# id: code.dispatch-load-pause~8288430c
# kind: code
# status: active
# weight: 0.85
# tags: ["topic:dispatch", "dispatch", "topic:load", "load",
#        "topic:load-gate", "load-gate", "topic:load-pause", "load-pause",
#        "scope:runtime", "runtime"]
# summary: >
#   The second step of the dispatcher's load gate: above 3 per CPU (24 on
#   8 cores) for two ticks, each cron tick stops (SIGSTOP) the heavy
#   child processes of one dispatcher-started wake, most CPU first; at or
#   below the hold threshold it continues (SIGCONT) two wakes per tick; a
#   pause ends after 20 minutes at most. The wake itself, its claude CLI
#   and its MCP servers are never stopped. State in
#   agent/runtime/state/dispatch-load-pause.json, heartbeat slugs
#   _dispatch-load-pause and _dispatch-load-resume. Also: pause running
#   wakes, load above 24, REFLECT_DISPATCH_LOAD_PAUSE,
#   REFLECT_DISPATCH_LOAD_RESUME, REFLECT_DISPATCH_LOAD_PAUSE_MAX_S,
#   paused test run, stopped pytest, deadman, wake.load-paused. The
#   dashboard's Settings page (Load gate) overrides these numbers
#   (code.dispatch-load-settings).
# rationale: >
#   On 2026-12-24 the load sat at 18 to 27 on 8 cores while new wakes
#   were already held; the originator asked that running wakes be paused.
#   The CPU is used by test runners and browsers, not by the wake
#   processes, and a stopped wake process would keep its locks.
# applies: >
#   changing the pause or resume thresholds, debugging a test run that
#   stood still or timed out after a pause, turning pausing off
# seeded_questions:
#   - "Why did my test run stop for several minutes?"
#   - "How do I turn off pausing of wakes under load?"
#   - "_dispatch-load-pause heartbeat line"
#   - "What load pauses running wakes and when do they resume?"
# @scry.entry.end
# @scry.bind load-pause-gate~8c015c98 code.dispatch-load-gate~3c93af1a
"""Pause the heavy work of running wakes while the box is far over load.

:func:`tick` is called once per cron dispatch.  Settings (environment):

The Settings page's numbers (:mod:`load_settings`, read from
``state_root``) come first, then these:

- ``REFLECT_DISPATCH_LOAD_PAUSE``       load above which wakes are paused,
  default 3 per CPU; ``off`` or ``0`` turns pausing off (and resumes).
- ``REFLECT_DISPATCH_LOAD_RESUME``      load at or below which they resume,
  default the hold threshold of :mod:`load_gate` (1.5 per CPU).
- ``REFLECT_DISPATCH_LOAD_PAUSE_MAX_S`` longest pause, default 1200.
- ``REFLECT_DISPATCH_LOAD_PAUSE_TICKS`` ticks in a row over the pause
  threshold before the first pause, default 2.
- ``REFLECT_DISPATCH_LOAD_PAUSE_MIN_CORES`` a wake using less CPU than
  this is left alone, default 0.5.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from agent.runtime.lib import load_gate as lg
from agent.runtime.lib import load_pause_peers as peers
from agent.runtime.lib import load_pause_procs as procs
from agent.runtime.lib import load_settings as ls

PAUSE_ENV = ls.PAUSE_ENV
RESUME_ENV = ls.RESUME_ENV
MAX_PAUSE_ENV = ls.MAX_PAUSE_ENV
TICKS_ENV = ls.TICKS_ENV
MIN_CORES_ENV = "REFLECT_DISPATCH_LOAD_PAUSE_MIN_CORES"
DEFAULT_MAX_PAUSE_S = ls.DEFAULT_MAX_PAUSE_MIN * 60
#: A wake resumed by the cap (or for a Chrome slot) is not paused again
#: for this long.
COOLDOWN_S = 600
PAUSE_PER_TICK = 1
RESUME_PER_TICK = 2
#: A load this much under the last tick's is falling: pause no more.
FALLING = 1.0
#: Ticks further apart than this do not count as "in a row".
GAP_S = 180
SAMPLE_S = 1.0


def _number(name: str, default: float) -> float:
    try:
        value = float(os.environ.get(name, "").strip())
    except ValueError:
        return default
    return value if value >= 0 else default


def pause_threshold(cpu_count: int | None = None,
                    root: Path | None = None) -> float | None:
    """The load above which wakes are paused; None when pausing is off."""
    return ls.resolve(root, cpu_count)["pause"].value


def resume_threshold(cpu_count: int | None = None,
                     root: Path | None = None) -> float:
    return ls.resolve(root, cpu_count)["resume"].value


def max_pause_s(root: Path | None = None) -> float:
    return ls.resolve(root)["max_pause_minutes"].value * 60


def state_path(root: Path) -> Path:
    return root / "agent" / "runtime" / "state" / "dispatch-load-pause.json"


def read_state(root: Path) -> dict:
    try:
        data = json.loads(state_path(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_state(root: Path, state: dict) -> None:
    path = state_path(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".load-pause-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, path)


def _send(entries: list, sig: int) -> None:
    """Signal the [pid, start] entries that are still the same process."""
    for pid, start in entries:
        if procs.start_time(pid) == start:
            try:
                os.kill(pid, sig)
            except OSError:
                pass


def _sample(pids: list[int]) -> dict[int, float]:
    """CPU cores each process used over the last second."""
    before = {p: procs.cpu_ticks(p) for p in pids}
    t0 = time.monotonic()
    time.sleep(SAMPLE_S)
    span = (time.monotonic() - t0) * os.sysconf("SC_CLK_TCK")
    return {p: max(0, procs.cpu_ticks(p) - before[p]) / span for p in pids}


def _key(root, track: str, instance: int) -> str:
    return f"{root}|{track}|{instance}"


def _log(rec: dict, event: str, load: float, extra: dict,
         heartbeat_log: Path | None, now: float) -> None:
    """One heartbeat line, one line in the wake's record, one event."""
    iso = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
    who = f"{rec['track']}#{rec['instance']}"
    detail = "\t".join(str(v) for v in extra.values())
    try:
        if heartbeat_log is not None:
            slug = "pause" if event == "paused" else "resume"
            with open(heartbeat_log, "a", encoding="utf-8") as fh:
                fh.write(f"{iso}\t_dispatch-load-{slug}\t{who}\t"
                         f"{load:.2f}\t{detail}\n")
        runtime = Path(rec["root"]) / "agent" / "runtime"
        payload = {"event": event, "at": iso, "load": round(load, 2),
                   "instance": rec["instance"], **extra}
        record = runtime / "wakes" / rec["track"] / (rec["wake_id"] or "-")
        if record.is_dir():
            with open(record / "load-pauses.jsonl", "a") as fh:
                fh.write(json.dumps(payload) + "\n")
            from agent.runtime.events import emit_event  # noqa: PLC0415
            emit_event(f"wake.load-{event}", rec["track"], rec["wake_id"],
                       payload, runtime_root=runtime)
        print(f"{iso} dispatch.load-{event}: {who} load {load:.2f} {detail}",
              flush=True)
    except Exception as exc:  # noqa: BLE001 - a record never stops a resume
        print(f"dispatch.load-pause.log-error: {exc}", file=sys.stderr)


def _log_nothing(skipped: list, load: float, heartbeat_log: Path | None,
                 now: float) -> None:
    iso = time.strftime("%Y-%m-%dT%H-%M-%SZ", time.gmtime(now))
    why = "; ".join(skipped)
    print(f"{iso} dispatch.load-nopause: load {load:.2f}, {why}", flush=True)
    if heartbeat_log is not None:
        try:
            with open(heartbeat_log, "a", encoding="utf-8") as fh:
                fh.write(f"{iso}\t_dispatch-load-nopause\t{load:.2f}\t{why}\n")
        except OSError:
            pass


def spawn_deadman(state: Path, since: float, seconds: float,
                  procs_: list) -> None:
    """A detached sleeper that continues ``procs_`` if no tick ever does."""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("REFLECT_WAKE")}
    subprocess.Popen(
        [sys.executable, "-m", "agent.runtime.lib.load_pause", "--deadman",
         str(state), str(since), str(seconds), json.dumps(procs_)],
        env=env, start_new_session=True, stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _deadman(state: str, since: str, seconds: str, entries: str) -> None:
    time.sleep(float(seconds))
    try:
        paused = json.loads(Path(state).read_text()).get("paused", [])
    except (OSError, ValueError):
        paused = []
    # A later pause of the same process has its own deadman.
    later = {tuple(e) for r in paused if r["since"] > float(since)
             for e in r["procs"]}
    _send([e for e in json.loads(entries) if tuple(e) not in later],
          signal.SIGCONT)


def _stoppable(wake, snapshot: dict) -> list:
    return [[p, snapshot[p].start] for p in wake.heavy
            if snapshot[p].state not in ("T", "t")]


def _choose(wakes, sampler, taken: set, cooling: dict, roots, snapshot,
            skipped: list):
    """(wake, cpu) that may be paused, the most CPU first."""
    cands = [w for w in wakes if w.heavy
             and _key(w.root, w.track, w.instance) not in taken]
    cores = sampler([p for w in cands for p in w.heavy]) if cands else {}
    least = _number(MIN_CORES_ENV, 0.5)
    ranked = sorted(cands, key=lambda w: -sum(cores[p] for p in w.heavy))
    for wake in ranked:
        cpu = sum(cores[p] for p in wake.heavy)
        if cpu < least:
            return
        why = "paused too long just now" \
            if _key(wake.root, wake.track, wake.instance) in cooling \
            else peers.skip_reason(wake, snapshot, roots)
        if why:
            skipped.append(f"{wake.track}#{wake.instance}: {why}")
            continue
        yield wake, cpu


def _note(rec: dict, event: str, load: float, detail: str,
          max_s: float = 0) -> None:
    who = f"{rec['track']} instance {rec['instance']}"
    if rec["wake_id"]:
        who += f" (wake {rec['wake_id']})"
    if event == "paused":
        body = (f"Paused for load: {who}. The box is at load {load:.0f}, so "
                "the dispatcher stopped this wake's test or build "
                "processes. They resume on their own when the load is down, "
                f"after {max_s / 60:g} minutes at most.")
    else:
        body = f"Resumed: {who}, after {detail}. Load is {load:.0f}."
    peers.tell(Path(rec["root"]), rec["track"], body)


def tick(roots: list[Path], load: float | None, *, state_root: Path,
         now: float | None = None, cpu_count: int | None = None,
         heartbeat_log: Path | None = None, deadman: bool = True,
         sampler=None) -> None:
    """One dispatcher tick of the load pause."""
    now = time.time() if now is None else now
    state = read_state(state_root)
    paused = state.get("paused", [])
    knobs = ls.resolve(state_root, cpu_count)
    pause_at = knobs["pause"].value
    resume_at = knobs["resume"].value
    max_s = knobs["max_pause_minutes"].value * 60
    reading = 0.0 if load is None else float(load)
    gap = now - state.get("at", 0) > GAP_S
    over = 0 if gap else state.get("over", 0)
    over = over + 1 if pause_at and reading > pause_at else 0
    cooling = {k: t for k, t in state.get("cooldown", {}).items() if t > now}
    new_state = {"at": now, "over": over, "load": reading,
                 "cooldown": cooling, "paused": paused}
    if not paused and not over:
        if state:
            _write_state(state_root, new_state)
        return

    snapshot = procs.snapshot()
    wakes = procs.find_wakes(roots, snapshot)
    by_key = {_key(w.root, w.track, w.instance): w for w in wakes}
    keep, eased = [], 0
    for rec in sorted(paused, key=lambda r: r["since"]):
        key = _key(rec["root"], rec["track"], rec["instance"])
        reason = None
        if procs.start_time(rec["pid"]) != rec["start"]:
            reason = "wake-ended"
        elif not pause_at:
            reason = "pausing-off"
        elif now - rec["since"] >= max_s:
            reason = "max-pause"
        elif load is not None and reading <= resume_at \
                and eased < RESUME_PER_TICK:
            reason, eased = "load", eased + 1
        if reason:
            _send(rec["procs"], signal.SIGCONT)
            if reason == "max-pause":
                cooling[key] = now + COOLDOWN_S
            _log(rec, "resumed", reading,
                 {"paused_s": int(now - rec["since"]), "reason": reason},
                 heartbeat_log, now)
            _note(rec, "resumed", reading,
                  f"{int(now - rec['since'])} s ({reason})")
            continue
        keep.append(rec)
        # A paused wake that started more heavy work: stop that too.
        wake = by_key.get(key)
        if wake and reading > resume_at:
            new = [e for e in _stoppable(wake, snapshot)
                   if not peers.held_lock(e[0])]
            if new:
                rec["procs"] += [e for e in new if e not in rec["procs"]]
                _write_state(state_root, dict(new_state, paused=keep))
                _send(new, signal.SIGSTOP)
    new_state["paused"] = keep

    falling = not gap and "load" in state and reading < state["load"] - FALLING
    ticks = max(1, int(knobs["pause_ticks"].value))
    if pause_at and reading > pause_at and over >= ticks and not falling:
        taken = {_key(r["root"], r["track"], r["instance"]) for r in keep}
        done, skipped = 0, []
        for wake, cpu in _choose(wakes, sampler or _sample, taken, cooling,
                                 roots, snapshot, skipped):
            entries = _stoppable(wake, snapshot)
            if not entries:
                continue
            rec = {"root": str(wake.root), "track": wake.track,
                   "instance": wake.instance, "wake_id": wake.wake_id,
                   "pid": wake.pid, "start": wake.start, "since": now,
                   "cpu": round(cpu, 2), "procs": entries}
            keep.append(rec)
            # Written before the signal: a tick that dies here leaves a
            # record the next tick resumes from.
            _write_state(state_root, new_state)
            if deadman:
                spawn_deadman(state_path(state_root), now,
                              max_s + 120, entries)
            _send(entries, signal.SIGSTOP)
            _log(rec, "paused", reading,
                 {"cpu_cores": rec["cpu"], "processes": len(entries)},
                 heartbeat_log, now)
            _note(rec, "paused", reading, "", max_s)
            done += 1
            if done >= PAUSE_PER_TICK:
                break
        if not done and skipped:
            new_state["skipped"] = skipped
            if skipped != state.get("skipped"):
                _log_nothing(skipped, reading, heartbeat_log, now)
    _write_state(state_root, new_state)


if __name__ == "__main__" and sys.argv[1:2] == ["--deadman"]:
    _deadman(*sys.argv[2:6])
