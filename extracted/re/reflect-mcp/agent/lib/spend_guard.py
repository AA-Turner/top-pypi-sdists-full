# @scry.entry
# id: code.spend-guard~988c2931
# kind: code
# status: active
# weight: 0.9
# tags: ["scope:all-tracks", "all-tracks", "topic:spend-guard", "spend-guard",
#        "topic:paid-api", "paid-api", "topic:credits", "credits",
#        "topic:elevenlabs", "elevenlabs", "topic:replicate", "replicate",
#        "topic:openrouter", "openrouter", "scope:lib", "lib"]
# summary: >
#   The spend guard every track calls before a paid API call or batch.
#   authorize(provider, estimate, what=...) reads the provider's caps
#   from agent/runtime/spend-caps.yaml, reads the remaining balance where
#   the provider has an API for it (ElevenLabs, OpenRouter; Replicate has
#   none), adds up what this wake has already spent with that provider
#   from the log, and either returns a Grant or raises SpendRefused. It
#   refuses when the estimate is over the cap, when earlier calls plus
#   this one are over the cap, when the estimate is over what is left,
#   and when a balance that should be readable is not (fail closed).
#   It refuses every call from a schedule's check script
#   (REFLECT_SCHEDULE_ID set, REFLECT_WAKE_ID unset).
#   Every call, allowed or refused, is one line in
#   agent/runtime/state/paid-api-calls.jsonl; settle(call_id, actual)
#   adds the real cost as a second line. A directive names its own cap
#   with a body line "Spend cap: <provider> <amount>"; that cap then
#   holds for the directive's work across wakes. Command line: reflect
#   spend check, settle, status. Also: spend_guard, authorize, settle,
#   paid_call, SpendRefused, Grant, per-wake cap, per-provider cap,
#   paid API guard, balance check, credit cap, spend log, fail closed,
#   schedule check script, REFLECT_SCHEDULE_ID, schedule_script.
# rationale: >
#   On 2026-12-17 one wake's test runs spent about 244,000 ElevenLabs
#   credits in 14 minutes with nothing to stop them. The originator
#   chose one shared guard with a per-wake cap per provider.
# applies: >
#   calling a paid API from a wake, writing a script that spends
#   ElevenLabs credits or Replicate or OpenRouter money, adding a paid
#   provider, changing a spend cap, reading the paid call log
# seeded_questions:
#   - "How do I check the spend cap before a paid API call?"
#   - "Where is the log of paid API calls?"
#   - "How does a directive raise the spend cap?"
#   - "spend guard authorize settle"
#   - "paid-api-calls.jsonl fields"
#   - "Why did the spend guard refuse my call?"
#   - "May a schedule check script make a paid call?"
# @scry.entry.end
"""Spend guard for paid API calls.

Use it before any call or batch that costs money or credits::

    from agent.lib import spend_guard

    grant = spend_guard.authorize("elevenlabs", 1200, what="narrate overview")
    ...make the call...
    spend_guard.settle(grant.call_id, 1101)   # when the real cost is known

A schedule's check script may not make a paid call: with
REFLECT_SCHEDULE_ID set and REFLECT_WAKE_ID unset, ``authorize`` refuses
(reason ``schedule_script``).  A script that calls a provider without
asking the guard is not stopped.

``authorize`` raises ``SpendRefused`` instead of returning when the call
must not be made. From a shell or a non-Python script use
``reflect spend check`` and ``reflect spend settle``.

Amounts are in the provider's own unit, named in the caps file
(ElevenLabs: credits; Replicate and OpenRouter: US dollars).

How spend is counted.  The guard sums the log lines of the current
wake for the provider: the real cost where a call was settled, the
estimate where it was not.  When any of those calls is not settled
and the provider reports a balance, the guard also takes the drop in
that balance since the wake's first allowed call and uses the larger
figure.  That drop can include other tracks' use of the same account,
so the guard can stop early; it is there because an estimate can be
wrong by a large factor (2026-12-17: about 70 retries per test run).
Settling every call with its real cost turns the balance check off.

A background model role (planner, progress, summary, query, and "llm"
for an unnamed call outside a wake) passes ``role=``.  Its calls count in
a bucket of their own per role and UTC day, against the role's cap in the
caps file's ``background_roles``, inside a wake or not.  Only that
bucket's logged calls are summed: the balance drop is not, because the
account is shared and another caller's spending would use up the role's
cap (2026-12-28: every planner call was refused on reflect chat's spend).
"""
from __future__ import annotations

