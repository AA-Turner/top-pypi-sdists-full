# @scry.entry
# id: code.schedule-check~661b6cac
# kind: code
# status: active
# weight: 0.8
# tags:
#   - "topic:scheduler"
#   - "scheduler"
#   - "topic:schedule-checks"
#   - "schedule-checks"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   The grammar of a schedule file's `check` (design
#   design.schedule-checks~0a841a52, sections 4, 10 and 11): parse()
#   reads one or raises CheckError with one sentence, describe() turns
#   it into the sentence the CLI, dashboard, message and alerts show,
#   evaluate() combines results through all, any and not and calls the
#   registered evaluator for every other kind, validate_options()
#   checks check_timeout_s, fire_on, once, check_mode, notify and the 5-minute
#   floor, and load_policy() reads agent/runtime/schedule-checks.yaml.
#   It reads nothing on the box except that policy file; the evaluators of
#   the config kinds are in agent/lib/schedule_check_kinds.py and that of
#   `script` in agent/lib/schedule_check_script.py, which this module
#   imports so that they are registered. Also:
#   schedule check grammar, Check, Result, CheckError, PolicyError,
#   register, EVALUATORS, path_exists, path_exists_glob, new_files,
#   http_status, no_report_within, script, script_checks, http_checks,
#   max_running, waitFor, conditional schedule.
# rationale: >
#   One module says what a check is, so the loader, the runner and
#   every place a check is shown cannot read it differently.
# applies: >
#   adding a check kind, writing an evaluator for a schedule check,
#   showing a schedule's condition, changing what the loader refuses in
#   a check, reading the schedule-check box policy
# seeded_questions:
#   - "Where is the schedule check grammar parsed?"
#   - "How do I register an evaluator for a schedule check kind?"
#   - "schedule_check parse describe evaluate"
#   - "What are the defaults of schedule-checks.yaml?"
# @scry.entry.end
"""The `check` field of a schedule file: parse, describe, combine.

Nothing here looks at the box to decide a condition. Evaluators for the
kinds other than `all`, `any` and `not` are registered by the code that
implements them: schedule_check_kinds for the config kinds and
schedule_check_script for `script`.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path
from typing import Any, Callable, Mapping
from urllib.parse import urlsplit

import yaml

from agent.lib.root import resolve_project_root

PASS = "pass"
SKIP = "skip"
ERROR = "error"

MAX_DEPTH = 5
DEFAULT_TIMEOUT_S = 30
MAX_TIMEOUT_S = 300
SLOW_KINDS = ("script", "http_status")
MIN_SLOW_INTERVAL = timedelta(minutes=5)

POLICY_PATH = Path("agent/runtime/schedule-checks.yaml")
DEFAULT_SCRIPT_PATHS = ("agent/runtime/tracks/{track}/schedule/checks/",)
DEFAULT_MAX_RUNNING = 4


class CheckError(ValueError):
    """A check, one of its options or the box policy is malformed."""


class PolicyError(CheckError):
    """agent/runtime/schedule-checks.yaml cannot be read as a policy."""


@dataclass(frozen=True)
class Check:
    """One parsed check. `parts` is filled for all, any and not only."""

    kind: str
    params: Mapping[str, Any] = field(default_factory=dict)
    parts: tuple["Check", ...] = ()

    def kinds(self) -> set[str]:
        """Every kind used in this check, itself included."""
        found = {self.kind}
        for part in self.parts:
            found |= part.kinds()
        return found


@dataclass(frozen=True)
class Result:
    """What a check decided: pass, skip or error.

    `parts` holds the results of the parts that were evaluated, in the
    order they were tried.
    """

    status: str
    reason: str = ""
    matched: Any = None
    parts: tuple["Result", ...] = ()
    cursor: Mapping[str, Any] | None = None  # new_files: what to store on send

    def __post_init__(self) -> None:
        if self.status not in (PASS, SKIP, ERROR):
            raise ValueError(f"unknown result status {self.status!r}")


# ---------------------------------------------------------------------------
# parse
# ---------------------------------------------------------------------------

def _text(kind: str, name: str, value: Any) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CheckError(f"`{kind}` needs `{name}` to be a non-empty string.")
    return value


def _min_age(kind: str, name: str, value: Any) -> int:
    if type(value) is not int or value < 0:
        raise CheckError(
            f"`{kind}` needs `{name}` to be a whole number of seconds, 0 or more."
        )
    return value


def _url(kind: str, name: str, value: Any) -> str:
    url = _text(kind, name, value)
    if any(c.isspace() or ord(c) < 32 for c in url):
        raise CheckError(f"`{kind}` has a URL with a space or control character in it.")
    try:
        parts = urlsplit(url)
        parts.port  # raises on a port that is not a number in range
    except ValueError as e:
        raise CheckError(f"`{kind}` has a URL that cannot be read: {e}.") from e
    if "@" in parts.netloc:
        raise CheckError(
            f"`{kind}` refuses a URL with a user name or password in it."
        )
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise CheckError(f"`{kind}` needs an http or https URL with a host.")
    return url


def _expect(kind: str, name: str, value: Any) -> tuple[str, ...]:
    problem = (
        f"`{kind}` needs `expect` to be a list of codes (200), classes (2xx) "
        "and the word none"
    )
    if not isinstance(value, list) or not value:
        raise CheckError(f"{problem}.")
    out = []
    for item in value:
        text = str(item) if type(item) in (int, str) else ""
        if not re.fullmatch(r"[1-5][0-9][0-9]|[1-5]xx|none", text):
            raise CheckError(f"{problem}; {item!r} is none of these.")
        out.append(text)
    return tuple(out)


def _duration(kind: str, name: str, value: Any) -> str:
    text = _text(kind, name, value).strip()
    if not re.fullmatch(r"0*[1-9][0-9]*[dhm]", text):
        raise CheckError(
            f"`{kind}` needs `{name}` as Nd, Nh or Nm with N above 0, not {value!r}."
        )
    return text


def _track(kind: str, name: str, value: Any) -> str:
    text = _text(kind, name, value)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", text):
        raise CheckError(f"`{kind}` needs `{name}` to be a track name, not {value!r}.")
    return text


def _args(kind: str, name: str, value: Any) -> tuple[str, ...]:
    if not isinstance(value, list) or any(
        type(v) not in (str, int, float) for v in value
    ):
        raise CheckError(f"`{kind}` needs `{name}` to be a list of strings.")
    return tuple(str(v) for v in value)


def _skip_code(kind: str, name: str, value: Any) -> int:
    if type(value) is not int or not 1 <= value <= 255:
        raise CheckError(f"`{kind}` needs `{name}` to be an exit code from 1 to 255.")
    return value


_Reader = Callable[[str, str, Any], Any]
_REQUIRED = object()

# kind -> parameters in order (the first is the short form):
# name -> (reader, default)
_LEAVES: dict[str, dict[str, tuple[_Reader, Any]]] = {
    "path_exists": {"path": (_text, _REQUIRED), "min_age_s": (_min_age, 0)},
    "path_exists_glob": {"pattern": (_text, _REQUIRED), "min_age_s": (_min_age, 0)},
    "new_files": {"pattern": (_text, _REQUIRED), "min_age_s": (_min_age, 0)},
    "http_status": {"url": (_url, _REQUIRED), "expect": (_expect, ("2xx",))},
    "no_report_within": {"within": (_duration, _REQUIRED), "track": (_track, None)},
    "script": {
        "path": (_text, _REQUIRED),
        "args": (_args, ()),
        "skip_on_exit_code": (_skip_code, None),
    },
}

_COMBINERS = ("all", "any", "not")
KINDS = tuple(_LEAVES) + _COMBINERS


def parse(raw: Any) -> Check:
    """Read a check from its YAML value, or raise CheckError."""
    return _parse(raw, 1)


def _parse(raw: Any, depth: int) -> Check:
    if depth > MAX_DEPTH:
        raise CheckError(f"A check nests more than {MAX_DEPTH} levels deep.")
    if not isinstance(raw, dict):
        raise CheckError(f"A check must be a mapping with one key, its kind, not {raw!r}.")
    if len(raw) != 1:
        keys = ", ".join(f"`{k}`" for k in raw) or "none"
        raise CheckError(f"A check must have exactly one key, and this one has: {keys}.")
    ((kind, value),) = raw.items()
    if kind not in KINDS:
        raise CheckError(f"Unknown check kind `{kind}`; the kinds are {', '.join(KINDS)}.")

    if kind == "not":
        return Check(kind, parts=(_parse(value, depth + 1),))
    if kind in _COMBINERS:
        if not isinstance(value, list) or not value:
            raise CheckError(f"`{kind}` needs a list of at least one check.")
        return Check(kind, parts=tuple(_parse(v, depth + 1) for v in value))

    spec = _LEAVES[kind]
    main = next(iter(spec))
    given = value if isinstance(value, dict) else {main: value}
    for name in given:
        if name not in spec:
            raise CheckError(f"`{kind}` has an unknown parameter `{name}`.")
    params = {}
    for name, (reader, default) in spec.items():
        if name in given:
            params[name] = reader(kind, name, given[name])
        elif default is _REQUIRED:
            raise CheckError(f"`{kind}` needs the parameter `{name}`.")
        else:
            params[name] = default
    return Check(kind, params)


# ---------------------------------------------------------------------------
# describe
# ---------------------------------------------------------------------------

_LEAD = "Waiting for "


def describe(check: Check, *, recipient: str | None = None) -> str:
    """The sentence that shows a check (design section 10).

    `recipient` is the schedule's recipient: the track a
    `no_report_within` without its own `track` watches.
    """
    return _describe(check, recipient, in_group=False)


def _expected(expect: tuple[str, ...]) -> str:
    codes = [e for e in expect if e != "none"]
    options = []
    if codes:
        joined = codes[0] if len(codes) == 1 else (
            ", ".join(codes[:-1]) + " or " + codes[-1]
        )
        options.append(f"answer {joined}")
    if "none" in expect:
        options.append("give no answer")
    return " or ".join(options)


def _describe(check: Check, recipient: str | None, *, in_group: bool) -> str:
    p = check.params

    def part(child: Check, grouped: bool) -> str:
        return _describe(child, recipient, in_group=grouped).removeprefix(_LEAD)

    if check.kind == "not":
        return f"Waiting until this stops: {part(check.parts[0], in_group)}"
    if check.kind in ("all", "any"):
        body = "; ".join(part(c, True) for c in check.parts)
        sentence = f"{_LEAD}{check.kind} of: {body}"
        if not in_group:
            return sentence
        # A group inside a group is bracketed, so it is clear where it ends.
        return f"({sentence.removeprefix(_LEAD)})"
    if check.kind == "script":
        return f"Custom script: {p['path']}"
    if check.kind == "http_status":
        return f"{_LEAD}{p['url']} to {_expected(p['expect'])}"
    if check.kind == "no_report_within":
        track = p["track"] or recipient or "the recipient"
        return f"{_LEAD}{track} to go {p['within']} without a report"

    if check.kind == "path_exists":
        sentence = f"{_LEAD}{p['path']}"
    elif check.kind == "path_exists_glob":
        sentence = f"{_LEAD}a path matching {p['pattern']}"
    else:
        sentence = f"{_LEAD}new files matching {p['pattern']}"
    if p["min_age_s"]:
        sentence += f", unchanged for {p['min_age_s']} s"
    return sentence


# ---------------------------------------------------------------------------
# evaluate
# ---------------------------------------------------------------------------

Evaluator = Callable[[Check, Any], Result]

EVALUATORS: dict[str, Evaluator] = {}


def register(kind: str, evaluator: Evaluator) -> None:
    """Make `evaluator(check, context)` the answer for checks of `kind`."""
    if kind not in _LEAVES:
        raise ValueError(f"no evaluator may be registered for {kind!r}")
    EVALUATORS[kind] = evaluator


def evaluate(
    check: Check, context: Any, registry: Mapping[str, Evaluator] | None = None
) -> Result:
    """Decide a check (design section 4.3).

    `all` and `any` try their parts in order and stop at the first that
    decides. An error decides wherever it is met. An evaluator that
    raises, or that returns no Result, gives an error.
    """
    registry = EVALUATORS if registry is None else registry

    if check.kind == "not":
        inner = evaluate(check.parts[0], context, registry)
        status = {PASS: SKIP, SKIP: PASS, ERROR: ERROR}[inner.status]
        return Result(status, inner.reason, parts=(inner,))

    if check.kind in ("all", "any"):
        decides = SKIP if check.kind == "all" else PASS
        done: list[Result] = []
        for child in check.parts:
            result = evaluate(child, context, registry)
            done.append(result)
            if result.status in (decides, ERROR):
                return Result(result.status, result.reason, parts=tuple(done))
        status = PASS if check.kind == "all" else SKIP
        reason = "every part passed" if status == PASS else "no part passed"
        return Result(status, reason, parts=tuple(done))

    evaluator = registry.get(check.kind)
    if evaluator is None:
        return Result(ERROR, f"no evaluator is registered for `{check.kind}`")
    try:
        result = evaluator(check, context)
    except Exception as e:  # "error: the check could not find out"
        return Result(ERROR, f"`{check.kind}` failed: {type(e).__name__}: {e}")
    if not isinstance(result, Result):
        return Result(ERROR, f"the evaluator for `{check.kind}` returned no result")
    return result


# ---------------------------------------------------------------------------
# options on the schedule file
# ---------------------------------------------------------------------------

OPTION_FIELDS = ("check_timeout_s", "fire_on", "once", "check_mode", "notify")


@dataclass(frozen=True)
class Options:
    """A schedule file's check and the five options beside it."""

    check: Check | None = None
    check_timeout_s: int = DEFAULT_TIMEOUT_S
    fire_on: str = "pass"
    once: bool = False
    check_mode: str = "enforce"
    notify: str = ""  # "originator": push and email, no message to a track


