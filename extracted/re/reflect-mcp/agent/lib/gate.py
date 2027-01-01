# @scry.bind impl.gate~9bdfc430 spec.pre-wake-llm-gate~48e30afb#FR1
"""Pre-wake LLM gate (S4) — semantic-aware downstream demote layer.

Implements spec.pre-wake-llm-gate~48e30afb in dry-run-only mode. The gate
sees a track's full briefing snapshot and decides whether the about-to-fire
wake is worth the spend. In dry-run mode (the only mode this module
currently supports), the gate's decision is logged but never enforced —
the wake fires regardless. After enough dry-run data accumulates, an
enforce mode and dispatcher veto-path will follow in a later release.

This module is intentionally self-contained — no dispatcher hook is wired
in this slice. See followup
2026-05-25T-gate-dispatcher-integration for the FR4/FR7/FR8/FR11 work.

Covers:
  FR1 — decision shape {start, reason}
  FR2 — context payload assembly
  FR3 — model selection + cost ceiling + daily-budget tracking
  FR5 — per-track config.yaml gate.enabled / model / daily_budget_usd
  FR6 — gate-log.jsonl append-only writer
  FR9 — dry-run mode (always; no enforce path in this slice)
  FR10 — fail-open on parse / timeout / budget / api error

Deferred:
  FR4 — dispatcher hook (tick.py integration)
  FR7 — heartbeat.log veto-line
  FR8 — DP dormancy counter increment on veto
  FR11 — concurrent gate calls across tracks
"""

# @scry.entry
# id: code.gate-module~9bdfc430
# kind: code
# status: draft
# weight: 0.7
# tags:
#   - "topic:pre-wake-llm-gate"
#   - "pre-wake-llm-gate"
#   - "topic:gate-module"
#   - "gate-module"
#   - "scope:runtime"
#   - "runtime"
# summary: >
#   Pre-wake LLM gate module — dry-run-only implementation of
#   spec.pre-wake-llm-gate~48e30afb covering FR1, FR2, FR3, FR5, FR6, FR9,
#   FR10. Self-contained: no dispatcher hook in this slice. The gate
#   builds a briefing snapshot, calls a haiku-class model, logs the
#   decision to gate-log.jsonl with dry_run=true, and never blocks fire.
#   Also: gate.py, gate-module, pre-wake gate, haiku gate, dry-run,
#   fail-open, gate-log.jsonl, daily budget, per-track config.
# rationale: >
#   The substrate has been dropping consumed inbox directives. The gate
#   is the semantic-aware filter that catches no-op fires before they
#   burn wake cost. Shipping dry-run first lets the originator see veto
#   candidates without altering dispatch behavior.
# applies: >
#   modifying gate behavior, debugging gate decisions, reading
#   gate-log.jsonl, tuning gate prompt, adding gate config keys
# seeded_questions:
#   - "How does the pre-wake LLM gate work?"
#   - "gate.py module"
#   - "Where is the gate-log.jsonl written?"
#   - "How is the gate prompt structured?"
# @scry.entry.end

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.lib.scry_path import resolve_heartbeat_log

try:
    import yaml  # type: ignore
except ImportError:  # pragma: no cover
    yaml = None

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants (FR3, FR9, FR10)
# ---------------------------------------------------------------------------

DEFAULT_MODEL = "claude-haiku-4-5"
DEFAULT_DAILY_BUDGET_USD = 0.50
DEFAULT_CALL_CEILING_USD = 0.01
DEFAULT_TIMEOUT_S = 5.0
# Kept at dry-run on 2026-12-25. The gate does not see a track's wake.md,
# schedule files or audit folders, and of the liveness wakes it voted to
# veto since 2026-12-18 at least 14 of 265 shipped work (security and
# billing fixes among them). A track sets "enforce" in its own config.yaml.
DEFAULT_MODE = "dry-run"

# claude-haiku-4-5 prices (as of 2026-05): 1 US dollar per million input
# tokens, 5 per million output tokens.  They price the pre-estimate, every
# call to DEFAULT_MODEL, and a call to a model the runtime's price table
# (agent/runtime/cost_aggregator/pricing.py) has no entry for.
HAIKU_USD_PER_1K_INPUT = 0.001
HAIKU_USD_PER_1K_OUTPUT = 0.005
# Anthropic's standard cache prices as multiples of the input price, used
# with the two constants above when a call reports cache tokens.
CACHE_WRITE_PRICE_FACTOR = 1.25
CACHE_READ_PRICE_FACTOR = 0.1

