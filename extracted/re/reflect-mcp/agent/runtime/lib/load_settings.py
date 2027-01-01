# @scry.entry
# id: code.dispatch-load-settings~f4ef91fb
# kind: code
# status: active
# weight: 0.8
# tags: ["topic:dispatch", "dispatch", "topic:load-gate", "load-gate",
#        "topic:settings", "settings", "scope:runtime", "runtime"]
# summary: >
#   The load gate's five numbers (hold new wakes above, pause running
#   wakes above, resume at or below, ticks over the pause line, longest
#   pause) as a box setting. Precedence: the settings file
#   agent/runtime/state/load-gate-settings.json, then the
#   REFLECT_DISPATCH_LOAD_* env vars, then per-CPU defaults. resolve()
#   gives each number with its source; save() validates and appends
#   every change to load-gate-settings-log.jsonl. The same file may hold
#   max_wakes, the wake cap (code.dispatch-wake-cap~b12652c1), which
#   save() leaves in place. Also: max_wakes, load gate knobs,
#   Settings page load gate, load-gate-settings.json, hold threshold,
#   pause threshold, resume threshold, change the dispatcher load limit.
# rationale: >
#   The originator wants to lower the load numbers himself from the
#   dashboard without editing the cron line (2026-12-26).
# applies: >
#   changing the load gate numbers, adding a load gate knob, debugging
#   which threshold the dispatcher used, reading who changed a threshold
# seeded_questions:
#   - "Where is the load hold threshold set?"
#   - "What wins, the Settings page or the env var?"
#   - "load-gate-settings.json precedence"
# @scry.entry.end
# @scry.bind load-settings-gate~8c015c98 code.dispatch-load-gate~3c93af1a
"""The load gate's numbers: settings file, then env vars, then defaults.

The box's settings file is ``agent/runtime/state/load-gate-settings.json``
(written from the dashboard's Settings page); every change also appends a
line to ``load-gate-settings-log.jsonl``.  :func:`resolve` gives each
number with where it comes from.  A missing, unreadable or malformed
file, or a bad value in it, falls back to the env var or the default: it
never stops a dispatcher tick.
"""

from __future__ import annotations

import json
import math
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

HOLD_ENV = "REFLECT_DISPATCH_LOAD_MAX"
PAUSE_ENV = "REFLECT_DISPATCH_LOAD_PAUSE"
RESUME_ENV = "REFLECT_DISPATCH_LOAD_RESUME"
MAX_PAUSE_ENV = "REFLECT_DISPATCH_LOAD_PAUSE_MAX_S"
TICKS_ENV = "REFLECT_DISPATCH_LOAD_PAUSE_TICKS"
ENV_NAMES = (HOLD_ENV, PAUSE_ENV, RESUME_ENV, MAX_PAUSE_ENV, TICKS_ENV)

HOLD_PER_CORE = 1.5
PAUSE_PER_CORE = 3.0
DEFAULT_TICKS = 2
DEFAULT_MAX_PAUSE_MIN = 20

KEYS = ("hold", "pause", "resume", "pause_ticks", "max_pause_minutes")
LABELS = {"hold": "Hold", "pause": "Pause", "resume": "Resume",
          "pause_ticks": "Ticks", "max_pause_minutes": "Longest pause"}
MOST = {"hold": 10_000, "pause": 10_000, "resume": 10_000,
        "pause_ticks": 1_000, "max_pause_minutes": 1440}


class Invalid(ValueError):
    """A change the gate refuses; ``errors`` is {key: plain message}."""

    def __init__(self, errors: dict[str, str]):
        super().__init__("; ".join(errors.values()))
        self.errors = errors


@dataclass(frozen=True)
class Knob:
    value: float | None  # in effect; None: pausing is off
    source: str          # "setting", "env" or "default"


def path(root: Path) -> Path:
    return Path(root) / "agent" / "runtime" / "state" / "load-gate-settings.json"


def log_path(root: Path) -> Path:
    return path(root).with_name("load-gate-settings-log.jsonl")


def env_overrides(env=None) -> dict[str, str]:
    """The load gate's env vars that are set, by name."""
    env = os.environ if env is None else env
    return {n: env[n] for n in ENV_NAMES if str(env.get(n, "")).strip()}


def problem(key: str, value) -> str | None:
    """Why ``value`` cannot be the setting ``key``; None when it can."""
    name = LABELS[key]
    if isinstance(value, bool) or not isinstance(value, (int, float)) \
            or not math.isfinite(value) or value <= 0:
        return f"{name} must be a positive number."
    if key == "pause_ticks" and value != int(value):
        return f"{name} must be a whole number."
    if value > MOST[key]:
        return f"{name} can be at most {MOST[key]}."
    return None