import fcntl
import json
import math
import os
import re
import urllib.request
import uuid
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterator

from agent.lib.untrusted import strip_blocks
from agent.lib.roots import policy_file

CAPS_REL = "agent/runtime/spend-caps.yaml"
LOG_REL = "agent/runtime/state/paid-api-calls.jsonl"
TRACKS_REL = "agent/runtime/tracks"
USER_AGENT = "reflect-spend-guard/1.0"
BALANCE_TIMEOUT_SECONDS = 20

# A directive names its cap with a line like "Spend cap: elevenlabs 30000".
# The line starts at the left margin: at most three spaces, then any
# quote or list markers (">", "-", "*", "+").  A line indented four or
# more spaces or a tab, and a line inside a fenced block, is Markdown
# code: an example of the line, not a cap.  _cap_text() drops the
# fenced lines before CAP_LINE is applied.
CAP_LINE = re.compile(
    r"^ {0,3}(?:[>*+-]+[ \t]{0,3})*spend cap:[ \t]*([a-z0-9_-]+)[ \t]+"
    r"([0-9][0-9,_]*(?:\.[0-9]+)?)(?![0-9.])",
    re.IGNORECASE | re.MULTILINE)
_FENCE = re.compile(r"^ {0,3}(?:> ?)*(`{3,}|~{3,})")
_ID_LINE = re.compile(r"^id:[ \t]*([^\s#]+)", re.MULTILINE)

REASONS = ("schedule_script", "no_cap", "bad_estimate", "bad_directive",
           "balance_unreadable", "over_balance", "over_cap")


class SpendRefused(Exception):
    """The guard refused a paid call.  ``reason`` is one of REASONS."""

    def __init__(self, reason: str, message: str, line: dict | None = None):
        super().__init__(message)
        self.reason = reason
        self.message = message
        self.line = line or {}


class BalanceUnreadable(Exception):
    """A balance reader could not get the provider's balance."""


@dataclass
class Grant:
    """An allowed paid call.  Set ``actual`` inside ``paid_call`` to have
    the real cost logged when the block ends."""
    call_id: str
    provider: str
    unit: str
    estimate: float
    cap: float
    cap_scope: str            # "wake" or "directive"
    cap_source: str           # the caps file, or the directive file
    spent_before: float
    balance_remaining: float | None
    actual: float | None = None


# ── where things are ────────────────────────────────────────────────────


def _root(root: str | Path | None = None) -> Path:
    """The reflect project the log and caps belong to.  A wake's shell has
    REFLECT_PROJECT_ROOT set, so a script run from a worktree still
    counts against the shared checkout's log."""
    if root:
        return Path(root)
    env = os.environ.get("REFLECT_PROJECT_ROOT", "").strip()
    if env and Path(env).is_dir():
        return Path(env)
    from agent.lib.root import resolve_project_root
    return resolve_project_root()


def _identity() -> dict:
    """Who is calling.  Outside a wake the calls of one UTC day count as
    one wake, so a session at the keyboard has a cap as well."""
    track = os.environ.get("REFLECT_TRACK", "").strip() or "manual"
    try:
        instance = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")
    except ValueError:
        instance = 0
    wake = os.environ.get("REFLECT_WAKE_ID", "").strip()
    if not wake:
        wake = "manual-" + datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return {"track": track, "instance": instance, "wake": wake}