# The token estimate when a call path reports no counts (FR3).
CHARS_PER_TOKEN = 4
# The smallest cost one answered call can record: the log line rounds to
# six places, and an answered call must never round to 0.
MIN_ANSWERED_CALL_USD = 0.000001

# Track-classes that default OFF (G-INV-OPT-OUT-WINS substrate-load-bearing).
LOAD_BEARING_DEFAULT_OFF = {
    "main", "originator", "reflect-worker",
}

PROMPT_CONTEXT_CAP_CHARS = 20_000  # ~5k tokens at ~4 chars/token


# ---------------------------------------------------------------------------
# Data shapes (FR1)
# ---------------------------------------------------------------------------

@dataclass
class GateConfig:
    """Per-track config; reads from <track>/config.yaml gate: {...}."""
    enabled: bool
    model: str = DEFAULT_MODEL
    daily_budget_usd: float = DEFAULT_DAILY_BUDGET_USD
    mode: str = DEFAULT_MODE  # currently always 'dry-run'


@dataclass
class GateDecision:
    """FR1 decision shape. `start=True` → passthrough; `start=False` → veto.

    In dry-run mode the decision is logged but never enforced.
    """
    start: bool
    reason: str
    failure_mode: str | None = None  # populated on fail-open paths
    cost_usd: float = 0.0
    latency_ms: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    model: str = DEFAULT_MODEL
    # 'reported': cost_usd comes from the token counts the call path
    # reported. 'estimated': it reported none, and the cost comes from
    # the length of the text sent and of the reply. None: no reply came
    # back, so there is no cost.
    cost_source: str | None = None


# ---------------------------------------------------------------------------
# Config loading (FR5)
# ---------------------------------------------------------------------------

def load_gate_config(track: str, root: Path) -> GateConfig:
    """Read <track>/config.yaml gate: {} block. Absent file → defaults.

    Default `enabled` depends on track-class (G-INV-OPT-OUT-WINS).
    """
    default_enabled = track not in LOAD_BEARING_DEFAULT_OFF
    cfg_path = root / "agent" / "runtime" / "tracks" / track / "config.yaml"
    if not cfg_path.is_file() or yaml is None:
        return GateConfig(enabled=default_enabled)
    try:
        data = yaml.safe_load(cfg_path.read_text()) or {}
    except Exception as e:  # pragma: no cover
        logger.warning("[gate] failed to load %s: %s", cfg_path, e)
        return GateConfig(enabled=default_enabled)
    gate_block = data.get("gate") or {}
    return GateConfig(
        enabled=bool(gate_block.get("enabled", default_enabled)),
        model=str(gate_block.get("model", DEFAULT_MODEL)),
        daily_budget_usd=float(gate_block.get("daily_budget_usd", DEFAULT_DAILY_BUDGET_USD)),
        mode=str(gate_block.get("mode", DEFAULT_MODE)),
    )


# ---------------------------------------------------------------------------
# Briefing context (FR2)
# ---------------------------------------------------------------------------

def _read_text_safe(p: Path, limit: int = 4000) -> str:
    try:
        if not p.is_file():
            return ""
        return p.read_text(errors="replace")[:limit]
    except Exception:
        return ""


def _list_files_brief(d: Path, limit: int = 20) -> list[dict]:
    """Return [{name, size, mtime}] for *.md files in d, most-recent first."""
    if not d.is_dir():
        return []
    out = []
    try:
        for p in d.iterdir():
            if not p.is_file() or not p.name.endswith(".md"):
                continue
            try:
                st = p.stat()
                out.append({
                    "name": p.name,
                    "size": st.st_size,
                    "mtime": int(st.st_mtime),
                })
            except OSError:
                continue
    except OSError:
        return []
    out.sort(key=lambda r: r["mtime"], reverse=True)
    return out[:limit]