def validate_options(schedule: Mapping[str, Any]) -> Options:
    """Read `check` and its options from a schedule, or raise CheckError."""
    if "check" not in schedule:
        for name in OPTION_FIELDS:
            if name in schedule:
                raise CheckError(f"`{name}` is set on a schedule with no `check`.")
        return Options()

    check = parse(schedule["check"])

    timeout = schedule.get("check_timeout_s", DEFAULT_TIMEOUT_S)
    if type(timeout) is not int or not 1 <= timeout <= MAX_TIMEOUT_S:
        raise CheckError(
            f"`check_timeout_s` must be a whole number from 1 to {MAX_TIMEOUT_S}, "
            f"not {timeout!r}."
        )
    fire_on = schedule.get("fire_on", "pass")
    if fire_on not in ("pass", "change"):
        raise CheckError(f"`fire_on` must be pass or change, not {fire_on!r}.")
    once = schedule.get("once", False)
    if type(once) is not bool:
        raise CheckError(f"`once` must be true or false, not {once!r}.")
    mode = schedule.get("check_mode", "enforce")
    if mode not in ("enforce", "dry_run"):
        raise CheckError(f"`check_mode` must be enforce or dry_run, not {mode!r}.")

    kinds = check.kinds()
    if fire_on == "change" and "new_files" in kinds:
        raise CheckError(
            "`fire_on: change` is refused on a check that contains `new_files`, "
            "whose cursor already does that job."
        )
    slow = [k for k in SLOW_KINDS if k in kinds]
    if slow and "interval" in schedule:
        # The scheduler's own duration form; imported here because tick
        # will import this module.
        from agent.lib.tick import _parse_interval

        if _parse_interval(str(schedule["interval"])) < MIN_SLOW_INTERVAL:
            raise CheckError(
                f"A check that contains `{slow[0]}` needs a cadence of 5 minutes "
                f"or more, not `{schedule['interval']}`."
            )
    notify = schedule.get("notify", "")
    if "notify" in schedule:
        if notify != "originator":
            raise CheckError(f"`notify` must be originator, not {notify!r}.")
        if check.kind != "script":
            raise CheckError(
                "`notify` needs a `script` check, which prints the subject "
                "and the body."
            )
    return Options(check, timeout, fire_on, once, mode, notify)