def _in_check_script() -> bool:
    """True inside a schedule's check script: the check runner sets
    REFLECT_SCHEDULE_ID in the script's environment and passes on no
    REFLECT_WAKE_ID."""
    return bool(os.environ.get("REFLECT_SCHEDULE_ID", "").strip()
                and not os.environ.get("REFLECT_WAKE_ID", "").strip())


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _num(x: float) -> float | int:
    """Whole numbers are written without a fraction; money keeps six
    decimal places."""
    x = round(float(x), 6)
    return int(x) if x == int(x) else x


def _shown(cap: float) -> float | int | None:
    """A cap as it is logged and listed; None when there is none."""
    return None if math.isinf(cap) else _num(cap)


# ── caps ────────────────────────────────────────────────────────────────


def caps_path(root: str | Path | None = None) -> Path:
    """The project's caps file, or the copy shipped with the package when
    the project has none."""
    return policy_file(Path(CAPS_REL).name, _root(root))


def load_caps(root: str | Path | None = None) -> dict[str, dict]:
    """provider -> {"unit": str, "per_wake_cap": float}.  A provider the
    file does not list has no cap, and the guard refuses it.  One listed
    with ``per_wake_cap: none`` has the cap ``math.inf``: its calls are
    logged and never refused on a cap."""
    import yaml
    path = caps_path(root)
    try:
        raw = yaml.safe_load(path.read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}
    out: dict[str, dict] = {}
    for name, cfg in (raw.get("providers") or {}).items():
        try:
            none = str(cfg["per_wake_cap"]).strip().lower() == "none"
            cap = math.inf if none else float(cfg["per_wake_cap"])
        except (KeyError, TypeError, ValueError):
            continue
        if not none and (not math.isfinite(cap) or cap < 0):
            continue
        out[str(name).lower()] = {
            "unit": str(cfg.get("unit") or "units"), "per_wake_cap": cap}
    return out


def load_role_caps(root: str | Path | None = None) -> dict[str, float] | None:
    """role -> US dollars per UTC day, from ``background_roles``.  None
    when the file has no such section (a project's own older caps file):
    role calls then count as they did before."""
    import yaml
    try:
        raw = yaml.safe_load(caps_path(root).read_text()) or {}
    except (OSError, yaml.YAMLError):
        return {}
    section = raw.get("background_roles")
    if section is None:
        return None
    out: dict[str, float] = {}
    for name, cap in (section.items() if isinstance(section, dict) else []):
        try:
            cap = float(cap)
        except (TypeError, ValueError):
            continue
        if math.isfinite(cap) and cap >= 0:
            out[str(name).lower()] = cap
    return out


# ── balances (free GET requests; none of these costs credits) ───────────


def _secret(root: Path, filename: str, env_name: str) -> str:
    try:
        key = (root / "agent" / "secrets" / filename).read_text().strip()
    except OSError:
        key = os.environ.get(env_name, "").strip()
    if not key:
        raise BalanceUnreadable(
            f"no API key: agent/secrets/{filename} is missing and "
            f"{env_name} is not set")
    return key


def _get_json(url: str, headers: dict) -> dict:
    req = urllib.request.Request(
        url, headers={"User-Agent": USER_AGENT, **headers})
    with urllib.request.urlopen(req, timeout=BALANCE_TIMEOUT_SECONDS) as r:
        return json.loads(r.read())


def _elevenlabs_remaining(root: Path) -> float:
    """Credits left this period: GET /v1/user/subscription."""
    key = _secret(root, "elevenlabs.api_key", "ELEVENLABS_API_KEY")
    d = _get_json("https://api.elevenlabs.io/v1/user/subscription",
                  {"xi-api-key": key})
    return float(d["character_limit"]) - float(d["character_count"])