# The heartbeat log holds one line per track per dispatcher tick and
# grows without bound (about 70 MB on the first box). The lines of one
# track are read from the end of the file, a block at a time, and the
# read stops at this many bytes from the end whether or not n lines
# were found.
HEARTBEAT_SCAN_LIMIT_BYTES = 64 * 1024 * 1024
_HEARTBEAT_BLOCK_BYTES = 1024 * 1024


def _heartbeat_tail(root: Path, track: str, n: int = 10) -> list[str]:
    """The last *n* wake lines of *track* in the heartbeat log, in log order.

    A dispatcher skip line (third tab-separated field exactly ``skip``)
    is never returned: on a liveness fire the track's newest lines are
    all skip lines, and they say nothing the fire does not already say.

    A line is the track's when its second field is exactly the track's
    name, or when its fourth field contains
    ``agent/runtime/tracks/<track>/reports/``. A wake writes a slug in
    the second field, so its report path is what names the track.
    "Contains" so that a path written absolute matches; the track's
    name fills the whole path segment, so ``crimes`` gets no line of
    ``crimes-verifier``. A line with fewer than three fields is not
    used.

    The log path is the one the dispatcher writes
    (``resolve_heartbeat_log``). The read stops
    ``HEARTBEAT_SCAN_LIMIT_BYTES`` from the end of the log, so a track
    whose wake lines are all older than that gets fewer lines, or none.
    Never raises.
    """
    try:
        p = resolve_heartbeat_log(root)
        if not p.is_file():
            return []
        want = track.encode("utf-8")
        reports_seg = b"agent/runtime/tracks/" + want + b"/reports/"
        found: list[bytes] = []  # newest first
        with p.open("rb") as f:
            f.seek(0, os.SEEK_END)
            pos = f.tell()
            floor = max(0, pos - HEARTBEAT_SCAN_LIMIT_BYTES)
            carry = b""
            while pos > floor and len(found) < n:
                size = min(_HEARTBEAT_BLOCK_BYTES, pos - floor)
                pos -= size
                f.seek(pos)
                lines = (f.read(size) + carry).split(b"\n")
                if pos > 0:
                    # The first piece may be the tail of a line that
                    # starts in the block before this one.
                    carry = lines[0]
                    lines = lines[1:]
                else:
                    carry = b""
                for raw in reversed(lines):
                    if len(found) >= n:
                        break
                    parts = raw.rstrip(b"\r").split(b"\t")
                    if len(parts) < 3 or parts[2] == b"skip":
                        continue
                    if parts[1] == want or (
                        len(parts) >= 4 and reports_seg in parts[3]
                    ):
                        found.append(raw)
        found.reverse()
        return [b.decode("utf-8", errors="replace").rstrip("\r") for b in found]
    except Exception:
        return []


# A report file name that begins with a date: 2026-12-17T19-03-00Z-...,
# 2026-10-27T21-51Z-... and 2026-05-06-wake-... all match, and all three
# forms sort in time order as plain strings.
_REPORT_NAME_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}")


def _report_titles(root: Path, track: str, n: int = 5) -> list[str]:
    """File name and first heading of the *n* latest reports of *track*.

    Wake reports of every instance of a track are written directly in
    ``agent/runtime/tracks/<track>/reports/`` (since 2026-12-12). A
    track with no such folder gets an empty list.

    Latest means by the date at the start of the file name. A file
    whose name begins with a date (``YYYY-MM-DD``) is a dated file;
    dated files are ordered by name, compared as plain strings, latest
    first. A file whose name does not begin with a date comes after
    every dated file, ordered by modification time, newest first. A
    file's modification time is the time of its last write, not of the
    wake that wrote it: a copy of the folder, a fresh checkout or a
    restore gives every file the same one.
    """
    rep_dir = root / "agent" / "runtime" / "tracks" / track / "reports"
    if not rep_dir.is_dir():
        return []
    dated: list[Path] = []
    undated: list[tuple[float, Path]] = []
    try:
        for p in rep_dir.iterdir():
            if not p.is_file() or not p.name.endswith(".md"):
                continue
            if _REPORT_NAME_DATE.match(p.name):
                dated.append(p)
                continue
            try:
                undated.append((p.stat().st_mtime, p))
            except OSError:
                continue
    except OSError:
        return []
    dated.sort(key=lambda p: p.name, reverse=True)
    undated.sort(reverse=True)
    ordered = dated + [p for _, p in undated]
    titles: list[str] = []
    for p in ordered[:n]:
        first_heading = ""
        try:
            for line in p.read_text(errors="replace").splitlines():
                if line.startswith("# "):
                    first_heading = line[2:].strip()
                    break
        except Exception:
            first_heading = ""
        titles.append(f"{p.name} — {first_heading}")
    return titles