def raw(root: Path | None) -> dict:
    """The settings file as written; {} when there is none.  It also holds
    keys this module does not manage (max_wakes, the wake cap)."""
    if root is None:
        return {}
    try:
        data = json.loads(path(root).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def read(root: Path | None) -> dict[str, float]:
    """The valid numbers of the settings file; {} when there is none."""
    if root is None:
        return {}
    try:
        data = json.loads(path(root).read_text(encoding="utf-8"))
        return {k: data[k] for k in KEYS
                if k in data and problem(k, data[k]) is None}
    except Exception:  # noqa: BLE001 - a bad file never stops a tick
        return {}


def _env_number(env, name: str) -> float | None:
    try:
        value = float(str(env.get(name, "")).strip())
    except ValueError:
        return None
    return value if math.isfinite(value) and value >= 0 else None


def _resolve(saved: dict, cpu_count: int | None, env) -> dict[str, Knob]:
    cpus = cpu_count or os.cpu_count() or 1
    out: dict[str, Knob] = {}

    def pick(key: str, from_env: float | None, default: float) -> Knob:
        if key in saved:
            return Knob(saved[key], "setting")
        if from_env is not None:
            return Knob(from_env, "env")
        return Knob(default, "default")

    hold_env = _env_number(env, HOLD_ENV)
    out["hold"] = pick("hold", hold_env or None, HOLD_PER_CORE * cpus)
    pause = pick("pause", _env_number(env, PAUSE_ENV), PAUSE_PER_CORE * cpus)
    if "pause" not in saved and (
            str(env.get(PAUSE_ENV, "")).strip().lower() == "off"
            or pause.value == 0):
        pause = Knob(None, "env")
    out["pause"] = pause
    resume = pick("resume", _env_number(env, RESUME_ENV), out["hold"].value)
    if pause.value and resume.value > pause.value:
        resume = Knob(pause.value, resume.source)
    out["resume"] = resume
    out["pause_ticks"] = pick(
        "pause_ticks", _env_number(env, TICKS_ENV), DEFAULT_TICKS)
    seconds = _env_number(env, MAX_PAUSE_ENV)
    out["max_pause_minutes"] = pick(
        "max_pause_minutes", None if seconds is None else seconds / 60,
        DEFAULT_MAX_PAUSE_MIN)
    return out


def resolve(root: Path | None, cpu_count: int | None = None,
            env=None) -> dict[str, Knob]:
    """Each number in effect and where it comes from."""
    return _resolve(read(root), cpu_count, os.environ if env is None else env)


def check(saved: dict, cpu_count: int | None, env) -> dict[str, str]:
    """{key: message} for the settings ``saved`` would leave in effect."""
    errors = {k: why for k, v in saved.items() if (why := problem(k, v))}
    if errors:
        return errors
    now = _resolve(saved, cpu_count, env)
    hold, pause = now["hold"].value, now["pause"].value
    if pause is not None and pause <= hold:
        errors["pause"] = f"Pause must be above hold ({hold:g})."
    # The resume as given, before it is capped at the pause line.
    resume = saved.get("resume", _env_number(env, RESUME_ENV))
    if resume is not None and resume > hold:
        errors["resume"] = f"Resume must be at or below hold ({hold:g})."
    return errors


def _write(target: Path, data: dict) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=str(target.parent), prefix=".load-set-")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    os.replace(tmp, target)


def save(root: Path, changes: dict, *, by: str, cpu_count: int | None = None,
         env=None, now: float | None = None) -> dict[str, float]:
    """Apply ``changes`` ({key: number, or None to reset}) to the file and
    log each one.  Raises :class:`Invalid` and writes nothing when the
    result would not be valid."""
    env = os.environ if env is None else env
    before = read(root)
    after = dict(before)
    for key, value in changes.items():
        if key not in KEYS:
            raise Invalid({key: f"Unknown setting {key!r}."})
        if value is None:
            after.pop(key, None)
        else:
            after[key] = value
    errors = check(after, cpu_count, env)
    if errors:
        raise Invalid(errors)
    changed = [k for k in KEYS if before.get(k) != after.get(k)]
    if not changed:
        return after
    old, new = _resolve(before, cpu_count, env), _resolve(after, cpu_count, env)
    at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(
        time.time() if now is None else now))
    # Keys this module does not manage stay in the file.
    other = {k: v for k, v in raw(root).items() if k not in KEYS}
    _write(path(root), {**other, **after})
    with open(log_path(root), "a", encoding="utf-8") as fh:
        for key in changed:
            fh.write(json.dumps({
                "at": at, "by": by, "key": key,
                "old": before.get(key), "new": after.get(key),
                "old_effective": old[key].value,
                "new_effective": new[key].value}) + "\n")
    return after