def _openrouter_remaining(root: Path) -> float:
    """Dollars left on the account: GET /api/v1/credits."""
    key = _secret(root, "openrouter.api_key", "OPENROUTER_API_KEY")
    d = _get_json("https://openrouter.ai/api/v1/credits",
                  {"Authorization": f"Bearer {key}"})["data"]
    return float(d["total_credits"]) - float(d["total_usage"])


# provider -> reader of what is left.  A provider not listed here has no
# balance API (Replicate: GET /v1/account returns no balance, checked
# 2026-12-17) and only its cap applies.
BALANCE_READERS: dict[str, Callable[[Path], float]] = {
    "elevenlabs": _elevenlabs_remaining,
    "openrouter": _openrouter_remaining,
}


def read_balance(provider: str, root: str | Path | None = None) -> float | None:
    """What is left with the provider, or None when it has no balance
    API.  Raises BalanceUnreadable when it has one and the read failed."""
    reader = BALANCE_READERS.get(provider)
    if reader is None:
        return None
    try:
        left = float(reader(_root(root)))
    except BalanceUnreadable:
        raise
    except Exception as e:  # network, HTTP status, JSON shape
        raise BalanceUnreadable(f"{type(e).__name__}: {e}") from e
    if not math.isfinite(left):
        raise BalanceUnreadable("the balance read was not a number")
    return left


# ── a directive's own cap ───────────────────────────────────────────────


def _state_dir(root: Path, ident: dict) -> Path:
    d = root / TRACKS_REL / ident["track"]
    if ident["instance"] >= 1:
        d = d / ".instances" / str(ident["instance"])
    return d


def _cap_text(text: str) -> str:
    """``text`` without the lines of its fenced code blocks (``` or ~~~).
    A fence that is never closed hides everything after it, so a broken
    block leaves the default cap in force and cannot raise one."""
    out: list[str] = []
    fence: str | None = None
    for line in text.splitlines():
        m = _FENCE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)
            else:
                out.append(line)
        elif m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence):
            fence = None
    return "\n".join(out)


def _read_directive(path: Path) -> tuple[str, dict[str, float]]:
    """(directive id, {provider: cap}) from a message or followup file.
    The id is the message's frontmatter id (a followup carries the same
    one), so spend is counted together for both.  When a provider is
    named more than once, the last line wins: an answer appended to a
    followup replaces the directive's first figure.  A "Spend cap:"
    line in a code block (fenced, or indented four spaces or a tab) is
    an example and is not read."""
    # Text inside an untrusted-data block is a script's or a file
    # system's words: it names no cap and no id. Blocks go first, so a
    # fence inside one cannot hide the lines after it.
    text = strip_blocks(path.read_text())
    m = _ID_LINE.search(text)
    directive_id = m.group(1).strip("\"'") if m else path.stem
    caps: dict[str, float] = {}
    for prov, amount in CAP_LINE.findall(_cap_text(text)):
        caps[prov.lower()] = float(amount.replace(",", "").replace("_", ""))
    return directive_id, caps


def _directive_files(root: Path, ident: dict,
                     directive: str | Path | None) -> list[Path]:
    """The files to look for a cap in.  ``directive`` names one (a
    consumed message or a followup under agent/runtime/tracks/).  With
    none named, the messages this wake was started for are used."""
    tracks = (root / TRACKS_REL).resolve()
    if directive:
        p = Path(directive)
        p = p if p.is_absolute() else root / p
        try:
            p = p.resolve(strict=True)
        except OSError:
            raise SpendRefused(
                "bad_directive", f"directive file not found: {directive}")
        if tracks not in p.parents:
            raise SpendRefused(
                "bad_directive",
                f"directive file is not under {TRACKS_REL}/: {directive}")
        return [p]
    state = _state_dir(root, ident)
    try:
        import yaml
        status = yaml.safe_load((state / "status.yaml").read_text()) or {}
    except Exception:
        return []
    # Instance 0 of a track that runs several instances consumes from
    # inbox/.routing-n0/ (agent/runtime/wake.py, _sweep_inbox_to_followup),
    # so its messages are archived one directory down.
    consumed_dirs = [state / "inbox" / ".consumed"]
    if ident["instance"] == 0:
        consumed_dirs.append(state / "inbox" / ".routing-n0" / ".consumed")
    out = []
    for stem in status.get("initiating_messages") or []:
        for d in consumed_dirs:
            p = d / f"{stem}.md"
            if p.is_file():
                out.append(p)
                break
    return out