def build_briefing_payload(track: str, dispatch_reason: str, root: Path) -> dict:
    """Assemble the FR2 context payload. Caps at PROMPT_CONTEXT_CAP_CHARS."""
    track_dir = root / "agent" / "runtime" / "tracks" / track
    # The track-level status.yaml, the file each wake writes (instance
    # 0's): focus, plan, blocked_on, state and the last wake's summary
    # (spec.pre-wake-llm-gate FR2, note of 2026-12-17 on status.yaml).
    status_yaml_text = _read_text_safe(track_dir / "status.yaml", limit=2000)
    inbox_list = _list_files_brief(track_dir / "inbox")
    followup_active = _list_files_brief(track_dir / "followup")
    followup_blocked = _list_files_brief(track_dir / "followup" / "blocked-on-trigger")
    # Both describe the track asked about: its own heartbeat lines and
    # its own report titles (spec.pre-wake-llm-gate FR2, note of
    # 2026-12-17).
    heartbeat = _heartbeat_tail(root, track, n=10)
    report_titles = _report_titles(root, track, n=5)
    payload = {
        "track": track,
        "dispatch_reason": dispatch_reason,
        "status_yaml": status_yaml_text,
        "inbox": inbox_list,
        "followup_active": followup_active,
        "followup_blocked": followup_blocked,
        "heartbeat_tail": heartbeat,
        "report_titles": report_titles,
    }
    # Cap by truncating in reverse priority order: reports < heartbeat
    # < followup < inbox < status. Substrate signals dominate report titles.
    serialized = json.dumps(payload, ensure_ascii=False)
    while len(serialized) > PROMPT_CONTEXT_CAP_CHARS:
        if payload["report_titles"]:
            payload["report_titles"] = payload["report_titles"][:-1]
        elif payload["heartbeat_tail"]:
            payload["heartbeat_tail"] = payload["heartbeat_tail"][:-1]
        elif payload["followup_blocked"]:
            payload["followup_blocked"] = payload["followup_blocked"][:-1]
        elif payload["followup_active"]:
            payload["followup_active"] = payload["followup_active"][:-1]
        elif payload["inbox"]:
            payload["inbox"] = payload["inbox"][:-1]
        else:
            payload["status_yaml"] = payload["status_yaml"][: len(payload["status_yaml"]) // 2]
            if not payload["status_yaml"]:
                break
        serialized = json.dumps(payload, ensure_ascii=False)
    return payload


# ---------------------------------------------------------------------------
# Daily budget tracking (FR3)
# ---------------------------------------------------------------------------

def _today_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _budget_file(track: str, root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks" / track / "gate-budget.json"


def read_today_spend(track: str, root: Path) -> float:
    p = _budget_file(track, root)
    if not p.is_file():
        return 0.0
    try:
        data = json.loads(p.read_text())
    except Exception:
        return 0.0
    if data.get("date") != _today_utc():
        return 0.0
    return float(data.get("spent_usd", 0.0))


def add_today_spend(track: str, root: Path, delta_usd: float) -> float:
    p = _budget_file(track, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    cur = read_today_spend(track, root)
    new = cur + max(0.0, float(delta_usd))
    p.write_text(json.dumps({"date": _today_utc(), "spent_usd": new}))
    return new


# ---------------------------------------------------------------------------
# Audit log (FR6)
# ---------------------------------------------------------------------------

def _gate_log_path(track: str, root: Path) -> Path:
    return root / "agent" / "runtime" / "tracks" / track / "gate-log.jsonl"


def write_gate_log(
    track: str,
    root: Path,
    *,
    upstream_decision: str,
    upstream_reason: str,
    gate_decision: str,
    gate_reason: str,
    model: str,
    cost_usd: float,
    latency_ms: int,
    prompt_tokens: int,
    completion_tokens: int,
    dry_run: bool,
    failure_mode: str | None = None,
    cost_source: str | None = None,
) -> Path:
    p = _gate_log_path(track, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "track": track,
        "upstream_decision": upstream_decision,
        "upstream_reason": upstream_reason,
        "gate_decision": gate_decision,
        "gate_reason": gate_reason,
        "model": model,
        "cost_usd": round(float(cost_usd), 6),
        "latency_ms": int(latency_ms),
        "prompt_tokens": int(prompt_tokens),
        "completion_tokens": int(completion_tokens),
        "dry_run": bool(dry_run),
    }
    if failure_mode:
        entry["failure_mode"] = failure_mode
    if cost_source:
        entry["cost_source"] = cost_source
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    return p


# ---------------------------------------------------------------------------
# Model call (FR1, FR10)
# ---------------------------------------------------------------------------

_GATE_SYSTEM_PROMPT = (
    "You are the pre-wake gate for an autonomous agentic substrate. A "
    "dispatcher has decided this wake should fire. Your job: given the "
    "track's briefing snapshot, decide whether firing is genuinely useful "
    "right now, or whether this is a no-op fire that would burn wake cost "
    "with no progress.\n\n"
    "Return JSON ONLY with this exact shape:\n"
    "{\"start\": true|false, \"reason\": \"<≤200 chars>\"}\n\n"
    "Return start=true if there is any plausibly-useful work: unread "
    "inbox, active followup, recent threads worth advancing, fresh "
    "originator signal. Return start=false ONLY when the briefing makes "
    "it clearly evident the wake will be a no-op (e.g., empty inbox, no "
    "active followups, recent reports all 'no-signal'/'idle'). When in "
    "doubt, return start=true — false-positive vetoes are worse than "
    "false-negative passthroughs."
)


def _gate_prices(model: str, prompt_tokens: int = 0) -> dict[str, float]:
    """US dollars per token for one gate call to ``model``.

    Keys: input, output, cache_write, cache_read.  DEFAULT_MODEL is
    priced by this file's constants without loading anything.  Any other
    model is looked up in the runtime's price table in
    agent/runtime/wake.py; importing that module takes seconds, so only
    a track whose ``gate: model:`` names another model pays for it.  A
    model the table does not know is priced by the constants: an inexact
    price is acceptable here, a cost of 0 is not.
    """
    per_input = HAIKU_USD_PER_1K_INPUT / 1000
    constants = {
        "input": per_input,
        "output": HAIKU_USD_PER_1K_OUTPUT / 1000,
        "cache_write": per_input * CACHE_WRITE_PRICE_FACTOR,
        "cache_read": per_input * CACHE_READ_PRICE_FACTOR,
    }
    if DEFAULT_MODEL in str(model).lower():
        return constants
    try:
        from agent.runtime.wake import _get_model_pricing
        table = _get_model_pricing(str(model), prompt_tokens)
    except Exception:  # the table is a convenience, never a reason to fail
        table = None
    if not table or not table.get("input") or not table.get("output"):
        return constants
    return {
        "input": float(table["input"]),
        "output": float(table["output"]),
        # A table entry with no cache prices (a non-Anthropic model)
        # bills cache tokens as plain input.
        "cache_write": float(table.get("cache_write") or table["input"]),
        "cache_read": float(table.get("cache_read") or table["input"]),
    }


def _gate_call_cost(
    model: str, text_sent: str, reply: str, completion: object,
) -> dict:
    """What one answered gate call cost (FR3).

    Returns the four fields a decision built from a reply carries:
    cost_usd (always above 0), prompt_tokens, completion_tokens and
    cost_source.  When the call path reported token counts the cost is
    worked out from them ('reported').  When it reported none the counts
    are estimated from the length of the text sent and of the reply at
    CHARS_PER_TOKEN characters per token ('estimated').
    """
    def _count(name: str) -> int:
        value = getattr(completion, name, 0)
        if isinstance(value, bool) or not isinstance(value, int):
            return 0
        return max(0, value)

    uncached = _count("input_tokens")
    cache_write = _count("cache_write_tokens")
    cache_read = _count("cache_read_tokens")
    output = _count("output_tokens")
    if uncached + cache_write + cache_read > 0:
        source = "reported"
    else:
        source = "estimated"
        uncached = max(1, len(text_sent) // CHARS_PER_TOKEN)
        cache_write = cache_read = 0
        output = max(1, len(reply) // CHARS_PER_TOKEN)
    prompt_tokens = uncached + cache_write + cache_read
    prices = _gate_prices(model, prompt_tokens)
    cost = (
        uncached * prices["input"]
        + cache_write * prices["cache_write"]
        + cache_read * prices["cache_read"]
        + output * prices["output"]
    )
    return {
        # Rounded once, here, so gate-budget.json and the gate-log.jsonl
        # line hold the same number.
        "cost_usd": max(round(cost, 6), MIN_ANSWERED_CALL_USD),
        "prompt_tokens": prompt_tokens,
        "completion_tokens": output,
        "cost_source": source,
    }


def _call_gate_model(
    payload: dict,
    cfg: GateConfig,
    timeout_s: float = DEFAULT_TIMEOUT_S,
) -> tuple[GateDecision, str | None]:
    """Call the gate model. Returns (decision, failure_mode-or-None).

    Routes through ``agent.lib.llm.complete_with_usage()`` which selects
    the right client based on REFLECT_CREDENTIAL_SCHEME (proxy/api →
    Anthropic REST; cli/aws_bedrock → claude_agent_sdk.query()) and
    returns the token counts with the reply.

    Every decision built from a reply carries what the call cost: the
    answered ones (start, veto) and the two whose reply could not be
    used (parse-error, schema-error).  A call that raised carries a cost
    of 0: no reply came back.
    """
    user_msg = (
        f"<briefing track=\"{payload['track']}\" "
        f"dispatch_reason=\"{payload['dispatch_reason']}\">\n"
        + json.dumps(payload, ensure_ascii=False, indent=2)
        + "\n</briefing>\n\nShould this wake fire? Return JSON only."
    )

    pre_estimate_input_tokens = max(1, len(user_msg) // 4)
    pre_estimate_usd = (
        pre_estimate_input_tokens / 1000 * HAIKU_USD_PER_1K_INPUT
        + 200 / 1000 * HAIKU_USD_PER_1K_OUTPUT
    )
    if pre_estimate_usd > DEFAULT_CALL_CEILING_USD:
        return (
            GateDecision(
                start=True,
                reason=f"pre-estimate {pre_estimate_usd:.4f}>$0.01 (fail-open)",
                failure_mode="cost-ceiling-pre",
                model=cfg.model,
            ),
            "cost-ceiling-pre",
        )

    start = time.monotonic()
    try:
        from agent.lib.llm import complete_with_usage
        completion = complete_with_usage(
            user_msg,
            model=cfg.model,
            max_tokens=200,
            timeout_s=timeout_s,
            system=_GATE_SYSTEM_PROMPT,
        )
        latency_ms = int((time.monotonic() - start) * 1000)
        reply = str(getattr(completion, "text", completion))
        costed = _gate_call_cost(
            cfg.model, _GATE_SYSTEM_PROMPT + user_msg, reply, completion,
        )
        raw = reply.strip()
        if raw.startswith("```"):
            raw = re.sub(r"^```(?:json)?\n?", "", raw)
            raw = re.sub(r"\n?```$", "", raw)
        try:
            parsed, _ = json.JSONDecoder().raw_decode(raw)
        except Exception:
            return (
                GateDecision(
                    start=True,
                    reason="json-parse-failure (fail-open)",
                    failure_mode="parse-error",
                    latency_ms=latency_ms,
                    model=cfg.model,
                    **costed,
                ),
                "parse-error",
            )

        if "start" not in parsed:
            return (
                GateDecision(
                    start=True,
                    reason="schema-missing-start (fail-open)",
                    failure_mode="schema-error",
                    latency_ms=latency_ms,
                    model=cfg.model,
                    **costed,
                ),
                "schema-error",
            )

        return (
            GateDecision(
                start=bool(parsed.get("start", True)),
                reason=str(parsed.get("reason", ""))[:200],
                latency_ms=latency_ms,
                model=cfg.model,
                **costed,
            ),
            None,
        )
    except ImportError:
        return (
            GateDecision(
                start=True,
                reason="anthropic-sdk-missing (fail-open)",
                failure_mode="import-error",
                model=cfg.model,
            ),
            "import-error",
        )
    except Exception as e:
        latency_ms = int((time.monotonic() - start) * 1000)
        msg = str(e).lower()
        if "timeout" in msg or latency_ms >= int(timeout_s * 1000) - 50:
            fm = "timeout"
        elif "429" in msg or "rate_limit" in msg or "rate limit" in msg:
            fm = "api-rate-limit"
        elif (
            "could not resolve authentication" in msg
            or "401" in msg
            or "invalid api key" in msg
            or "invalid x-api-key" in msg
            or "authentication_error" in msg
        ):
            fm = "api-auth"
        else:
            fm = "api-error"
        return (
            GateDecision(
                start=True,
                reason=f"{fm}: {str(e)[:120]} (fail-open)",
                failure_mode=fm,
                latency_ms=latency_ms,
                model=cfg.model,
            ),
            fm,
        )


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------

def gate_decide(
    track: str,
    *,
    upstream_reason: str,
    root: Path,
    dry_run: bool = True,
) -> GateDecision:
    """Run the gate for `track`. Always returns a decision; never raises.

    In dry-run mode (the default and only currently-shipping mode) the
    caller MUST ignore the decision and fire the wake regardless. The
    decision is recorded to gate-log.jsonl for forensic review.

    Pre-gate checks (no model call):
      - opt-out via config.yaml gate.enabled=false → passthrough, no log
      - daily budget exhausted → passthrough, log with budget-exhausted

    On any model-call failure → fail-open (start=True) with failure_mode.
    """
    cfg = load_gate_config(track, root)

    if not cfg.enabled:
        # G-INV-OPT-OUT-WINS: no call, no cost, no log.
        return GateDecision(
            start=True,
            reason="opt-out (gate.enabled=false)",
            model=cfg.model,
        )

    spent = read_today_spend(track, root)
    if spent >= cfg.daily_budget_usd:
        decision = GateDecision(
            start=True,
            reason=f"daily-budget-exhausted ({spent:.4f}>={cfg.daily_budget_usd:.4f})",
            failure_mode="budget-exhausted",
            model=cfg.model,
        )
        write_gate_log(
            track, root,
            upstream_decision="fire",
            upstream_reason=upstream_reason,
            gate_decision="fail-open",
            gate_reason=decision.reason,
            model=cfg.model,
            cost_usd=0.0,
            latency_ms=0,
            prompt_tokens=0,
            completion_tokens=0,
            dry_run=dry_run,
            failure_mode="budget-exhausted",
        )
        return decision

    payload = build_briefing_payload(track, upstream_reason, root)
    decision, failure_mode = _call_gate_model(payload, cfg)
    # Every reply the model sent has a cost above 0 (_gate_call_cost);
    # a call that raised has a cost of 0 and adds nothing.
    if decision.cost_usd > 0:
        add_today_spend(track, root, decision.cost_usd)

    if failure_mode is not None:
        gate_kind = "fail-open"
    elif decision.start:
        gate_kind = "start"
    else:
        gate_kind = "veto"

    write_gate_log(
        track, root,
        upstream_decision="fire",
        upstream_reason=upstream_reason,
        gate_decision=gate_kind,
        gate_reason=decision.reason,
        model=decision.model,
        cost_usd=decision.cost_usd,
        latency_ms=decision.latency_ms,
        prompt_tokens=decision.prompt_tokens,
        completion_tokens=decision.completion_tokens,
        dry_run=dry_run,
        failure_mode=failure_mode,
        cost_source=decision.cost_source,
    )
    return decision


# ---------------------------------------------------------------------------
# CLI smoke entrypoint
# ---------------------------------------------------------------------------

def _cli() -> int:  # pragma: no cover
    import argparse

    from agent.lib.root import resolve_project_root

    parser = argparse.ArgumentParser(description="Pre-wake LLM gate (dry-run)")
    parser.add_argument("track")
    parser.add_argument("--reason", default="manual-smoke", help="upstream reason")
    parser.add_argument("--no-call", action="store_true",
                        help="skip model call; only test briefing assembly")
    args = parser.parse_args()

    root = resolve_project_root()
    if args.no_call:
        payload = build_briefing_payload(args.track, args.reason, root)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    decision = gate_decide(args.track, upstream_reason=args.reason, root=root, dry_run=True)
    print(json.dumps(asdict(decision), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