# ---------------------------------------------------------------------------
# box policy
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Policy:
    """What this box allows checks to do (design section 11)."""

    script_checks: bool = True
    script_paths: tuple[str, ...] = DEFAULT_SCRIPT_PATHS
    http_checks: bool = True
    max_running: int = DEFAULT_MAX_RUNNING


def _switch(name: str, value: Any) -> bool:
    # YAML reads a bare on or off as a boolean; a quoted one is a string.
    if type(value) is bool:
        return value
    if value in ("on", "off"):
        return value == "on"
    raise PolicyError(f"`{name}` in {POLICY_PATH} must be on or off, not {value!r}.")


def load_policy(root: Path | None = None) -> Policy:
    """The box policy; the defaults when the file is absent.

    A file that cannot be read as a policy raises PolicyError instead of
    falling back to the defaults, which would turn script checks on for
    a box that tried to turn them off.
    """
    path = (root or resolve_project_root()) / POLICY_PATH
    try:
        text = path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
    except FileNotFoundError:
        return Policy()
    except (OSError, UnicodeError, yaml.YAMLError) as e:
        raise PolicyError(f"{POLICY_PATH} cannot be read: {type(e).__name__}.") from e
    if data is None:
        return Policy()
    if not isinstance(data, dict):
        raise PolicyError(f"{POLICY_PATH} must be a mapping.")

    known = ("script_checks", "script_paths", "http_checks", "max_running")
    for name in data:
        if name not in known:
            raise PolicyError(f"{POLICY_PATH} has an unknown key `{name}`.")

    values: dict[str, Any] = {}
    for name in ("script_checks", "http_checks"):
        if name in data:
            values[name] = _switch(name, data[name])
    if "script_paths" in data:
        paths = data["script_paths"]
        if not isinstance(paths, list) or any(
            not isinstance(p, str) or not p.strip() for p in paths
        ):
            raise PolicyError(f"`script_paths` in {POLICY_PATH} must be a list of folders.")
        values["script_paths"] = tuple(paths)
    if "max_running" in data:
        limit = data["max_running"]
        if type(limit) is not int or limit < 1:
            raise PolicyError(f"`max_running` in {POLICY_PATH} must be 1 or more.")
        values["max_running"] = limit
    return Policy(**values)


# Registers the evaluators: the config kinds, then `script`. At the end:
# those modules import the names above.
from agent.lib import schedule_check_kinds  # noqa: E402,F401
from agent.lib import schedule_check_script  # noqa: E402,F401