def _directive_cap(root: Path, ident: dict, provider: str,
                   directive: str | Path | None):
    """(cap, directive id, source path) or None.  When several of the
    wake's messages name a cap for the provider, the lowest is used."""
    best = None
    for p in _directive_files(root, ident, directive):
        try:
            directive_id, caps = _read_directive(p)
        except OSError:
            if directive:
                raise SpendRefused(
                    "bad_directive", f"directive file not readable: {p}")
            continue
        if provider in caps and (best is None or caps[provider] < best[0]):
            try:
                src = str(p.relative_to(root.resolve()))
            except ValueError:
                src = str(p)
            best = (caps[provider], directive_id, src)
    return best


# ── the log ─────────────────────────────────────────────────────────────


def log_path(root: str | Path | None = None) -> Path:
    return _root(root) / LOG_REL


def read_log(root: str | Path | None = None) -> list[dict]:
    """Every line of the paid call log, oldest first.  A line that is not
    JSON is skipped."""
    try:
        text = log_path(root).read_text()
    except OSError:
        return []
    out = []
    for line in text.splitlines():
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if isinstance(e, dict):
            out.append(e)
    return out


@contextmanager
def _locked_log(root: Path) -> Iterator:
    """The log, open for append and locked, so that two processes cannot
    both read the same total and both be allowed."""
    path = root / LOG_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield f
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _append(f, line: dict) -> None:
    f.write(json.dumps(line, separators=(",", ":")) + "\n")
    f.flush()


def _spent(entries: list[dict], provider: str, wake: str, scope: str,
           directive_id: str | None, remaining: float | None) -> float:
    """What has been spent with the provider inside the cap's scope: this
    wake (the default cap) or this directive across wakes (its own cap)."""
    actual = {e.get("call_id"): e.get("actual") for e in entries
              if e.get("event") == "settled" and e.get("actual") is not None}
    allowed = [e for e in entries
               if e.get("event") == "allowed" and e.get("provider") == provider]
    if scope == "directive":
        allowed = [e for e in allowed if e.get("directive") == directive_id]

    def cost(e: dict) -> float:
        return float(actual.get(e.get("call_id"), e.get("estimate") or 0))

    here = [e for e in allowed if e.get("wake") == wake]
    # Earlier wakes count only against a directive's own cap.
    earlier = (sum(cost(e) for e in allowed if e.get("wake") != wake)
               if scope == "directive" else 0.0)
    logged = sum(cost(e) for e in here)
    unsettled = any(e.get("call_id") not in actual for e in here)
    if unsettled and remaining is not None:
        first = here[0].get("balance_remaining")
        if first is not None:
            logged = max(logged, float(first) - remaining)
    return earlier + logged


# ── the guard ───────────────────────────────────────────────────────────


def authorize(provider: str, estimate: float, *, what: str,
              directive: str | Path | None = None,
              root: str | Path | None = None,
              identity: dict | None = None,
              role: str | None = None) -> Grant:
    """Allow or refuse one paid call or batch.

    provider   a name from the caps file ("elevenlabs", ...)
    estimate   the most this call can cost, in the provider's unit
    what       a few words for the log ("narrate docs/overview")
    directive  a consumed message or followup file whose "Spend cap:"
               line sets the cap; default: the wake's initiating message
    identity   {"track", "instance", "wake"} to count the call under
               instead of the caller's own wake; a long-running service
               (the dashboard) passes one whose wake names the day, so the
               cap is a cap per day
    role       a background model role: count under the role's own bucket
               and daily cap (see the module text), whoever calls

    Returns a Grant.  Raises SpendRefused when the call must not be made.
    Both outcomes are logged.
    """
    root = _root(root)
    role_caps = load_role_caps(root) if role else None
    if role and role_caps is not None:
        day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        identity = {"track": role, "instance": 0,
                    "wake": f"role-{role}-{day}"}
    else:
        role = None
    ident = ({"track": str(identity["track"]), "instance": int(identity["instance"]),
              "wake": str(identity["wake"])} if identity else _identity())
    provider = str(provider).strip().lower()
    line = {"at": _now(), "event": "refused", "call_id": uuid.uuid4().hex[:12],
            **ident, "provider": provider, "unit": None,
            "estimate": None, "actual": None, "what": str(what)}

    def refuse(reason: str, message: str, f=None) -> SpendRefused:
        line.update(event="refused", reason=reason, detail=message)
        if f is not None:
            _append(f, line)
        else:
            with _locked_log(root) as lf:
                _append(lf, line)
        return SpendRefused(reason, f"spend guard refused ({reason}): {message}",
                            dict(line))

    if _in_check_script():
        raise refuse("schedule_script",
                     "a schedule check script may not make a paid call "
                     "(REFLECT_SCHEDULE_ID is set and REFLECT_WAKE_ID is not)")

    try:
        est = float(estimate)
    except (TypeError, ValueError):
        est = float("nan")
    if not math.isfinite(est) or est <= 0:
        raise refuse("bad_estimate",
                     f"the estimate must be a number above zero, got {estimate!r}")
    line["estimate"] = _num(est)

    cfg = load_caps(root).get(provider)
    if cfg is None:
        raise refuse("no_cap", f"no cap for provider {provider!r} in "
                               f"{caps_path(root)}; add one before spending")
    unit = line["unit"] = cfg["unit"]
    cap, scope, source, directive_id = (
        cfg["per_wake_cap"], "wake", CAPS_REL, None)
    if role:
        if role not in role_caps:
            raise refuse("no_cap", f"no cap for role {role!r} under "
                                   f"background_roles in {caps_path(root)}")
        if unit != "usd":
            raise refuse("no_cap", f"role caps are in usd and {provider!r} "
                                   f"is counted in {unit}")
        cap, scope = role_caps[role], "role_day"
    try:
        named = (None if role
                 else _directive_cap(root, ident, provider, directive))
    except SpendRefused as e:
        raise refuse(e.reason, e.message)
    if named is not None:
        cap, directive_id, source = named
        scope = "directive"
    line.update(cap=_shown(cap), cap_scope=scope, cap_source=source,
                directive=directive_id)

    try:
        remaining = read_balance(provider, root)
    except BalanceUnreadable as e:
        raise refuse("balance_unreadable",
                     f"could not read the {provider} balance ({e}); the guard "
                     "refuses when a balance that should be readable is not")
    line["balance_remaining"] = None if remaining is None else _num(remaining)

    with _locked_log(root) as f:
        f.seek(0)
        entries = []
        for raw in f.read().splitlines():
            try:
                entries.append(json.loads(raw))
            except ValueError:
                pass
        spent = _spent(entries, provider, ident["wake"], scope,
                       directive_id, None if role else remaining)
        line["spent_before"] = _num(spent)
        if remaining is not None and est > remaining:
            raise refuse("over_balance",
                         f"the estimate {_num(est)} {unit} is more than the "
                         f"{_num(remaining)} {unit} left with {provider}", f)
        if spent + est > cap:
            whose = ("this directive" if scope == "directive" else "this wake")
            if role:
                raise refuse(
                    "over_cap",
                    f"the {role} role has spent {_num(spent)} {unit} with "
                    f"{provider} today; {_num(est)} more would pass its "
                    f"daily cap of {_num(cap)} {unit} (background_roles in "
                    f"{source})", f)
            raise refuse(
                "over_cap",
                f"{whose} has spent {_num(spent)} {unit} with {provider}; "
                f"{_num(est)} more would pass the cap of {_num(cap)} {unit} "
                f"(from {source}). A directive raises its cap with a line "
                f"'Spend cap: {provider} <amount>' at the left margin "
                f"(not in a code block).", f)
        line["event"] = "allowed"
        _append(f, line)
    return Grant(call_id=line["call_id"], provider=provider, unit=unit,
                 estimate=est, cap=_shown(cap), cap_scope=scope,
                 cap_source=source,
                 spent_before=spent, balance_remaining=remaining)


def settle(call_id: str, actual: float, *, note: str | None = None,
           root: str | Path | None = None) -> dict:
    """Log what an allowed call really cost.  The log is append-only, so
    this adds a line; the guard then counts the call at this figure."""
    root = _root(root)
    try:
        amount = float(actual)
    except (TypeError, ValueError):
        amount = float("nan")
    if not math.isfinite(amount) or amount < 0:
        raise ValueError(f"actual must be a number, zero or above: {actual!r}")
    with _locked_log(root) as f:
        f.seek(0)
        found = None
        for raw in f.read().splitlines():
            try:
                e = json.loads(raw)
            except ValueError:
                continue
            if e.get("call_id") == call_id and e.get("event") == "allowed":
                found = e
        if found is None:
            raise ValueError(f"no allowed call with id {call_id!r} in the log")
        line = {"at": _now(), "event": "settled", "call_id": call_id,
                **_identity(), "provider": found.get("provider"),
                "unit": found.get("unit"), "estimate": found.get("estimate"),
                "actual": _num(amount), "what": found.get("what")}
        if note:
            line["note"] = str(note)
        _append(f, line)
    return line


@contextmanager
def paid_call(provider: str, estimate: float, *, what: str,
              directive: str | Path | None = None,
              root: str | Path | None = None) -> Iterator[Grant]:
    """authorize() as a block.  Set ``grant.actual`` inside it and the
    real cost is logged when the block ends, also when it raises."""
    grant = authorize(provider, estimate, what=what, directive=directive,
                      root=root)
    try:
        yield grant
    finally:
        if grant.actual is not None:
            settle(grant.call_id, grant.actual, root=root)


def status(provider: str | None = None, *,
           directive: str | Path | None = None,
           root: str | Path | None = None) -> list[dict]:
    """For each provider in the caps file (or the one named): the cap that
    applies to this wake, what the wake has spent and what is left.  It
    reads balances and writes nothing."""
    root = _root(root)
    ident = _identity()
    entries = read_log(root)
    out = []
    for name, cfg in sorted(load_caps(root).items()):
        if provider and name != provider.strip().lower():
            continue
        cap, scope, source, directive_id = (
            cfg["per_wake_cap"], "wake", CAPS_REL, None)
        try:
            named = _directive_cap(root, ident, name, directive)
        except SpendRefused:
            named = None
        if named is not None:
            cap, directive_id, source = named
            scope = "directive"
        row = {"provider": name, "unit": cfg["unit"], "cap": _shown(cap),
               "cap_scope": scope, "cap_source": source, **ident,
               "has_balance_api": name in BALANCE_READERS,
               "balance_remaining": None, "balance_error": None}
        remaining = None
        try:
            remaining = read_balance(name, root)
        except BalanceUnreadable as e:
            row["balance_error"] = str(e)
        if remaining is not None:
            row["balance_remaining"] = _num(remaining)
        spent = _spent(entries, name, ident["wake"], scope, directive_id,
                       remaining)
        row["spent"] = _num(spent)
        row["room_under_cap"] = _shown(max(0.0, cap - spent))
        row["calls_this_wake"] = sum(
            1 for e in entries if e.get("event") == "allowed"
            and e.get("provider") == name and e.get("wake") == ident["wake"])
        out.append(row)
    return out
