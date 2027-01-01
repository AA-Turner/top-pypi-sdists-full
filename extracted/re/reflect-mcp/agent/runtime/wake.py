"""Reflection's autonomous wake entry point.

Run via `uv run reflect-wake`. Boots one wake — Claude Agent SDK loop bounded by
token/iteration caps, with reflection's identity baseline as the system prompt and
a heartbeat-shaped output contract.

Track support (Phase 1):
    Set REFLECT_TRACK env var to run as a named track (e.g. "creative", "sidequest").
    Defaults to "main". Each track has isolated state files under
    `agent/runtime/tracks/{track}/`. Shared resources (wakes/, wakes.tsv) stay
    at the runtime root and are safe to access concurrently across tracks.
"""
import asyncio
import importlib.util
import hashlib
import json
import os
import re as _re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from agent.lib.inbox_followup import (
    followup_banner as _followup_banner,
    from_main_note as _from_main_note,  # noqa: F401 (tests read it here)
    parse_frontmatter as _parse_inbox_frontmatter,
    settle_reused_names as _settle_reused_names,
    unread_sources as _unread_sources,
    write_followup as _write_followup,
)
from agent.lib.root import resolve_project_root
from agent.lib.scry_path import resolve_project_db
from agent.lib.wake_lock import (
    EXIT_LOCK_HELD as _WAKE_LOCK_HELD_EXIT,
    check_start as _check_wake_lock_start,
    mark_running_wake as _mark_running_wake,
    read_lock_pid as _read_wake_lock_pid,
    refusal_line as _wake_lock_refusal_line,
    release_own as _release_own_wake_lock,
)
from agent.lib.credentials import (
    bootstrap_reflect_credentials,
    configure_per_track_credentials,
)
from agent.lib.roots import code_root

# Credential bootstrap — loads agent/runtime/reflect.env and applies the
# REFLECT_CREDENTIAL_SCHEME selector (proxy / api / aws_bedrock). The same
# bootstrap is called from agent/lib/gate.py so the pre-wake LLM gate
# inherits the same auth setup. See agent/lib/credentials.py for details.
# Per-track base_url / api_key_env overrides are applied later in main()
# via configure_per_track_credentials(TRACK_DIR) — TRACK_DIR is not yet
# resolved at this point.
bootstrap_reflect_credentials()
_CREDENTIAL_SCHEME: str = os.environ.get("REFLECT_CREDENTIAL_SCHEME", "")

from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    CLIJSONDecodeError,
    ClaudeSDKClient,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from .addendum_watch import AddendumWatch
from .briefing import build_briefing_content
from . import wake_plugins as _wake_plugins
from .hooks import can_use_tool
from .lib.project_root import resolve_project_root as _resolve_track_project_root
from .lib.briefing_file import write_briefing as _write_briefing
from .lib.transcript_attempts import open_for_attempt as _open_transcript_for_attempt
from .lib.model_trial import apply_trial as _apply_model_trial
from .lib.session_usage import session_usage_totals as _session_usage_totals
from .lib.call_cost import (
    call_cost_delta as _call_cost_delta,
    session_call_cost_usd as _session_call_cost_usd,
)
from .lib.sleep_retry import (
    FAIL_REASON as _SLEEP_RETRY_FAIL_REASON,
    FollowUpChannel,
    SLEEP_TOOL_NAME as _SLEEP_TOOL_NAME,
    SleepWatch,
    decide_on_result as _sleep_retry_decide,
    retry_enabled as _sleep_retry_enabled,
)
from .prompt import (
    PROJECT_ROOT,
    build_system_prompt,
    build_wake_context,
    build_wake_directive,
)
from agent.lib.git_author import wire_git_shim
from agent.lib.roots import shell_instance_env
from .lib import wake_stamp as _wake_stamp
from ..lib.status import mark_running, mark_idle, mark_paused, mark_resumed, mark_unhealthy, unclean_exit_error, ledger_exit_reason


def _resolve_project_dirs(orchestrator_root: Path) -> list[str]:
    """
    Walk agent/projects/*, return the resolved abspaths of any directory
    symlinks. SDK's add_dirs checks the resolved path against its allowlist,
    not the symlink path — so the symlink itself doesn't grant access.
    Skips dead links, non-symlinks, cycles (target contains orchestrator_root).
    """
    proj_dir = orchestrator_root / "agent" / "projects"
    if not proj_dir.is_dir():
        return []
    orch_real = orchestrator_root.resolve()
    out: list[str] = []
    for entry in sorted(proj_dir.iterdir()):
        if not entry.is_symlink():
            continue
        try:
            target = entry.resolve(strict=True)
        except (FileNotFoundError, OSError):
            continue  # dead link
        if not target.is_dir():
            continue
        # Cycle guard: skip if target is or contains the orchestrator
        if target == orch_real or orch_real.is_relative_to(target):
            continue
        out.append(str(target))
    return out
from .tools import (
    budget_state,
    increment_turn,
    reflect_mcp_server,
    reset_sleep_state,
    set_budget_caps,
    sleep_state,
)
from .events import emit_event, set_runtime_root as _events_set_runtime_root
from .unpriced_model import notify_unpriced_model
from .cost_aggregator.pricing import (
    ANTHROPIC_LIST_RATES,
    LONG_CONTEXT_RATES,
    ModelRateCard,
)
from .inbox_ready import (
    is_unfinished as _inbox_is_unfinished,
    unfinished_reason as _inbox_unfinished_reason,
)
from .wake_budget import resolve_budget_caps


# Per-model API pricing (USD per token), derived from the one price table,
# ANTHROPIC_LIST_RATES in cost_aggregator/pricing.py: add a model there.
# The cost label in wakes.tsv is 'api_equivalent_usd' — wakes run through
# the OAuth proxy (Max subscription), so this is a comparison figure, not
# actual API spend. Unknown models are logged as a warning and recorded as
# blank in wakes.tsv. cache_write is the 5-minute rate.
def _per_token(card: ModelRateCard) -> "dict[str, float]":
    return {
        "input":       card.input_per_mtok / 1_000_000,
        "output":      card.output_per_mtok / 1_000_000,
        "cache_write": card.cache_creation_5m_per_mtok / 1_000_000,
        "cache_read":  card.cache_read_per_mtok / 1_000_000,
    }


_MODEL_PRICING: dict[str, dict[str, float]] = {
    model: _per_token(card) for model, card in ANTHROPIC_LIST_RATES.items()
}


# Models whose per-token price depends on prompt length. Each
# AssistantMessage usage block is one request, so the tier is per message.
_MODEL_LONG_CONTEXT_PRICING: dict[str, tuple[int, dict[str, float]]] = {
    model: (threshold, _per_token(card))
    for model, (threshold, card) in LONG_CONTEXT_RATES.items()
}


def _pricing_key(model: str) -> "str | None":
    """Resolve *model* to its _MODEL_PRICING key, or None if unknown.

    Handles cross-region Bedrock IDs
    (e.g. ``us.anthropic.claude-sonnet-4-6-v1:0``) by scanning for a known
    base name within the string, so future region-prefixed IDs are covered
    without updating a list."""
    if model in _MODEL_PRICING:
        return model
    lower = model.lower()
    # Longest key first: "openai/gpt-4o-mini-2024-07-18" is gpt-4o-mini,
    # not gpt-4o.
    for key in sorted(_MODEL_PRICING, key=len, reverse=True):
        if key in lower:
            return key
    return None


def _get_model_pricing(
    model: str, prompt_tokens: int = 0,
) -> "dict[str, float] | None":
    """Return the pricing dict for *model*, or None if unknown.

    *prompt_tokens* selects the long-context tier for models priced by
    prompt length (see _MODEL_LONG_CONTEXT_PRICING); 0 means base tier."""
    key = _pricing_key(model)
    if key is None:
        return None
    tier = _MODEL_LONG_CONTEXT_PRICING.get(key)
    if tier is not None and prompt_tokens > tier[0]:
        return tier[1]
    return _MODEL_PRICING[key]


def _cost_from_usage(usage, model: str = "claude-sonnet-5-5") -> "float | None":
    """API-equivalent USD cost from a single AssistantMessage's usage block.

    Returns None for unknown models (logged at wake-start; wakes.tsv records
    blank rather than a wrong number). Labeled 'api_equivalent_usd' because
    wakes run through the OAuth proxy (Max subscription), not API credits."""
    if usage is None:
        return 0.0
    # SDK's usage object — mostly a dict-like or attribute carrier.
    def g(key):
        if isinstance(usage, dict):
            return usage.get(key, 0) or 0
        return getattr(usage, key, 0) or 0
    inp = g("input_tokens")
    out = g("output_tokens")
    cw = g("cache_creation_input_tokens")
    cr = g("cache_read_input_tokens")
    pricing = _get_model_pricing(model, prompt_tokens=inp + cw + cr)
    if pricing is None:
        return None
    return (
        inp * pricing["input"]
        + out * pricing["output"]
        + cw * pricing.get("cache_write", 0.0)
        + cr * pricing.get("cache_read", 0.0)
    )


def _result_cost_usd(
    final_result, model: str, session_id: "str | None" = None,
) -> "float | None":
    """Cost of a wake, priced per API call with _MODEL_PRICING.

    Each API message id is priced once, by its final usage in the CLI's
    session file (the last line per id), so a call that arrives as
    several content-block records is not paid for per record, and the
    final output tokens the stream lacks are counted. This holds for
    Claude and non-Claude models alike; the CLI's own ``total_cost_usd``
    is wrong for a model it does not know (``costBasis: unknown``).
    Falls back to the final ResultMessage's aggregate ``usage`` when the
    session file is unavailable. Returns None when no token totals are
    found or the model has no price (the caller keeps its existing
    value).
    """
    sid = session_id or getattr(final_result, "session_id", None)
    per_call = _session_call_cost_usd(
        sid, lambda u: _cost_from_usage(u, model)
    )
    if per_call is not None:
        return per_call
    usage = getattr(final_result, "usage", None) if final_result else None
    if not usage:
        return None
    return _cost_from_usage(usage, model)


def _message_session_id(message) -> "str | None":
    """The CLI session id a streamed message carries, or None."""
    sid = getattr(message, "session_id", None)
    if isinstance(sid, str) and sid:
        return sid
    data = getattr(message, "data", None)
    if isinstance(data, dict) and isinstance(data.get("session_id"), str):
        return data["session_id"]
    return None


def _ctx_tokens_from_usage(usage) -> int:
    """Resident context token count from a single AssistantMessage usage block.

    Sums input + cache_creation + cache_read tokens — all three are resident
    in the active context window. Output tokens are not counted (they come after
    the window, not inside it)."""
    if usage is None:
        return 0
    def g(key):
        if isinstance(usage, dict):
            return usage.get(key, 0) or 0
        return getattr(usage, key, 0) or 0
    return (
        g("input_tokens")
        + g("cache_creation_input_tokens")
        + g("cache_read_input_tokens")
    )


# Current track — set via REFLECT_TRACK env var (e.g. by reflect-wake --track <name>
# passing it through, or by reflect-dispatch for parallel tracks). Defaults to "main"
# for backward compatibility with the existing single-track setup.
REFLECT_TRACK: str = os.environ.get("REFLECT_TRACK", "main")
# A start under a renamed track's old name runs as the new name.
if "REFLECT_TRACK" in os.environ:
    from agent.lib.track_alias import canonical as _canonical_track
    REFLECT_TRACK = _canonical_track(REFLECT_TRACK, PROJECT_ROOT / "agent" / "runtime" / "tracks")
    os.environ["REFLECT_TRACK"] = REFLECT_TRACK

# Synthetic instance number (design.synthetic-track-instances~e05399ab).
# 0 = the existing n=0 track (backward-compatible, all paths unchanged).
# n>=1 = a spawned parallel instance; its runtime state lives under
#   tracks/{track}/.instances/{n}/ (inbox, followup, wake.lock, status.yaml)
#   but reads charter files (wake.md, config.yaml) from TRACK_DIR (the parent).
REFLECT_INSTANCE: int = int(os.environ.get("REFLECT_INSTANCE", "0") or "0")

# Per-track state directory (charter root — always the parent, never an instance subdir).
TRACK_DIR = PROJECT_ROOT / "agent" / "runtime" / "tracks" / REFLECT_TRACK

# Instance state directory: n=0 → same as TRACK_DIR; n>=1 → .instances/{n}/
INSTANCE_DIR: Path = (
    TRACK_DIR
    if REFLECT_INSTANCE == 0
    else TRACK_DIR / ".instances" / str(REFLECT_INSTANCE)
)

# Per-track state files (each track's isolated read/write surface)
# Use INSTANCE_DIR for state files so parallel instances don't collide.
LAST_WAKE_TIMESTAMP = INSTANCE_DIR / "last-wake.timestamp"
NEXT_WAKE_BY = INSTANCE_DIR / "next-wake-by.timestamp"

# Per-track interrupt socket and audit log for mid-wake message injection.
# Use INSTANCE_DIR so instances have isolated interrupt channels.
INTERRUPT_SOCK = INSTANCE_DIR / "interrupt.sock"
INTERRUPT_LOG = INSTANCE_DIR / "interrupt.log"

# DR18.1 + Phase 1 (design.per-project-agent-ownership~e130546a §4.1/§4.2):
# Per-track project root. Resolution order:
#   1. REFLECT_PROJECT_ROOT env var (explicit override, e.g. dispatcher).
#   2. Walk-up from TRACK_DIR's real path — finds the project that owns
#      this track's working tree even when it's a sibling project linked
#      via agent/projects/<name>.
#   3. Fall back to PROJECT_ROOT (the orchestrator) on any failure —
#      preserves native-reflection-track behavior unchanged.
#
# This is what unblocks cross-project tracks (quietwake-worker,
# scryspec-worker, scry-worker, crimes-drafter): every path expression
# anchored to REFLECT_PROJECT_ROOT below now lands inside the right
# project, eliminating the `relative_to(PROJECT_ROOT)` ValueError that
# previously crashed wake.py on sibling-project tracks.
def _compute_reflect_project_root() -> Path:
    env_val = os.environ.get("REFLECT_PROJECT_ROOT", "").strip()
    if env_val:
        p = Path(env_val)
        if p.is_dir():
            return p.resolve()
    try:
        return _resolve_track_project_root(TRACK_DIR)
    except Exception:
        return PROJECT_ROOT


REFLECT_PROJECT_ROOT = _compute_reflect_project_root()


def _display_path(p) -> str:
    """Best-effort relative path for logging.

    Tries REFLECT_PROJECT_ROOT (the track's project) first, then the
    orchestrator PROJECT_ROOT, then falls back to the absolute path.
    Never raises — display only, must not crash the wake.
    """
    p = Path(p)
    for root in (REFLECT_PROJECT_ROOT, PROJECT_ROOT):
        try:
            return str(p.relative_to(root))
        except ValueError:
            continue
    return str(p)

# Shared across tracks (one knowledge graph, one audit ledger, one wakes archive).
# Written to the project root that owns this track's logs (DR18.1).
WAKES_DIR = REFLECT_PROJECT_ROOT / "agent" / "runtime" / "wakes"
WAKES_TSV = REFLECT_PROJECT_ROOT / "agent" / "runtime" / "wakes.tsv"
# S-BMK5 FR1: 14 columns — column 14 (index 13) is 'track' (the track name).
# Column 2 (index 1) is also 'track' and predates S-BMK5; it carries the same
# value and is kept for backward compatibility with tools that use column-2
# positions. Column 14 is the canonical per-S-BMK5 version-stamps slot.
WAKES_TSV_HEADER = "wake_id\ttrack\tstarted_at\tended_at\tslept_clean\tnum_turns\tcost_usd\tearly_break_reason\ttranscript_path\tmodel\treflect_commit\treflect_version_tag\twake_md_git_sha\ttrack\n"

# Allow model override via REFLECT_MODEL env var.
# For AWS Bedrock, use cross-region inference IDs, e.g.:
#   REFLECT_MODEL=us.anthropic.claude-opus-4-6-v1
# Do not export REFLECT_MODEL globally to change the fleet default: the
# planner (dispatch.py) also falls back to REFLECT_MODEL before its own
# Haiku default. Change DEFAULT_MODEL instead; per-track `model:` in
# config.yaml overrides both.
# The value lives in agent/lib/wake_model.py so the planner can ask which
# model a track runs on without importing this module.
from agent.lib.wake_model import DEFAULT_MODEL  # noqa: E402
MODEL: str = os.environ.get("REFLECT_MODEL", DEFAULT_MODEL)
MAX_TURNS = 500
MAX_BUDGET_USD = 10.00

# Built-in tools no wake has called: 0 calls in 2,626 wakes, per the audit
# report.wake-orientation-compaction-opinion-audit~8aa4a442 (2026-12-18).
# Their schemas cost about 7.3k tokens of every wake's first request.
# Disallowing them keeps their schemas out of the request. The originator,
# 2026-12-18: "let's turn off those tools we dont use, yes" (cut 4).
UNUSED_WAKE_TOOLS: tuple[str, ...] = (
    "AskUserQuestion",
    "ScheduleWakeup",
    "Workflow",
    "ReportFindings",
    "ListAgents",
)
# scry-corruption-recovery test marker

# --- Wake effort level (v0.4.98 / originator 2026-05-21T09:32Z) ----------
#
# Effort governs how deeply the agent deliberates per tool call — concretely,
# the ``budget_tokens`` value passed to the Claude Agent SDK's extended-
# thinking config. Tracks vary in how much they need: a deploy worker
# resyncing a YAML file needs little; an architect drafting a spec needs
# much more. v0.4.97 and earlier hardcoded ``budget_tokens=8000`` for every
# track. v0.4.98 exposes a four-level configurable.
#
# Levels are an ordered abstraction over the underlying mechanism. If a
# future bundled-claude release ships a literal ``--effort`` flag, the
# names map straight through; until then they map to thinking-token
# budgets via ``_EFFORT_BUDGET_TOKENS``.
#
# Defaults bias HIGH. Originator 2026-05-21T09:32Z: "wakes are
# underperforming today (half-shipped fixes, false 'done' callbacks). Set
# the new global default high — high / xhigh equivalent, or a
# substantially larger thinking-token budget than the current fixed 8000.
# Pick the level; bias high." `high` lands at 16000 — 2x the prior fixed
# value and well within Opus 4.7's extended-thinking range.
_EFFORT_LEVELS: tuple[str, ...] = ("low", "medium", "high", "xhigh")
_EFFORT_BUDGET_TOKENS: dict[str, int] = {
    "low": 4000,
    "medium": 8000,    # the prior fixed value — preserved as the explicit "medium" rung
    "high": 16000,
    "xhigh": 32000,
}
_DEFAULT_EFFORT: str = (
    os.environ.get("REFLECT_EFFORT", "high").strip().lower()
    if os.environ.get("REFLECT_EFFORT", "high").strip().lower() in _EFFORT_BUDGET_TOKENS
    else "high"
)


def _wake_id() -> str:
    """``<UTC second>_<track>_n<NNN>``, unique across tracks and instances.

    Built only by agent/lib/wake_id.py (design.report-back~4b66cf36,
    "Wake identity"). Use :func:`_claim_wake_id` at wake start; it also
    creates the transcript dir exclusively.
    """
    from agent.lib import wake_id as _wid

    return _wid.build(REFLECT_TRACK, REFLECT_INSTANCE, datetime.now(timezone.utc))


def _claim_wake_id(wakes_dir: Path, attempts: int = 5) -> tuple[str, Path]:
    """Build a wake id and create its transcript dir with exist_ok=False.

    The same track and instance starting twice in one second would get
    the same id; instead of merging two transcripts, wait for the next
    second and build again.
    """
    last: FileExistsError | None = None
    for _ in range(attempts):
        wid = _wake_id()
        tdir = wakes_dir / REFLECT_TRACK / wid
        tdir.parent.mkdir(parents=True, exist_ok=True)
        try:
            tdir.mkdir(exist_ok=False)
            return wid, tdir
        except FileExistsError as exc:
            last = exc
            time.sleep(1.05 - (time.time() % 1.0))
    raise RuntimeError(f"could not claim a unique wake id: {last}")


# ---------------------------------------------------------------------------
# Scry WAL pre-flight cleanup
# ---------------------------------------------------------------------------

def _clear_stale_pause_requested(track_dir: Path, track_label: str = "") -> bool:
    """Defensively unlink any ``pause.requested`` left in *track_dir*.

    `pause.requested` is a one-shot in-wake signal scoped to the wake that
    was running when it was authored. A new wake is a new context and must
    not inherit a pause request from a dead wake. This helper is called at
    wake-start and (belt-and-suspenders) at wake-end so a stale flag never
    re-pauses the next wake.

    Bug fixed here (2026-05-21): prior to this clear, a wake that paused
    (writing the flag) and then ended for any reason — clean exit, stop,
    signal, crash — left ``pause.requested`` on disk. Every subsequent
    wake started, hit the in-loop pause checkpoint, observed the stale
    flag, and immediately re-paused. customer-instance-worker froze for
    10 hours this way (2026-05-20T19:06 → 2026-05-21T05:21).

    Returns True iff a stale flag was removed (for traceability + tests).
    """
    pause_file = track_dir / "pause.requested"
    if not pause_file.exists():
        return False
    try:
        pause_file.unlink()
        print(
            f"⚠️  stale pause.requested cleared at wake start{track_label}",
            file=sys.stderr,
        )
        return True
    except FileNotFoundError:
        return False
    except Exception as _pue:
        print(
            f"⚠️  failed to clear stale pause.requested (non-fatal): {_pue}",
            file=sys.stderr,
        )
        return False


def _cleanup_scry_wal() -> None:
    """Delete 0-byte WAL/SHM sidecars, but only when nothing has them open.

    A 0-byte WAL is normal while a scry daemon runs (it checkpoints with
    TRUNCATE). Unlinking it, or the SHM, under open connections splits
    the database across two sidecar files and corrupts it; see
    ``scry_recovery.remove_unheld_empty_sidecars``. So the delete is
    skipped while daemon.lock is held or any process holds the files.
    Silent when there is nothing to do; logs to stderr otherwise.
    """
    db_path = resolve_project_db(PROJECT_ROOT)
    if not db_path.exists():
        return
    from agent.lib.scry_recovery import remove_unheld_empty_sidecars

    for name, action, detail in remove_unheld_empty_sidecars(db_path):
        print(
            f"scry WAL cleanup: {action} 0-byte {name} before wake ({detail})",
            file=sys.stderr,
        )


# ---------------------------------------------------------------------------
# Scry DB auto-restore on corruption
# ---------------------------------------------------------------------------

# Substrate-side mirror of scry-mcp v0.18.1's classification fragments
# (agent/projects/scry/src/scry/tools/scry_db_health.py). The lock-vs-
# corruption split is load-bearing — see
# `report.scry-corruption-diagnostic-prevention~876104b1` for why
# treating SQLITE_BUSY / "disk I/O error" as corruption triggers the
# Group-C auto-snapshot-and-restore cascade on every contended read.
_SCRY_TRANSIENT_FRAGMENTS = (
    "database is locked",
    "disk i/o error",
    # NOTE: "vtable constructor failed" was here through v0.5.6, routing
    # all vtable errors to 'locked' (retry-next-wake) to prevent the
    # 2026-05-21 false-positive cascade where a mid-write FTS table was
    # quarantined. It has been removed so that persistently broken FTS
    # tables are classified as 'fts_broken' and trigger an in-place
    # rebuild instead of being left broken forever. The transient case
    # is now handled by the retry loop in scry_db_status/_scry_db_status.
)
_SCRY_HARD_CORRUPTION_FRAGMENTS = (
    "file is not a database",
    "database disk image is malformed",
    "not a database",
    "malformed",
)


def _classify_scry_open_error(exc: Exception) -> str:
    """Classify a sqlite OperationalError as 'locked', 'fts_broken', or 'corrupt'.

    Hard-corruption fragments are checked first so that an error
    containing both a hard-corruption token and the vtable token (e.g.
    a genuinely malformed FTS shadow table) is classified as 'corrupt',
    not 'fts_broken'. Unknown errors fall through to 'corrupt'. Mirrors
    scry_recovery._classify_error; kept local so wake.py can run without
    importing the lib at module load time.
    """
    msg = str(exc).lower()
    if any(f in msg for f in _SCRY_HARD_CORRUPTION_FRAGMENTS):
        return "corrupt"
    if any(f in msg for f in _SCRY_TRANSIENT_FRAGMENTS):
        return "locked"
    if any(f in msg for f in (
        "vtable constructor failed",
        "invalid fts5 file format",
    )):
        return "fts_broken"
    return "corrupt"


def _scry_db_status(db_path: Path) -> str:
    """Delegate to the shared ``scry_recovery.scry_db_status`` probe.

    Wraps the lib-layer probe so wake.py uses the same classification
    logic as doctor.py. Returns one of 'ok' | 'locked' | 'fts_broken'
    | 'corrupt'; legacy callers that only expected 'ok'/'locked'/
    'corrupt' must handle 'fts_broken' explicitly (treat as a signal
    to try in-place FTS repair before quarantine).
    """
    from agent.lib.scry_recovery import scry_db_status as _shared_status
    return _shared_status(db_path)


def _scry_db_is_healthy(db_path: Path) -> bool:
    """Backwards-compatible boolean wrapper for ``_scry_db_status``.

    Returns True for 'ok' AND 'locked' — a locked DB is healthy but
    contended, and substrate code that treats it as unhealthy is the
    Group-C cascade. Kept for any callers that still want a bool;
    new code should call ``_scry_db_status`` directly to act on the
    lock-vs-corrupt split.
    """
    return _scry_db_status(db_path) != "corrupt"


def _auto_restore_scry_if_corrupt() -> None:
    """If the live scry DB is corrupt, replace it from the best backup.

    Runs at wake start, before ``_cleanup_scry_wal()``. Idempotent and
    fail-soft: any unexpected error is logged but never raised — the
    wake should still proceed even if recovery cannot complete (the
    agent can still run, just without scry).

    Hardens the recovery flow asked for by the originator: rather than
    leaving a broken live DB until a human notices, swap in the best
    integrity-ok backup automatically. The corrupt file is preserved
    under ``project.db.corrupt-auto-<iso>`` for forensics. The swap
    itself is ``agent.lib.scry_recovery.restore_from_backup``, shared
    with the doctor; it never replaces the file under a live daemon
    or open connection.
    """
    db_path = resolve_project_db(PROJECT_ROOT)
    if not db_path.exists():
        return
    status = _scry_db_status(db_path)
    if status == "ok":
        return
    if status == "locked":
        # Group-C cascade prevention (v0.4.98) — a locked DB is
        # healthy-but-contended, not corrupt. Quarantining it on every
        # busy read produced the auto-snapshot-and-restore loop fixed
        # in `report.scry-corruption-diagnostic-prevention~876104b1`.
        print(
            "⚠️  scry auto-restore: live DB is locked (busy), not "
            "corrupt — leaving alone, will retry next wake",
            file=sys.stderr,
        )
        return
    if status == "fts_broken":
        # FTS vtable errors persisted across all retries — the FTS
        # tables are genuinely broken. Attempt in-place rebuild before
        # falling through to quarantine (which would lose the main-table
        # data unnecessarily).
        print(
            "⚠️  scry auto-restore: FTS tables broken — attempting "
            "in-place rebuild",
            file=sys.stderr,
        )
        from agent.lib.scry_recovery import repair_fts_tables as _repair
        if _repair(db_path):
            print(
                "⚠️  scry auto-restore: FTS in-place rebuild succeeded",
                file=sys.stderr,
            )
            return
        print(
            "⚠️  scry auto-restore: FTS in-place rebuild failed — "
            "falling through to quarantine+restore",
            file=sys.stderr,
        )
        # Fall through to the quarantine+restore path.
    # status == "corrupt" (or fts_broken with repair failed). The shared
    # routine skips when a scry daemon holds daemon.lock or any process
    # has the DB or its sidecars open, serializes on restore.lock, and
    # installs atomically. It logs its own outcome to stderr.
    from agent.lib.scry_recovery import restore_from_backup as _restore
    _restore(db_path)


# ---------------------------------------------------------------------------
# Cadence floor — enforces "wake fast when actionable work exists"
# ---------------------------------------------------------------------------

def _count_unread_inbox() -> int:
    """Count unread .md files in THIS track's inbox/ (not in .consumed/).

    Bug fix (v0.5.4): previously read ``tracks/main/inbox/`` plus
    ``agent/inbox/`` regardless of which track was running. That caused
    main's inbox backlog to clamp every other track's cadence to
    immediate (reported by crimes-worker 2026-05-21T11:43Z — sleep-tool
    fix v0.4.99 wrote the timestamp correctly but cadence-floor
    immediately re-clamped it, producing the doom loop).

    Semantic of the cadence-floor check is "does THIS track have
    actionable inbox work?" — so only THIS track's inbox counts. Each
    track has its own ``tracks/{TRACK}/inbox/`` per P9.
    """
    track_inbox = INSTANCE_DIR / "inbox"
    if not track_inbox.is_dir():
        return 0
    # Unfinished files (empty, or a frontmatter block still open) are not
    # actionable work: code.inbox-ready~0ddd71d9.
    count = sum(
        1 for p in track_inbox.iterdir()
        if p.suffix == ".md" and p.is_file() and not _inbox_is_unfinished(p)
    )
    # For n=0 on multi-instance tracks, messages are staged in
    # inbox/.routing-n0/ (v0.9.58+ between-pass fix). Count those too.
    if REFLECT_INSTANCE == 0:
        routing_n0_dir = track_inbox / ".routing-n0"
        if routing_n0_dir.is_dir():
            count += sum(
                1 for p in routing_n0_dir.iterdir()
                if p.suffix == ".md" and p.is_file()
                and not _inbox_is_unfinished(p)
            )
    return count


def _count_open_threads_in_latest_report() -> int:
    """Count non-empty bullet lines under 'What's still open' in THIS track's latest report.

    Bug fix (v0.5.4): previously scanned ``agent/reports/`` globally and
    picked the lex-greatest filename — i.e. whichever track most
    recently wrote a report. That meant another track's open threads
    pinned this track's cadence floor. Now filters to reports for this
    track by filename pattern ``*-wake-{TRACK}*.md``.

    Scans the track's latest report, finds the '## What's still open' or
    '## Open' heading, counts non-empty bullet lines (- ...) until next
    heading or EOF. Returns 0 on any parse failure or if the track has
    no reports yet.
    """
    reports_dir = INSTANCE_DIR / "reports"
    if not reports_dir.is_dir():
        return 0
    track_marker = f"-wake-{REFLECT_TRACK}"
    reports = sorted(
        (
            p for p in reports_dir.iterdir()
            if p.suffix == ".md" and p.is_file() and track_marker in p.name
        ),
        key=lambda p: p.name,
    )
    if not reports:
        return 0
    latest = reports[-1]
    try:
        lines = latest.read_text().splitlines()
    except Exception:
        return 0

    in_section = False
    count = 0
    for line in lines:
        if line.startswith("## ") or line.startswith("# "):
            # Enter/exit section
            heading_lower = line.lower()
            if any(kw in heading_lower for kw in ("still open", "open items", "open threads", "what's open")):
                in_section = True
            elif in_section:
                # Hit a new heading — stop
                break
        elif in_section and line.strip().startswith("-") and line.strip() != "-":
            # Non-empty bullet
            bullet_content = line.strip().lstrip("-").strip()
            if bullet_content:
                count += 1
    return count


def _scan_transcript_for_auth_failure(transcript_path: "Path | None") -> bool:
    """Return True when the transcript contains an authentication_failed error.

    Scans the wake's JSONL transcript for the token ``authentication_failed``
    appearing in any message text — this is how the Claude Agent SDK surfaces
    an expired or missing ``claude auth`` login.  Also accepts the simpler
    ``"Not logged in"`` phrase that accompanies the same error.

    Returns False on any I/O or parse failure (fail-open: don't misclassify
    ordinary errors as auth failures).
    """
    if transcript_path is None or not transcript_path.exists():
        return False
    try:
        content = transcript_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return False
    # Fast string search before line-by-line JSON parse — avoids parsing
    # large transcripts when the token is absent (the common case).
    if "authentication_failed" not in content and "Not logged in" not in content:
        return False
    # Confirm by scanning each JSON line to avoid false positives from
    # comments or coincidental substrings.
    import json as _json
    for raw_line in content.splitlines():
        raw_line = raw_line.strip()
        if not raw_line:
            continue
        try:
            msg = _json.loads(raw_line)
        except Exception:
            continue
        # Check AssistantMessage text blocks
        data = msg.get("data") if isinstance(msg, dict) else None
        if not isinstance(data, dict):
            continue
        content_blocks = data.get("content") or []
        for block in content_blocks:
            if not isinstance(block, dict):
                continue
            text = block.get("text") or block.get("thinking") or ""
            if "authentication_failed" in text or "Not logged in" in text:
                return True
        # Also check ResultMessage terminal_reason
        if data.get("terminal_reason") == "api_error":
            # Cross-check: cost must be 0 (pure-auth failure, no tokens spent)
            cost = data.get("total_cost_usd")
            if cost is not None and float(cost) == 0.0:
                return True
    return False


def _send_auth_failed_alert(track: str, state: dict, root: "Path") -> bool:
    """Write one alert to the originator's inbox for a new auth_failed spell.

    Idempotent: does nothing (returns False) when ``state["alert_sent_at"]``
    is already set, meaning an earlier wake already sent the alert.
    Returns True when the alert was written successfully.
    """
    if state.get("alert_sent_at"):
        return False  # already alerted for this spell

    from agent.cli.ops.track import send_to_track as _send  # noqa: PLC0415

    first_failed = state.get("first_failed_at", "unknown")
    count = state.get("consecutive_count", 1)
    subject = f"Blocked: {track} wakes held, Claude login failed ({count}x)"
    summary = (
        f"Track {track} has failed Claude login {count} time(s) in a row "
        f"since {first_failed}, so its scheduled wakes are held. Run "
        f"`claude auth login` on the host, then `reflect wake start {track}`."
    )
    body = (
        f"# Login failure: {track}\n\n"
        f"Track `{track}` failed with `authentication_failed` at "
        f"{first_failed} and has now failed {count} time(s) in a row. "
        f"Scheduled wakes are held back; a retry will fire in ~1 hour.\n\n"
        f"**Likely causes:**\n"
        f"- Logged out from the Claude CLI (`claude auth status` will confirm).\n"
        f"- Login expired.\n"
        f"- The scheduler cannot read the login credential.\n\n"
        f"**To fix:** run `claude auth login` on the host, then\n"
        f"`reflect wake start {track}` to resume immediately.\n\n"
        f"This message is sent once per spell. No further notifications "
        f"until the condition clears.\n"
    )
    try:
        result = _send(
            name="originator",
            message=body,
            tracks_dir=root / "agent" / "runtime" / "tracks",
            sender=track,
            kind="report",
            subject=subject,
            summary=summary,
            # Only a person can log the Claude CLI in again.
            waiting_on=["originator"],
        )
    except Exception as _ae:
        print(
            f"WARNING: auth-failed alert send failed (non-fatal): {_ae}",
            file=sys.stderr,
        )
        return False
    if not (isinstance(result, dict) and result.get("ok")):
        print(
            f"WARNING: auth-failed alert send refused (non-fatal): {result}",
            file=sys.stderr,
        )
        return False
    return True


def _apply_cadence_floor() -> None:
    """Clamp next-wake-by to immediate if actionable work exists and agent scheduled longer.

    "Actionable" means: unread inbox messages. Scry rows with
    status='draft' are NOT counted (removed 2026-12-18, architect request
    633bcd1f): stale rows under a track's folder moved every timed sleep
    to now, the count was per track rather than per instance, and work
    that is owed is held by an open followup, which
    _apply_backlog_override handles. The floor does not open scry's
    database. Open-threads in the latest report are NOT counted here —
    they are unreliable as an actionability signal because blocked-on-
    originator items naturally appear as bullets in "What's still open"
    without being actionable. Active followups are handled by
    _apply_backlog_override separately.

    Logs a warning to stderr when it overrides the agent's choice so the
    originator can see the override in /tmp/reflect-tick-*.log and the agent
    reads its own log tail on next wake.

    Preserves agent agency: does nothing if no actionable work exists.
    """
    # NEXT_WAKE_BY is unlinked at wake start. If it still doesn't exist
    # here, the agent called sleep(0) (explicit pause) or exhausted
    # budget. Both mean "pause until external signal." The real-backlog
    # case (inbox/followup files) is handled by _apply_backlog_override
    # separately. Respect the explicit pause; do not override.
    if not NEXT_WAKE_BY.exists():
        return

    unread = _count_unread_inbox()
    # NOTE: _count_open_threads_in_latest_report() is intentionally NOT
    # called here. It caused false-positive noop wake loops on tracks
    # with blocked-on-originator items listed as bullets under
    # "## What's still open". The bullets are visible for audit but
    # not actionable — counting them overrides valid long sleeps to
    # immediate, burning wake budget with zero work done.
    # See lesson.cadence-floor-open-section~31fb6289 for the original
    # diagnosis. Fix: cleanbook-saas wake 415, 2026-10-14.

    if unread == 0:
        return  # Genuinely nothing actionable — agent's wake schedule stands.

    now = int(time.time())
    cap = now  # immediate: next cron tick (≤60s) fires it

    requested: int | None = None
    if NEXT_WAKE_BY.exists():
        try:
            requested = int(NEXT_WAKE_BY.read_text().strip())
        except ValueError:
            requested = None

    if requested is None or requested > cap:
        NEXT_WAKE_BY.write_text(f"{cap}\n")
        original = "absent" if requested is None else f"+{requested - now}s"
        print(
            f"⚠️ next-wake-by clamped: {original} → immediate — "
            f"actionable work exists (unread={unread})",
            file=sys.stderr,
        )


def _migrate_legacy_followup_dir() -> None:
    """One-time migration: move inbox/followup/ → followup/ (P9 sibling layout).

    Pre-P9 code wrote followup files to inbox/followup/. P9 spec places them at
    followup/ (sibling to inbox/). This function is idempotent: if inbox/followup/
    is empty or absent, it does nothing. Runs at wake start before sweep so the
    backlog counter immediately sees P9 paths.
    """
    legacy_dir = INSTANCE_DIR / "inbox" / "followup"
    target_dir = INSTANCE_DIR / "followup"
    if not legacy_dir.is_dir():
        return

    # Migrate .completed/ first (so target dir exists for active files).
    legacy_completed = legacy_dir / ".completed"
    target_completed = target_dir / ".completed"
    if legacy_completed.is_dir():
        target_completed.mkdir(parents=True, exist_ok=True)
        for f in legacy_completed.glob("*.md"):
            dest = target_completed / f.name
            if not dest.exists():
                try:
                    f.rename(dest)
                except Exception as e:
                    print(f"⚠️  followup-migrate: could not move {f} → {dest}: {e}", file=sys.stderr)

    # Migrate active followup files.
    target_dir.mkdir(parents=True, exist_ok=True)
    for f in legacy_dir.glob("*.md"):
        dest = target_dir / f.name
        if not dest.exists():
            try:
                f.rename(dest)
                print(f"📦 followup-migrate: {f.name} → followup/", file=sys.stderr)
            except Exception as e:
                print(f"⚠️  followup-migrate: could not move {f} → {dest}: {e}", file=sys.stderr)


# Benchmark attribution (design.benchmark-lifecycle-loop~4ff27575 section 12,
# rule A1): the open followups of this instance at the wake-start run point
# and the message stems this wake's own BOOT consumed (A7). Kept in the
# wake process for the wake-end step.
_ATTRIBUTION_START: dict | None = None
# Benchmark rule A9: the model name on an assistant message the SDK made
# itself. The same value as bmk5_attribution.SYNTHETIC_MODEL (a test
# holds the two equal); kept here so the message loop imports nothing.
_SDK_MADE_MODEL = "<synthetic>"
_ATTRIBUTION_BOOT_STEMS: set[str] = set()


def _attribution_snapshot(initiating: list[str] | None) -> None:
    """Wake-start view for cost attribution. Never raises."""
    global _ATTRIBUTION_START, _ATTRIBUTION_BOOT_STEMS
    try:
        from agent.runtime.benchmark.bmk5_attribution import snapshot_safely

        _ATTRIBUTION_START = snapshot_safely(INSTANCE_DIR / "followup")
        _ATTRIBUTION_BOOT_STEMS = {
            str(s)[:-3] if str(s).endswith(".md") else str(s)
            for s in (initiating or [])
        }
    except Exception as exc:  # noqa: BLE001
        try:
            print(f"[bmk5-attribution][wake-start] {exc}", file=sys.stderr)
        except Exception:  # noqa: BLE001
            pass


def _attribute_wake_cost(**kw) -> None:
    """Wake-end attribution of this wake's cost to held followups. Never raises."""
    try:
        from agent.runtime.benchmark.bmk5_attribution import attribute_wake_safely
        from agent.lib.scry_path import resolve_project_db

        attribute_wake_safely(
            track=REFLECT_TRACK,
            instance=REFLECT_INSTANCE,
            start_snapshot=_ATTRIBUTION_START,
            own_boot_stems=set(_ATTRIBUTION_BOOT_STEMS),
            instance_dir=INSTANCE_DIR,
            track_dir=TRACK_DIR,
            db_path=resolve_project_db(Path(PROJECT_ROOT)),
            # A8: the wake's working directory, for the report paths its
            # transcript names.
            project_root=Path(PROJECT_ROOT),
            **kw,
        )
    except Exception as exc:  # noqa: BLE001
        try:
            print(f"[bmk5-attribution][wake-end] {exc}", file=sys.stderr)
        except Exception:  # noqa: BLE001
            pass


def _reconcile_lifecycle(where: str) -> None:
    """Benchmark lifecycle reconciler run point for this wake's track.

    Run at wake start (after the BOOT inbox sweep) and at wake end
    (design.benchmark-lifecycle-loop~4ff27575, "When it runs"). Never
    raises: a reconciler failure must not stop a wake.
    """
    try:
        from agent.runtime.benchmark.bmk2_reconcile import reconcile_track_safely

        res = reconcile_track_safely(
            REFLECT_TRACK,
            PROJECT_ROOT,
            where=where,
            tracks_root=TRACK_DIR.parent,
        )
        # Rule L18: a line when the lock was taken or the run was slow.
        if res is not None and (res.locked or res.elapsed_s > 1.0):
            print(
                f"[bmk2-reconcile][{where}] {REFLECT_TRACK}: "
                f"read={res.read_s:.2f}s lock_wait={res.lock_wait_s:.2f}s "
                f"lock_hold={res.lock_hold_s:.2f}s changed={res.changed} "
                f"tasks_closed={res.tasks_closed}",
                file=sys.stderr,
            )
    except Exception as exc:  # noqa: BLE001
        try:
            print(
                f"[bmk2-reconcile][{where}] {REFLECT_TRACK}: {exc}",
                file=sys.stderr,
            )
        except Exception:  # noqa: BLE001
            pass


def _sweep_inbox_to_followup(wake_id: str = "unknown") -> list[str]:
    """Solution E: auto-file followup for every unread inbox message, then consume.

    Write-then-move ordering is crash-safe:
    - crash after write, before move → followup exists; inbox file still present;
      next wake re-scans, sees inbox file, skips write (idempotent slug check), moves.
    - crash before write → neither happened; inbox file stays unread; clean retry.

    Scans both unified inbox/*.md (P9) and inbox/from-originator/*.md (pre-P9 compat).
    Writes followups to followup/<timestamp>-<slug>.md (P9: sibling to inbox/, not nested).

    Returns the list of consumed inbox basenames (stems, no `.md` suffix), in the
    order they were swept. Per spec.wake-initiating-message-record FR1 the caller
    passes this list to ``mark_running`` as ``initiating_messages`` so status.yaml
    records which inbox messages triggered the wake.
    """
    now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")
    followup_dir = INSTANCE_DIR / "followup"  # P9: sibling to inbox/
    followup_dir.mkdir(parents=True, exist_ok=True)
    (INSTANCE_DIR / "inbox" / ".consumed").mkdir(parents=True, exist_ok=True)

    # Which folders are this instance's (routing-n0, a paused track) is one
    # rule, shared with `reflect inbox consume --id`.
    candidates: list[tuple[Path, Path]] = []
    for source, consumed in _unread_sources(INSTANCE_DIR, TRACK_DIR, REFLECT_INSTANCE):
        if not source.is_dir():
            continue
        consumed.mkdir(parents=True, exist_ok=True)
        _settle_reused_names(source, consumed)
        c_names = {p.name for p in consumed.glob("*.md")}
        for p in sorted(source.glob("*.md")):
            if p.is_file() and p.name not in c_names:
                candidates.append((p, consumed))

    swept = 0
    consumed_basenames: list[str] = []
    for inbox_file, consumed_target in candidates:
        slug = inbox_file.stem  # e.g. "2026-05-13T11-02-52Z-deploy-done"

        # A file listed above can be gone by now: on a track whose pause
        # was lifted while this wake booted, the dispatcher's routing
        # pass may have moved it. It is no longer this sweep's to read.
        if not inbox_file.is_file():
            continue

        # An unfinished file (empty, or a frontmatter block still open) is
        # not the message yet. Leave it where it is; the wake that runs
        # after its sender finishes it consumes it, once.
        unfinished = _inbox_unfinished_reason(inbox_file)
        if unfinished is not None:
            print(
                f"⏳ inbox-sweep [{REFLECT_TRACK}]: {inbox_file.name} left in "
                f"the inbox, unfinished ({unfinished})",
                file=sys.stderr,
            )
            continue

        # Step 1: write the followup (idempotent). A `broadcast` gets none:
        # it still moves to .consumed/ and the briefing shows it
        # (briefing.py), but it is not work owed.
        try:
            _write_followup(
                inbox_file,
                followup_dir=followup_dir,
                consumed_dir=consumed_target,
                track=REFLECT_TRACK,
                fm=_parse_inbox_frontmatter(inbox_file),
                now_ts=now_ts,
            )
        except Exception as e:
            print(
                f"⚠️  sweep: failed to write followup for {inbox_file.name}: {e}",
                file=sys.stderr,
            )
            continue  # Don't move if followup write failed

        # Step 2: move original to .consumed/
        dest = consumed_target / inbox_file.name
        try:
            inbox_file.rename(dest)
            swept += 1
            consumed_basenames.append(slug)
            # Emit inbox.consumed event (fire-and-forget).
            try:
                from .events import emit_inbox_consumed
                emit_inbox_consumed(
                    track=REFLECT_TRACK,
                    consumed_path=dest,
                    wake_id=wake_id,
                    source="auto",
                )
            except Exception:
                pass
            # q1034 fh: a titled thread at take time when the planning
            # pass opened none. Fail-open: never blocks the consume.
            try:
                from agent.runtime.benchmark.bmk9_planning_pass import (
                    stub_at_consume,
                )
                stub_at_consume(
                    dest, REFLECT_TRACK, PROJECT_ROOT,
                    INSTANCE_DIR / "state",
                )
            except Exception:
                pass
        except Exception as e:
            print(
                f"⚠️  sweep: failed to consume {inbox_file.name}: {e}",
                file=sys.stderr,
            )

    if swept:
        print(
            f"📥 inbox-sweep [{REFLECT_TRACK}]: {swept} message(s) → followup",
            file=sys.stderr,
        )
    return consumed_basenames


def _own_state_dir() -> Path:
    """Directory holding THIS instance's inbox/ and followup/.

    n=0 -> TRACK_DIR; n>=1 -> TRACK_DIR/.instances/{n}/. Computed at call
    time from TRACK_DIR and REFLECT_INSTANCE so tests that patch either
    global see the change. End-of-wake hooks that read backlog must use
    this, never TRACK_DIR: for n>=1 the parent dirs are instance 0's
    (design.synthetic-track-instances~e05399ab, "Backlog counting (P9
    update)"; lesson.instance-empty-wake-loop-parent-backlog~30b12dff).
    """
    if REFLECT_INSTANCE >= 1:
        return TRACK_DIR / ".instances" / str(REFLECT_INSTANCE)
    return TRACK_DIR


def _apply_rate_limit_hold(
    sleep_called: bool,
    final_result,
    last_assistant_error: "str | None",
    wake_id: str = "",
    now: "float | None" = None,
):
    """End-of-wake hook: start, lengthen or remove this holder's
    rate-limit hold (code.rate-limit-hold~694bcb7c).

    A wake counts as ended on the model API's rate limit when it did not
    call sleep and its last result from the SDK is that error: the last
    assistant message carries `"error": "rate_limit"`, or the result is
    an error whose text holds "(429)" and "rate limit".  It counts
    whether the wake got no model turn or ended on the error after some
    turns.  Such a wake writes rate-limit-hold.json into its own
    holder's state folder: 300 seconds for the first, 300 more for each
    further one in a row, at most 900.  The dispatcher's start check
    (agent.lib.tick._rate_limit_hold_skip) does not start the holder
    before the hold ends, whatever _apply_backlog_override wrote to
    next-wake-by.

    A wake that ends any other way (the sleep tool, a budget stop, a
    signal, another error) removes the hold and its count.

    The request is not retried inside this process.  Returns the hold
    written, or None.
    """
    from .lib import rate_limit_hold as _rlh  # noqa: PLC0415

    state_dir = _own_state_dir() / "state"
    holder = (
        f"{REFLECT_TRACK}/n{REFLECT_INSTANCE}"
        if REFLECT_INSTANCE >= 1
        else REFLECT_TRACK
    )
    if not sleep_called and _rlh.ended_on_rate_limit(
        final_result, last_assistant_error
    ):
        error_text = str(getattr(final_result, "result", "") or "") or (
            "assistant message error: rate_limit"
        )
        hold = _rlh.record_ending(state_dir, error_text, wake_id, now=now)
        if hold is not None:
            print(
                f"⏳ rate-limit hold [{holder}]: wake ended on the model API "
                f"rate limit ({hold.count} in a row); the dispatcher will not "
                f"start this holder for {hold.until - hold.last_ended_at}s",
                file=sys.stderr,
            )
        else:
            print(
                f"⚠️  rate-limit hold [{holder}]: could not write "
                f"{_rlh.path_for(state_dir)}",
                file=sys.stderr,
            )
        return hold
    if _rlh.clear(state_dir):
        print(
            f"✅ rate-limit hold [{holder}]: removed (this wake did not end "
            f"on the rate limit)",
            file=sys.stderr,
        )
    return None


def _count_backlog(state_dir: Path) -> tuple[int, int]:
    """Return (pending_originator, pending_followup) for one instance's dirs.

      - pending_originator: *.md in inbox/ and inbox/from-originator/
        (names already in the matching .consumed/ excluded; unfinished
        files excluded)
      - pending_followup:   *.md directly in followup/ (names in
        .completed/ excluded; blocked-on-trigger/ is a subdir, so the
        non-recursive glob skips it — design.blocked-followup-state~2efaa40e)
    """
    inbox_dir = state_dir / "inbox"
    consumed_dir = inbox_dir / ".consumed"
    from_orig_dir = inbox_dir / "from-originator"
    from_orig_consumed_dir = from_orig_dir / ".consumed"
    followup_dir = state_dir / "followup"
    completed_dir = followup_dir / ".completed"

    def _names(d: Path) -> set[str]:
        if not d.exists():
            return set()
        return {p.name for p in d.glob("*.md") if p.is_file()}

    def _pending(d: Path, done: Path, mail: bool = False) -> int:
        if not d.exists():
            return 0
        done_names = _names(done)
        return sum(
            1 for p in d.glob("*.md")
            if p.is_file() and p.name not in done_names
            # An unfinished inbox file is not backlog: counting it would
            # re-fire the track every minute for a message that is not
            # there yet (code.inbox-ready~0ddd71d9).
            and not (mail and _inbox_is_unfinished(p))
        )

    pending_originator = _pending(inbox_dir, consumed_dir, mail=True) + _pending(
        from_orig_dir, from_orig_consumed_dir, mail=True
    )
    pending_followup = _pending(followup_dir, completed_dir)
    return pending_originator, pending_followup


def _apply_backlog_override() -> bool:
    """Force next-wake to immediate (now-1) if THIS instance has un-drained backlog.

    Returns True when P9 fired (backlog > 0 and timestamp written), False
    otherwise.  The return value is consumed by the dormant-backoff hook
    (FR7 / INV-P9-BACKLOG-WINS): when this returns True, CB must not execute.

    Backlog = pending_originator + pending_followup, counted by
    _count_backlog() in _own_state_dir() — the exiting instance's own dirs.
    For n>=1 the parent track's inbox/followup belong to instance 0 and are
    not counted; counting them re-fired idle instances every tick while
    instance 0 held a followup.

    Uses atomic rename (os.replace) so concurrent readers never see a half-written file.
    Logs the decision to stderr for debuggability in /tmp/reflect-tick-*.log.
    """
    state_dir = _own_state_dir()
    pending_originator, pending_followup = _count_backlog(state_dir)

    backlog = pending_originator + pending_followup
    if backlog == 0:
        return False  # Nothing actionable; respect the agent's own sleep choice.

    now = int(time.time())
    override_ts = now - 1  # Defensive: guarantees dispatcher sees it as already-elapsed.

    # Atomic write via temp file + os.replace.
    tmp = NEXT_WAKE_BY.parent / f".next-wake-by.tmp.{os.getpid()}"
    try:
        tmp.write_text(f"{override_ts}\n")
        os.replace(str(tmp), str(NEXT_WAKE_BY))
    except Exception as exc:
        # Clean up temp; fall back to non-atomic write.
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            NEXT_WAKE_BY.write_text(f"{override_ts}\n")
        except Exception:
            pass
        print(f"⚠️  backlog-override: atomic rename failed ({exc}), used fallback", file=sys.stderr)

    print(
        f"⏩ backlog-override [{REFLECT_TRACK}]: backlog={backlog} "
        f"(originator={pending_originator}, followup={pending_followup}) "
        f"→ next-wake forced immediate (ts={override_ts})",
        file=sys.stderr,
    )
    return True  # P9 fired; CB (dormant backoff) must not execute (FR7).


def _to_jsonable(obj):
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, (list, tuple)):
        return [_to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _to_jsonable(v) for k, v in obj.items()}
    if hasattr(obj, "__dict__"):
        return {k: _to_jsonable(v) for k, v in vars(obj).items()}
    return repr(obj)


# ---------------------------------------------------------------------------
# Interrupt socket — mid-wake message injection
# ---------------------------------------------------------------------------

def _append_interrupt_log(msg: str) -> None:
    """Append a timestamped entry to the track's interrupt.log."""
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        with INTERRUPT_LOG.open("a") as fh:
            fh.write(f"{ts}\t{msg}\n")
    except Exception as exc:
        print(f"⚠️  interrupt-log write failed: {exc}", file=sys.stderr)


# Interrupts accepted on the socket but not yet injected into the agent. While
# a long tool call runs (tests, builds, deploys) the transport stays busy, so
# delivery keeps retrying instead of giving up; the wake loop kicks a retry on
# every streamed message, since a tool finishing is when the transport frees
# up. Anything still pending when the wake ends goes to the track's inbox, so
# an interrupt is never silently lost. (The previous ~5s retry budget dropped
# interrupts whenever a tool call outlasted it.)
_PENDING_INTERRUPTS: list[str] = []
_INTERRUPT_KICK: "asyncio.Event | None" = None
_WAKE_ENDING = False


def _interrupt_kick() -> asyncio.Event:
    global _INTERRUPT_KICK
    if _INTERRUPT_KICK is None:
        _INTERRUPT_KICK = asyncio.Event()
    return _INTERRUPT_KICK


def _kick_interrupts() -> None:
    """Wake any interrupt waiting to be delivered; called per streamed message."""
    if _PENDING_INTERRUPTS:
        _interrupt_kick().set()


async def _deliver_interrupt(client: "ClaudeSDKClient", msg: str) -> bool:
    """Inject *msg* into client, retrying on transport-busy errors.

    Retries for as long as the wake runs, backing off up to 2s and retrying
    immediately when the wake loop kicks. Returns True once delivered and
    False if the wake started ending first (the caller leaves the message
    pending for the end-of-wake inbox flush).
    """
    delay = 0.1
    kick = _interrupt_kick()
    while not _WAKE_ENDING:
        try:
            await client.interrupt()
            await client.query(msg)
            return True
        except Exception as exc:
            msg_lower = str(exc).lower()
            transient = (
                "not ready" in msg_lower
                or "processtransport" in msg_lower
                or ("transport" in msg_lower and "writ" in msg_lower)
            )
            if not transient:
                raise
        kick.clear()
        try:
            await asyncio.wait_for(kick.wait(), timeout=min(delay, 2.0))
        except asyncio.TimeoutError:
            pass
        delay *= 1.5
    return False


def _flush_pending_interrupts_to_inbox() -> None:
    """Move interrupts that never reached the agent into the track's inbox.

    Each is pinned to this wake's instance (`instance: n` frontmatter,
    dispatcher routing rule 1), so the dispatcher gives it back to the
    instance it was sent to and not to whichever instance is idle
    (design.synthetic-track-instances~e05399ab, "An interrupt reaches the
    instance it is about", item 8).
    """
    global _WAKE_ENDING
    _WAKE_ENDING = True
    if not _PENDING_INTERRUPTS:
        return
    from agent.cli.ops.track import send_to_track  # noqa: PLC0415 — lazy, avoids import cycle

    while _PENDING_INTERRUPTS:
        msg = _PENDING_INTERRUPTS.pop(0)
        try:
            send_to_track(
                REFLECT_TRACK,
                msg,
                tracks_dir=TRACK_DIR.parent,
                sender="interrupt",
                kind="request",
                subject="Interrupt that arrived during the previous wake",
                extra_frontmatter={"instance": REFLECT_INSTANCE},
            )
            _append_interrupt_log(f"[REQUEUED-TO-INBOX] {msg}")
        except Exception as exc:
            _append_interrupt_log(f"[LOST] {msg}")
            print(f"⚠️  interrupt could not be requeued to inbox: {exc}", file=sys.stderr)


async def _handle_interrupt_conn(
    client: "ClaudeSDKClient",
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
) -> None:
    """Handle a single interrupt socket connection.

    Reads the full message, logs it, closes the writer, then calls
    _deliver_interrupt() which retries on transport-busy errors so the
    injected message lands as the next user turn.
    """
    try:
        data = await reader.read(65536)
        msg = data.decode("utf-8").strip()
        if not msg:
            return
        _append_interrupt_log(msg)
        print(f"⚡ interrupt received: {msg[:120]}", file=sys.stderr)
        try:
            writer.close()
            await writer.wait_closed()
        except Exception:
            pass
        _PENDING_INTERRUPTS.append(msg)
        try:
            delivered = await _deliver_interrupt(client, msg)
        except Exception as exc:
            delivered = False
            print(f"⚠️  interrupt delivery error (left for inbox): {exc}", file=sys.stderr)
        if delivered and msg in _PENDING_INTERRUPTS:
            _PENDING_INTERRUPTS.remove(msg)
            _append_interrupt_log(f"[DELIVERED] {msg}")
        elif not delivered:
            print(
                f"⚠️  interrupt not delivered before wake end — will go to inbox: {msg[:120]}",
                file=sys.stderr,
            )
    except Exception as exc:
        print(f"⚠️  interrupt handler error: {exc}", file=sys.stderr)


async def _listen_interrupt_socket(client: "ClaudeSDKClient") -> None:
    """Background asyncio task: listen on INTERRUPT_SOCK for injected messages.

    Lifecycle:
    - Unlinks any stale socket from a previous crashed wake on startup.
    - Creates a unix-domain server and serves until cancelled.
    - Cancelled when the wake loop exits (normally or via exception).
    """
    global _WAKE_ENDING
    _WAKE_ENDING = False  # a retried wake in the same process accepts interrupts again
    sock_path = INTERRUPT_SOCK

    # Stale socket cleanup: unlink before binding so bind doesn't fail.
    if sock_path.exists():
        try:
            sock_path.unlink()
        except OSError:
            pass

    try:
        server = await asyncio.start_unix_server(
            lambda r, w: _handle_interrupt_conn(client, r, w),
            path=str(sock_path),
        )
    except Exception as exc:
        print(f"⚠️  interrupt socket could not bind ({sock_path}): {exc}", file=sys.stderr)
        return

    print(f"   interrupt socket: {_display_path(sock_path)}", file=sys.stderr)
    try:
        async with server:
            await server.serve_forever()
    except asyncio.CancelledError:
        pass
    finally:
        # Clean up socket file so CLI callers get "track is sleeping" instead
        # of a stale connection-refused error.
        try:
            if sock_path.exists():
                sock_path.unlink()
        except OSError:
            pass


CHANNEL_POLL_INTERVAL_SECONDS = 5


async def _poll_channel_notices(
    client: "ClaudeSDKClient", wake_id: str = "", handovers=None, addenda=None
) -> None:
    """Background asyncio task: poll channels every 5s, inject notices.

    Non-preemptive: uses client.query() — never client.interrupt().
    The notice is queued and delivered at the next turn boundary after
    the current tool call returns.

    Collecting moves no shown mark, and neither does the return of
    client.query: ``handovers`` (agent.lib.channels.HandOvers, the
    session's) keeps the notice until the model has answered it (rules
    M14 to M17) and collects from the last line it handed over, so one
    session is handed a post once.  When client.query raises, the marks
    stay, the hand-over is logged with ``delivered: false`` (once per
    run of failures on the same lines), and the same posts are collected
    again at the next poll.  A collection with no text and lines to pass
    over (this instance's own posts, a channel it has no mark for yet)
    moves its marks at once on a channel with no hand-over waiting.

    With no ``handovers`` the task keeps one of its own, which no
    message ever answers: its marks stay where they are.

    The same poll announces an addendum to work this wake holds, the same
    way: ``addenda`` is the wake's agent.runtime.addendum_watch
    .AddendumWatch (design.addendum-one-send~6f605947, unit U3).

    Runs until _WAKE_ENDING is set (same sentinel as _listen_interrupt_socket).

    Design: design.track-channels-v2~a528b513 §Notice injection mechanism
    and the amendment "one mark per channel and instance".
    """
    failed_logged: set[tuple] = set()
    while not _WAKE_ENDING:
        await asyncio.sleep(CHANNEL_POLL_INTERVAL_SECONDS)
        if _WAKE_ENDING:
            break
        try:
            from agent.lib import channels as _ch
            if handovers is None:
                handovers = _ch.HandOvers(
                    REFLECT_TRACK, REFLECT_INSTANCE, wake_id
                )
            collected = handovers.collect_notices()
            if collected.text:
                try:
                    await client.query(collected.text)
                except Exception:
                    key = tuple(
                        (c.channel_id, c.first_line, c.last_line)
                        for c in collected.channels
                        if c.shown
                    )
                    if key not in failed_logged:
                        failed_logged.add(key)
                        handovers.failed(collected, "notice")
                else:
                    failed_logged.clear()
                    handovers.handed_over(collected, "notice")
            elif collected.moves_a_mark():
                handovers.handed_over(collected, "notice")
        except Exception:
            pass  # never crash the wake on channel polling failure
        if addenda is not None:
            try:
                await addenda.announce(client)
            except Exception as exc:  # noqa: BLE001
                print(f"⚠️  addendum poll failed: {exc}", file=sys.stderr)


def _confirm_channel_catchup(
    channel_catchup: list, wake_id: str, handovers=None
) -> "dict | None":
    """Record what became of handing over a briefing's channel catch-up.

    ``channel_catchup`` is the list build_briefing_content filled (one
    agent.lib.channels.Collected, or empty when the section's builder
    failed).  With ``handovers`` (the session's HandOvers):
    client.connect returned, and the catch-up waits there for the
    model's answer; no mark moves yet for a channel with posts in the
    text (rule M14).  Returns the marks the catch-up read from (channel
    id to line count).  With no ``handovers``: client.connect raised;
    the hand-over is logged with ``delivered: false``, the marks stay,
    and None is returned.  Never raises.
    """
    try:
        from agent.lib import channels as _ch
        start_marks: dict = {}
        for collected in channel_catchup:
            if handovers is None:
                _ch.confirm_shown(
                    collected, REFLECT_TRACK, REFLECT_INSTANCE,
                    wake_id, "briefing", delivered=False,
                )
            else:
                handovers.handed_over(collected, "briefing")
            start_marks.update(collected.start_marks())
        return start_marks if handovers is not None else None
    except Exception:
        return None


async def _connect_and_confirm_catchup(
    client: "ClaudeSDKClient", stream, channel_catchup: list, wake_id: str,
    handovers,
) -> "dict | None":
    """Hand the briefing to the session and note its channel catch-up.

    client.connect returned: the catch-up waits in ``handovers`` for the
    session's first assistant message with no error, and the marks the
    catch-up read from are returned.  client.connect raised: the
    hand-over is logged with ``delivered: false``, no mark moves, and
    the exception goes on.
    """
    try:
        await client.connect(stream)
    except BaseException:
        _confirm_channel_catchup(channel_catchup, wake_id)
        raise
    return _confirm_channel_catchup(channel_catchup, wake_id, handovers)


def _new_channel_handovers(wake_id: str):
    """The HandOvers of one session, or None when it cannot be made."""
    try:
        from agent.lib import channels as _ch
        return _ch.HandOvers(REFLECT_TRACK, REFLECT_INSTANCE, wake_id)
    except Exception:
        return None


def _channel_message_kind(message) -> "str | None":
    """What a message of the session is to a waiting hand-over (M14).

    ``answer``: an assistant message of the model with no error.  An
    assistant message the SDK made itself (a refused request) and a
    message of a subagent are not answers.  ``boundary``: a message that
    ends a tool call or a turn of the main conversation, that is a user
    message that carries a tool result, or a result message.
    """
    if getattr(message, "parent_tool_use_id", None):
        return None
    if isinstance(message, AssistantMessage):
        if getattr(message, "error", None):
            return None
        if getattr(message, "model", None) == _SDK_MADE_MODEL:
            return None
        return "answer"
    if isinstance(message, ResultMessage):
        return "boundary"
    if isinstance(message, UserMessage):
        content = getattr(message, "content", None)
        if isinstance(content, list) and any(
            isinstance(block, ToolResultBlock) for block in content
        ):
            return "boundary"
    return None


def _note_channel_message(handovers, message) -> None:
    """Tell the session's HandOvers of a received message.  Never raises."""
    if handovers is None:
        return
    try:
        kind = _channel_message_kind(message)
        if kind == "answer":
            handovers.answered()
        elif kind == "boundary":
            handovers.boundary()
    except Exception:
        pass


def _end_channel_handovers(handovers) -> None:
    """The session ended: what still waits was not answered (M16)."""
    if handovers is None:
        return
    try:
        handovers.end()
    except Exception:
        pass


def _serialize(message) -> dict:
    return {"type": type(message).__name__, "data": _to_jsonable(message)}


async def _as_stream(
    wake_id: str,
    briefing_content: list[dict],
    injection_note: "str | None" = None,
    followups: "FollowUpChannel | None" = None,
):
    """Yield the briefing synthetic turn then the wake directive.

    Two-turn structure:
    1. Briefing — deterministic content blocks with cache_control on the body
       block so prompt cache hits are reliable across wakes.
    2. Optional injection note — injected between briefing and directive when
       the previous session hit an output-limit loop, to inform the agent and
       redirect strategy before it starts again.
    3. Wake directive — terse user message that opens the wake loop.

    The SDK requires an AsyncIterable when can_use_tool is set.
    """
    # Briefing synthetic turn (cached body + uncached footer)
    yield {"type": "user", "message": {"role": "user", "content": briefing_content}}
    # Injection note — present only on output-limit retries
    if injection_note:
        yield {
            "type": "user",
            "message": {
                "role": "user",
                "content": [{"type": "text", "text": injection_note}],
            },
        }
    # Wake directive (the actual prompt the agent acts on)
    directive = build_wake_directive(wake_id)
    yield {"type": "user", "message": {"role": "user", "content": directive}}
    # Sleep follow-up turn (agent/runtime/lib/sleep_retry.py): the stream
    # stays open after the directive so the wake can send one more turn
    # when the model ends without sleep.  Ends at once when disabled.
    if followups is not None:
        async for _follow in followups.messages():
            yield _follow


def _briefing_stream(
    transcript_dir: Path, attempt: int, wake_id: str,
    briefing_content: list[dict], **stream_kwargs,
):
    """The one way a briefing reaches a session: written to briefing.md
    in the wake's folder, then given to ``_as_stream`` (rule L26)."""
    _write_briefing(transcript_dir, briefing_content, attempt, wake_id)
    return _as_stream(wake_id, briefing_content, **stream_kwargs)


# Per-wake monotonic counter for wake.log_line events. Resets when wake_id
# changes (which it does once per process). Kept module-level so _print_event
# can stay a free function without needing extra state threading.
_LOG_LINE_SEQ: int = 0
_LOG_LINE_WAKE_ID: str | None = None


def _emit_log_line(line: str, tail_kind: str, track: str | None, wake_id: str | None) -> None:
    """Ship one log line as a wake.log_line event. Best-effort; never raises.

    Emitted alongside the stderr print in _print_event so the dashboard's
    LiveTailPanel can render the SAME verbatim line stream that
    `reflect dashboard` and `wake session` show. Read-mirror tails today's
    events.jsonl and ships these to the customer instance D1 events table.
    Frontend renders `line` verbatim — emoji prefix included.

    See: spec.wake-log-line-stream~* (contract agreed with dashboard-worker
    2026-05-21).
    """
    global _LOG_LINE_SEQ, _LOG_LINE_WAKE_ID
    if not track or not wake_id:
        return
    try:
        if wake_id != _LOG_LINE_WAKE_ID:
            _LOG_LINE_SEQ = 0
            _LOG_LINE_WAKE_ID = wake_id
        seq = _LOG_LINE_SEQ
        _LOG_LINE_SEQ += 1
        emit_event(
            "wake.log_line",
            track=track,
            wake_id=wake_id,
            payload={"seq": seq, "line": line, "tail_kind": tail_kind},
        )
    except Exception:
        pass  # never block printing on emission failure


def _print_event(message, track: str | None = None, wake_id: str | None = None) -> None:
    """Stream the agent's events to stderr, full content (no truncation).

    Text blocks (`💭`) and thinking blocks (`🧠`) get their full body — the
    originator wants to actually see what the agent is thinking. Tool calls
    (`🔧`) get a one-line hint with the relevant input (file path for file
    tools, full command for Bash). The transcript JSONL is still authoritative;
    this is the live view.

    When `track` and `wake_id` are passed, each emitted line is also shipped
    as a wake.log_line event for the dashboard LiveTailPanel.
    """
    def _emit(line: str, tail_kind: str) -> None:
        print(line, file=sys.stderr)
        _emit_log_line(line, tail_kind, track, wake_id)

    if isinstance(message, AssistantMessage):
        for block in getattr(message, "content", []) or []:
            if isinstance(block, TextBlock):
                text = (block.text or "").rstrip()
                if text:
                    for line in text.splitlines():
                        _emit(f"💭 {line}", "text")
            elif isinstance(block, ThinkingBlock):
                thinking = (getattr(block, "thinking", "") or "").rstrip()
                if thinking:
                    lines = thinking.splitlines()
                    if lines:
                        _emit(f"🧠 {lines[0]}", "thinking")
                        for line in lines[1:]:
                            _emit(f"   {line}", "thinking")
                # Empty thinking blocks (signature-only) are silently skipped.
                # Under API-key auth Anthropic returns plaintext thinking; an
                # empty body on that path means true safety-redaction and we
                # honor it by not surfacing a stub. The legacy OAuth-proxy
                # path that produced empty bodies en masse has been retired
                # (reflect.env now defaults to REFLECT_USE_API=1).
            elif isinstance(block, ToolUseBlock):
                arg_hint = ""
                if block.name == "Bash":
                    cmd = block.input.get("command", "")
                    # Bash commands can span multiple lines (heredocs) — print
                    # the whole thing on continuation lines so cron logs stay
                    # legible.
                    cmd_lines = cmd.splitlines() if cmd else []
                    if cmd_lines:
                        _emit(f"🔧 {block.name}: {cmd_lines[0]}", "tool_use")
                        for line in cmd_lines[1:]:
                            _emit(f"        {line}", "tool_use")
                    else:
                        _emit(f"🔧 {block.name}", "tool_use")
                elif block.name in ("Read", "Write", "Edit"):
                    arg_hint = f": {block.input.get('file_path', '')}"
                    _emit(f"🔧 {block.name}{arg_hint}", "tool_use")
                else:
                    _emit(f"🔧 {block.name}", "tool_use")
    elif isinstance(message, SystemMessage):
        # Permission denials and similar surface as SystemMessage.
        subtype = getattr(message, "subtype", None)
        if subtype:
            _emit(f"ℹ️  system: {subtype}", "system")


# ---------------------------------------------------------------------------
# Worktree-per-wake helpers (P7)
# ---------------------------------------------------------------------------

def _load_track_config(track_dir: Path) -> dict:
    """Return the parsed config.yaml for this track, or {} if absent/malformed.

    A config with a model_trial block that is over is returned without the
    trial's provider keys (agent/runtime/lib/model_trial.py)."""
    config_path = track_dir / "config.yaml"
    if not config_path.exists():
        return {}
    try:
        import yaml
        cfg = yaml.safe_load(config_path.read_text()) or {}
    except Exception as e:
        print(f"⚠️  track config parse error ({config_path}): {e}", file=sys.stderr)
        return {}
    return _apply_model_trial(cfg, PROJECT_ROOT, track_dir.name)


def _resolve_effective_model(track_dir: Path) -> str:
    """Return the model this wake should run on.

    Precedence:
      1. Per-track override: ``model:`` key in ``<track_dir>/config.yaml``.
      2. Global default: ``REFLECT_MODEL`` env var (captured in ``MODEL``).
      3. Hardcoded fallback baked into ``MODEL``.

    Per-track override lets cheap tracks (postcards, deploy workers, at-rest
    health checkers) run on a cheap model (e.g. Haiku) while the global default
    stays on a heavier model for tracks that need it. Absence of the per-track
    value falls back cleanly — no track breaks.
    """
    cfg = _load_track_config(track_dir)
    model_override = cfg.get("model")
    if model_override and isinstance(model_override, str):
        return model_override.strip()
    return MODEL


def _resolve_effective_effort(track_dir: Path) -> tuple[str, str]:
    """Return ``(effort_level, source)`` for this wake.

    Effort governs the ``budget_tokens`` value passed to extended thinking.
    Precedence — same shape as ``_resolve_effective_model``:

      1. Per-track override: ``effort:`` key in ``<track_dir>/config.yaml``.
      2. Global default: ``REFLECT_EFFORT`` env var (captured in
         ``_DEFAULT_EFFORT``), falling back to ``"high"``.

    Unknown / mistyped values quietly fall back to the global default —
    no track breaks. ``source`` is one of ``"track-override"`` or
    ``"global"`` and is surfaced in the wake startup log line.
    """
    cfg = _load_track_config(track_dir)
    raw = cfg.get("effort")
    if raw and isinstance(raw, str):
        cleaned = raw.strip().lower()
        if cleaned in _EFFORT_BUDGET_TOKENS:
            return cleaned, "track-override"
        print(
            f"⚠️  config.yaml `effort: {raw!r}` is not a recognized level "
            f"({', '.join(_EFFORT_LEVELS)}) — falling back to default "
            f"{_DEFAULT_EFFORT!r}",
            file=sys.stderr,
        )
    return _DEFAULT_EFFORT, "global"


_THINKING_DISPLAY_VALUES: tuple[str, ...] = ("summarized", "omitted")


def _resolve_thinking_display() -> str:
    """Return the value for the thinking config's ``display`` field.

    Read from ``REFLECT_THINKING_DISPLAY`` env var. Accepts ``"summarized"``
    (default — show 🧠 thinking text) or ``"omitted"`` (suppress thinking
    text; Opus 4.7+ default for the SDK). Unset/empty → ``"summarized"``.
    An unrecognized value falls back to ``"summarized"`` with a one-line
    stderr warning.
    """
    raw = os.environ.get("REFLECT_THINKING_DISPLAY", "").strip().lower()
    if not raw:
        return "summarized"
    if raw in _THINKING_DISPLAY_VALUES:
        return raw
    print(
        f"⚠️  REFLECT_THINKING_DISPLAY={raw!r} is not recognized "
        f"({', '.join(_THINKING_DISPLAY_VALUES)}) — falling back to 'summarized'",
        file=sys.stderr,
    )
    return "summarized"


_NEW_THINKING_MODEL_RE = _re.compile(r"claude-[a-z0-9]+-(\d+)-\d+")


def _is_new_thinking_model(model: str) -> bool:
    """Return True for models that use adaptive thinking (Claude 5+).

    5.x and later models accept ``{"type": "adaptive"}`` and an ``effort``
    parameter instead of ``{"type": "enabled", "budget_tokens": N}``. They
    also reject ``temperature`` and forced ``tool_choice`` — the wake loop
    does not set those, so no extra handling is needed there.

    Matching uses the major-version digit in ``claude-{family}-{major}-{minor}``
    so future model IDs (e.g. ``claude-fable-5-2``) are covered without
    updating a hard-coded list. Cross-region Bedrock IDs
    (``us.anthropic.claude-sonnet-5-5-20251022-v1:0``) are matched via
    substring search after lowercasing.
    """
    lower = model.lower()
    m = _NEW_THINKING_MODEL_RE.search(lower)
    if m:
        return int(m.group(1)) >= 5
    return False


def _is_claude_model(model: str) -> bool:
    """Return True if the model is an Anthropic Claude model of any version.

    Handles:
    - Direct names (``claude-sonnet-4-6``)
    - Bedrock ARNs (``us.anthropic.claude-sonnet-5-5-20251022-v1:0``)
    - OpenRouter prefixed forms (``anthropic/claude-sonnet-4-6``)

    Returns False for all other providers (``openai/gpt-4o``,
    ``gpt-4o``, ``mistral/...``, etc.).

    Used to decide whether to include Anthropic-specific parameters
    (e.g. extended thinking config) that non-Claude models will reject.
    """
    return "claude-" in model.lower()


# ---------------------------------------------------------------------------
# Per-track extra MCP server registry (opt-in via config.yaml mcp_servers)
# ---------------------------------------------------------------------------

# All tools exposed by @guestyorg/sdk@0.2.0-alpha.5.
# All 138 tools are read-only (GET) during Guesty's open-API beta.
_GUESTY_TOOLS: tuple[str, ...] = (
    "mcp__guesty__accountBrandsGet",
    "mcp__guesty__accountCustomFieldsGet",
    "mcp__guesty__accountCustomFieldsList",
    "mcp__guesty__accountGet",
    "mcp__guesty__accountIntegrationsGet",
    "mcp__guesty__accountIntegrationsList",
    "mcp__guesty__accountPhoneBookGet",
    "mcp__guesty__accountPhoneBookList",
    "mcp__guesty__accountRolesGet",
    "mcp__guesty__accountRolesList",
    "mcp__guesty__accountUserScopeGet",
    "mcp__guesty__accountUsersGet",
    "mcp__guesty__accountUsersList",
    "mcp__guesty__accountViewsGet",
    "mcp__guesty__accountViewsList",
    "mcp__guesty__accountWebhooksGet",
    "mcp__guesty__accountWebhooksGetSecret",
    "mcp__guesty__accountWebhooksList",
    "mcp__guesty__accountingBusinessModelsList",
    "mcp__guesty__accountingCategoriesList",
    "mcp__guesty__accountingExpensesGet",
    "mcp__guesty__accountingExpensesList",
    "mcp__guesty__accountingFolioGet",
    "mcp__guesty__accountingJournalEntriesList",
    "mcp__guesty__accountingJournalEntriesListAll",
    "mcp__guesty__accountingVendorsGet",
    "mcp__guesty__accountingVendorsList",
    "mcp__guesty__anpCalendarGet",
    "mcp__guesty__anpCalendarGetMinified",
    "mcp__guesty__anpCalendarList",
    "mcp__guesty__anpCalendarLogsList",
    "mcp__guesty__anpExportedCalendarGet",
    "mcp__guesty__anpExportedCalendarList",
    "mcp__guesty__anpImportedCalendarGet",
    "mcp__guesty__anpImportedCalendarList",
    "mcp__guesty__channelsAbnbExpectationsGet",
    "mcp__guesty__channelsAirbnbResolutionsList",
    "mcp__guesty__channelsCommissionsGet",
    "mcp__guesty__channelsCommissionsGetAccountV1",
    "mcp__guesty__channelsCommissionsList",
    "mcp__guesty__channelsCommissionsListListingsV1",
    "mcp__guesty__financialsAdditionalFeesGet",
    "mcp__guesty__financialsAdditionalFeesList",
    "mcp__guesty__financialsGuestFolioAdjustmentsList",
    "mcp__guesty__financialsTaxesGet",
    "mcp__guesty__financialsTaxesGetActual",
    "mcp__guesty__financialsTaxesGetLevelConfigurations",
    "mcp__guesty__financialsTaxesList",
    "mcp__guesty__guestsGet",
    "mcp__guesty__guestsList",
    "mcp__guesty__guestsPaymentMethodsList",
    "mcp__guesty__inboxConversationPostsList",
    "mcp__guesty__inboxConversationsGet",
    "mcp__guesty__inboxConversationsList",
    "mcp__guesty__inboxSavedRepliesGet",
    "mcp__guesty__inboxSavedRepliesList",
    "mcp__guesty__inboxSavedRepliesListByProperty",
    "mcp__guesty__operationsTasksGet",
    "mcp__guesty__operationsTasksList",
    "mcp__guesty__ownersDocumentsDownload",
    "mcp__guesty__ownersDocumentsGet",
    "mcp__guesty__ownersDocumentsList",
    "mcp__guesty__ownersGet",
    "mcp__guesty__ownersList",
    "mcp__guesty__ownersPayoutsGet",
    "mcp__guesty__ownersPropertyOwnershipsGet",
    "mcp__guesty__ownersPropertyOwnershipsListByProperty",
    "mcp__guesty__ownersReservationsGet",
    "mcp__guesty__ownersReservationsList",
    "mcp__guesty__ownersWorkingCapitalGet",
    "mcp__guesty__paymentsPaymentProvidersGet",
    "mcp__guesty__paymentsPaymentProvidersGetByListing",
    "mcp__guesty__paymentsPaymentProvidersGetDefault",
    "mcp__guesty__paymentsPaymentProvidersGetStats",
    "mcp__guesty__paymentsPaymentProvidersList",
    "mcp__guesty__paymentsReconciliationList",
    "mcp__guesty__paymentsTransactionsList",
    "mcp__guesty__propertiesAddressGet",
    "mcp__guesty__propertiesAmenitiesGet",
    "mcp__guesty__propertiesAmenitiesList",
    "mcp__guesty__propertiesAmenityGroupsList",
    "mcp__guesty__propertiesBedTypesList",
    "mcp__guesty__propertiesCitiesList",
    "mcp__guesty__propertiesComboVariantGet",
    "mcp__guesty__propertiesComboVariantList",
    "mcp__guesty__propertiesComplexesGet",
    "mcp__guesty__propertiesComplexesList",
    "mcp__guesty__propertiesCustomFieldsGet",
    "mcp__guesty__propertiesCustomFieldsList",
    "mcp__guesty__propertiesDescriptionSetsGet",
    "mcp__guesty__propertiesExternalLinksGet",
    "mcp__guesty__propertiesFinancialsGet",
    "mcp__guesty__propertiesGet",
    "mcp__guesty__propertiesGetPaymentProvider",
    "mcp__guesty__propertiesHouseRulesGet",
    "mcp__guesty__propertiesHouseRulesList",
    "mcp__guesty__propertiesList",
    "mcp__guesty__propertiesLogsGet",
    "mcp__guesty__propertiesMarketingChannelsList",
    "mcp__guesty__propertiesMarketingFieldsGet",
    "mcp__guesty__propertiesMarketingFieldsGetByChannel",
    "mcp__guesty__propertiesMarketingFieldsGetByDescriptionSet",
    "mcp__guesty__propertiesMarketingLanguagesGet",
    "mcp__guesty__propertiesMarketingLanguagesList",
    "mcp__guesty__propertiesPhotosList",
    "mcp__guesty__propertiesRoomArrangementsGet",
    "mcp__guesty__propertiesRoomArrangementsGetByComplex",
    "mcp__guesty__propertiesRoomPhotosGet",
    "mcp__guesty__propertiesRoomPhotosList",
    "mcp__guesty__propertiesRoomTypesList",
    "mcp__guesty__propertiesTagsList",
    "mcp__guesty__propertiesVirtualTourGet",
    "mcp__guesty__reservationsCommentsList",
    "mcp__guesty__reservationsCustomFieldsGet",
    "mcp__guesty__reservationsCustomFieldsList",
    "mcp__guesty__reservationsGetLegacy",
    "mcp__guesty__reservationsGroupBookingGet",
    "mcp__guesty__reservationsGuestAppGetCheckInForm",
    "mcp__guesty__reservationsList",
    "mcp__guesty__reservationsListByIds",
    "mcp__guesty__reservationsListLegacy",
    "mcp__guesty__reservationsLocksGet",
    "mcp__guesty__reservationsLogsList",
    "mcp__guesty__reservationsQuotesGet",
    "mcp__guesty__reservationsReportsGet",
    "mcp__guesty__revenueAriGet",
    "mcp__guesty__revenuePromotionsGet",
    "mcp__guesty__revenuePromotionsList",
    "mcp__guesty__revenueRatePlansGet",
    "mcp__guesty__revenueRatePlansGetByListing",
    "mcp__guesty__revenueRatePlansList",
    "mcp__guesty__revenueRateStrategiesGet",
    "mcp__guesty__revenueRateStrategiesList",
    "mcp__guesty__reviewsCustomChannelsList",
    "mcp__guesty__reviewsGet",
    "mcp__guesty__reviewsList",
    "mcp__guesty__reviewsListingScoreList",
    "mcp__guesty__set_token",
)


# @prmichaelsen/eventbrite-mcp@1.0.7. It acts on the originator's real
# Eventbrite account. The version is pinned because the two lists below are
# the tools of that version: a new one could add a destructive tool that
# nothing here denies.
_EVENTBRITE_PACKAGE = "@prmichaelsen/eventbrite-mcp@1.0.7"

# Denied in the wake (disallowed_tools). Leaving a tool out of allowed_tools
# does not block it, because can_use_tool allows what it does not know.
_EVENTBRITE_DENIED: tuple[str, ...] = tuple(
    f"mcp__eventbrite__{name}"
    for name in """
    cancel_event delete_event delete_discount delete_webhook
    delete_inventory_tier delete_default_question delete_custom_question
    create_webhook list_webhooks
    create_discount get_discount list_discounts update_discount
    """.split()
)

# publish_event and unpublish_event are usable; event-worker's wake.md asks
# for the originator's yes before either.
_EVENTBRITE_TOOLS: tuple[str, ...] = tuple(
    f"mcp__eventbrite__{name}"
    for name in """
    list_organizations list_events get_event create_event update_event publish_event
    unpublish_event copy_event list_attendees get_attendee
    create_ticket_class get_ticket_class update_ticket_class
    list_ticket_classes get_order list_orders get_category list_categories
    get_subcategory list_subcategories get_format list_formats get_venue
    create_venue update_venue list_venues get_media upload_media
    get_media_upload get_structured_content set_structured_content
    get_inventory_tier create_inventory_tier
    create_multiple_inventory_tiers update_multiple_inventory_tiers
    list_inventory_tiers update_inventory_tier get_user get_current_user
    get_organization list_organization_members get_display_settings
    update_display_settings get_event_description get_sales_report
    get_attendee_report get_capacity_tier update_capacity_tier
    get_event_series list_events_by_series create_event_schedule
    list_seat_maps create_seat_map get_ticket_buyer_settings
    update_ticket_buyer_settings list_default_questions
    get_default_question create_default_question update_default_question
    list_custom_questions create_custom_question get_custom_question
    get_text_overrides create_text_overrides calculate_item_pricing
    list_fee_rates list_organization_roles get_api_docs
    """.split()
)


def _extra_mcp_registry() -> dict:
    """Return the registry of known opt-in MCP servers.

    Command paths are anchored to PROJECT_ROOT (the main reflection root)
    so linked-project tracks always find agent/secrets.
    """
    return {
        "guesty": {
            "server": {
                "type": "stdio",
                "command": "/usr/bin/python3",
                "args": [
                    str(PROJECT_ROOT / "agent" / "scripts" / "guesty_mcp_launcher.py")
                ],
            },
            "tools": _GUESTY_TOOLS,
        },
        "eventbrite": {
            "server": {
                "type": "stdio",
                "command": "reflect",
                "args": [
                    "secret", "exec",
                    "EVENTBRITE_API_TOKEN=eventbrite.private_token",
                    "--", "npx", "-y", _EVENTBRITE_PACKAGE,
                ],
                # Where `reflect secret` looks, whatever the wake's cwd is.
                "env": {"REFLECT_PROJECT": str(PROJECT_ROOT)},
            },
            "tools": _EVENTBRITE_TOOLS,
            "denied": _EVENTBRITE_DENIED,
        },
    }


def wake_sdk_env(credential_scheme: str, environ) -> dict[str, str]:
    """Environment the wake passes to the Claude CLI (ClaudeAgentOptions.env).

    - CLAUDE_CODE_DISABLE_AUTO_MEMORY=1: the CLI does not load the control
      session's auto-memory (~/.claude/projects/<project>/memory/MEMORY.md)
      into track wakes. Control sessions run in the same project folder and
      keep it, because the variable is set only on the wake's CLI process.
      Source: code.claude.com/docs/en/memory ("To disable auto memory via
      environment variable, set CLAUDE_CODE_DISABLE_AUTO_MEMORY=1"), checked
      2026-12-18 against the bundled CLI 2.1.319. Originator answer aj to
      question 160, 2026-12-18.
    - aws_bedrock: the AWS credential variables, passed explicitly so they
      survive the SDK subprocess chain.
    """
    # @scry.bind wake-no-auto-memory~faaedf96 report.wake-orientation-compaction-opinion-audit~8aa4a442 cut 5: no MEMORY.md in track wakes
    env: dict[str, str] = {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    if credential_scheme == "aws_bedrock":
        for _k in (
            "AWS_PROFILE",
            "AWS_REGION",
            "AWS_DEFAULT_REGION",
            "AWS_ACCESS_KEY_ID",
            "AWS_SECRET_ACCESS_KEY",
            "AWS_SESSION_TOKEN",
        ):
            _v = environ.get(_k)
            if _v:
                env[_k] = _v
    return env


def _resolve_extra_mcp_servers(
    track_config: dict,
) -> tuple[dict, list[str]]:
    """Return (extra_servers, extra_allowed_tools) from per-track config.

    Reads the ``mcp_servers`` list from the track's config.yaml dict.
    For each known server name, adds its config and tool names. Unknown
    names log a stderr warning and are silently skipped — the wake
    continues with base servers only.

    Returns:
        A 2-tuple of:
          - dict mapping server name → SDK stdio server config
          - list of tool names to append to allowed_tools
    """
    requested = track_config.get("mcp_servers")
    if not requested or not isinstance(requested, list):
        return {}, []

    registry = _extra_mcp_registry()
    extra_servers: dict = {}
    extra_tools: list[str] = []
    for name in requested:
        if not isinstance(name, str):
            continue
        entry = registry.get(name)
        if entry is None:
            print(
                f"⚠️  config.yaml `mcp_servers` lists unknown server {name!r} "
                f"— skipping (known: {', '.join(sorted(registry))})",
                file=sys.stderr,
            )
            continue
        extra_servers[name] = entry["server"]
        extra_tools.extend(entry["tools"])
    return extra_servers, extra_tools


def _extra_mcp_denied(servers: dict) -> list[str]:
    """Tools to add to disallowed_tools for the opted-in ``servers``."""
    registry = _extra_mcp_registry()
    return [t for name in servers for t in registry[name].get("denied", ())]


def _run_scry_script(script_name: str, params: dict) -> dict:
    """Invoke a global scry_script atom directly (no MCP round-trip).

    Scripts live at agent/drivers/@local/scry/scripts/<name>.py.
    Each exports `run(db, params) -> dict`. We call with db=None since
    the global worktree scripts only use subprocess, never the DB.
    """
    script_path = (
        PROJECT_ROOT / "agent" / "drivers" / "@local" / "scry" / "scripts"
        / f"{script_name}.py"
    )
    if not script_path.exists():
        return {"error": f"script_not_found: {script_name}"}
    try:
        spec = importlib.util.spec_from_file_location(
            f"scry_script_{script_name}", str(script_path)
        )
        if spec is None or spec.loader is None:
            return {"error": f"could not load spec for {script_name}"}
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)  # type: ignore[attr-defined]
        return mod.run(None, params)
    except Exception as e:
        return {"error": f"script execution error: {e}"}


def _commit_msg_hook_repos() -> list[Path]:
    """The repos a wake commits into: its project, and with two roots also
    the instance and the code repo."""
    repos = [REFLECT_PROJECT_ROOT]
    code = code_root()
    # A code root that is no checkout (site-packages) may sit inside some
    # other project's git tree; leave that one alone.
    if code != PROJECT_ROOT.resolve() and (code / ".git").exists():
        repos += [r for r in (PROJECT_ROOT, code) if r not in repos]
    return repos


def _ensure_commit_msg_hook() -> None:
    for repo in _commit_msg_hook_repos():
        _ensure_commit_msg_hook_in(repo)


def _ensure_commit_msg_hook_in(repo: Path) -> None:
    """Install the reflect commit-msg hook in *repo* if not already present.

    The hook appends a Wake-Id trailer to every git commit made within
    a reflect wake. It reads REFLECT_TRACK, REFLECT_WAKE_ID, and
    REFLECT_AUTHOR_MODE from the process environment — so it fires only
    on reflect commits, not on human commits.

    Mode names (set via REFLECT_AUTHOR_MODE, resolved from reflect.env):
      originator-coauthor  — track primary; originator Co-authored-by
      track-only           — track sole author, no Co-authored-by
      track-coauthor       — originator primary; track Co-authored-by
      originator-only      — originator sole author, track invisible

    Idempotent: if the hook already contains the v7 reflect marker, it
    is left unchanged. Older reflect hooks (v1-v6) are replaced. If a
    non-reflect hook already exists, we skip with a warning.
    """
    try:
        # Phase 1: install in the track's resolved project repo, not the
        # orchestrator. Without this, cross-project tracks (scryspec-worker
        # writing into scryspec-landing, etc.) commit into a repo with no
        # hook installed and their commits drop the Wake-Id trailer,
        # breaking Entry 0018 auditability for every cross-project track.
        git_dir_result = subprocess.run(
            ["git", "rev-parse", "--git-dir"],
            capture_output=True, text=True,
            cwd=str(repo), timeout=5,
        )
        if git_dir_result.returncode != 0:
            return  # Not a git repo; skip silently.

        git_dir_str = git_dir_result.stdout.strip()
        git_dir = (
            Path(git_dir_str)
            if Path(git_dir_str).is_absolute()
            else repo / git_dir_str
        )
        hooks_dir = git_dir / "hooks"
        hooks_dir.mkdir(parents=True, exist_ok=True)
        hook_path = hooks_dir / "commit-msg"

        _HOOK_MARKER = "# reflect-attribution-hook-v7"
        _OLD_MARKERS = (
            "# reflect-attribution-hook-v1",
            "# reflect-attribution-hook-v2",
            "# reflect-attribution-hook-v3",
            "# reflect-attribution-hook-v4",
            "# reflect-attribution-hook-v5",
            "# reflect-attribution-hook-v6",
        )

        if hook_path.exists():
            try:
                existing = hook_path.read_text()
                if _HOOK_MARKER in existing:
                    return  # v7 already installed; nothing to do.
                old_match = next(
                    (m for m in _OLD_MARKERS if m in existing), None
                )
                if old_match is None:
                    # Non-reflect hook — don't overwrite; warn instead.
                    print(
                        "⚠️  commit-msg hook exists without reflect marker — "
                        "trailers will not be injected; chain manually if needed",
                        file=sys.stderr,
                    )
                    return
                # Old version found — fall through to replace with v6.
                old_ver = old_match.split("-v")[-1]
                print(
                    f"   commit-msg hook: upgrading v{old_ver} → v7 "
                    "(4-mode authorship: reflect.env REFLECT_AUTHOR_MODE)",
                    file=sys.stderr,
                )
            except Exception:
                pass

        hook_script = (
            "#!/bin/sh\n"
            f"{_HOOK_MARKER}\n"
            "# Do not remove the marker line above.\n"
            "# Reads REFLECT_TRACK, REFLECT_WAKE_ID, REFLECT_AUTHOR_MODE.\n"
            "# No-op when REFLECT_TRACK/REFLECT_WAKE_ID are absent.\n"
            "#\n"
            "# Mode is set from reflect.env (REFLECT_AUTHOR_MODE key):\n"
            "#   track-only           — Wake-Id only (track sole author)\n"
            "#   originator-coauthor  — track is author; add originator Co-authored-by\n"
            "#   track-coauthor       — originator is author; add track Co-authored-by\n"
            "#   originator-only      — originator sole author; Wake-Id only\n"
            "\n"
            'TRACK="${REFLECT_TRACK:-}"\n'
            'WAKE_ID="${REFLECT_WAKE_ID:-}"\n'
            'AUTHOR_MODE="${REFLECT_AUTHOR_MODE:-originator-coauthor}"\n'
            "\n"
            'if [ -z "$TRACK" ] || [ -z "$WAKE_ID" ]; then\n'
            "    exit 0\n"
            "fi\n"
            "\n"
            "# Add Wake-Id trailer if not already present (all modes).\n"
            'grep -q "^Wake-Id:" "$1" || \\\n'
            '    git interpret-trailers --in-place \\\n'
            '        --trailer "Wake-Id: ${TRACK}/${WAKE_ID}" "$1"\n'
            "\n"
            "# The install that ran the wake (split design 18.3).\n"
            'if [ -n "${REFLECT_INSTALL_ID:-}" ]; then\n'
            '    grep -q "^Wake-Install:" "$1" || \\\n'
            '        git interpret-trailers --in-place \\\n'
            '            --trailer "Wake-Install: ${REFLECT_INSTALL_ID}" "$1"\n'
            "fi\n"
            "\n"
            "# originator-coauthor: track is primary; add Co-authored-by for originator.\n"
            'if [ "$AUTHOR_MODE" = "originator-coauthor" ]; then\n'
            '    ORI_NAME="$(git config user.name 2>/dev/null)"\n'
            '    ORI_EMAIL="$(git config user.email 2>/dev/null)"\n'
            '    if [ -n "$ORI_NAME" ] && [ -n "$ORI_EMAIL" ]; then\n'
            '        CO="Co-authored-by: ${ORI_NAME} <${ORI_EMAIL}>"\n'
            '        grep -qF "$CO" "$1" || \\\n'
            '            git interpret-trailers --in-place --trailer "$CO" "$1"\n'
            "    fi\n"
            "fi\n"
            "\n"
            "# track-coauthor: originator is primary; add Co-authored-by for the track.\n"
            'if [ "$AUTHOR_MODE" = "track-coauthor" ]; then\n'
            '    CO="Co-authored-by: ${TRACK} <${TRACK}@reflecttech.ai>"\n'
            '    grep -qF "$CO" "$1" || \\\n'
            '        git interpret-trailers --in-place --trailer "$CO" "$1"\n'
            "fi\n"
            "\n"
            "exit 0\n"
        )

        hook_path.write_text(hook_script)
        hook_path.chmod(0o755)
        print(
            f"   commit-msg hook installed: "
            f"{_display_path(hook_path)}",
            file=sys.stderr,
        )
    except Exception as exc:
        print(
            f"⚠️  commit-msg hook setup failed (non-fatal): {exc}",
            file=sys.stderr,
        )




def _advance_last_known_good(project_root: Path) -> None:
    """Advance the reflect/last-known-good branch ref to current HEAD.

    Call this after promoting a sandbox runtime change so the rollback
    shim (bin/reflect-wake) never rolls back to stale state.
    """
    try:
        result = subprocess.run(
            ["git", "branch", "-f", "reflect/last-known-good", "HEAD"],
            cwd=str(project_root),
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(
                f"⚠️  advance last-known-good failed: {result.stderr.strip()}",
                file=sys.stderr,
            )
        else:
            head_sha = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                cwd=str(project_root),
            ).decode().strip()
            print(f"   last-known-good → {head_sha}", file=sys.stderr)
    except Exception as e:
        print(f"⚠️  advance last-known-good exception: {e}", file=sys.stderr)




async def _receive_with_stall_timeout(client, stall_seconds: float):
    """Yield messages from client.receive_messages() with a per-message stall timeout.

    If no message arrives within stall_seconds, raises asyncio.TimeoutError.
    Caller catches this and sets early_break_reason='stall' before the exception
    propagates to the outer finally (which emits wake.failed).
    """
    aiter = client.receive_messages().__aiter__()
    while True:
        try:
            msg = await asyncio.wait_for(aiter.__anext__(), timeout=stall_seconds)
        except StopAsyncIteration:
            break
        except asyncio.TimeoutError:
            raise asyncio.TimeoutError(
                f"no SDK message in {stall_seconds:.0f}s — subprocess may be hung"
            )
        yield msg


async def _hold_while_paused(pause_file: Path, wake_id: str) -> str | None:
    """Hold a wake while *pause_file* exists; return why it stopped, or None.

    The message loop of ``_run_wake`` calls this when it finds
    ``pause.requested`` between two SDK messages. The process stays
    alive and polls once a second.

    Returns None when the file was removed (``reflect wake resume``): the
    wake goes on. Returns the early-break reason when ``stop.requested``
    appeared during the hold: the caller leaves the message loop.

    status.yaml: ``mark_paused`` before the hold, ``mark_resumed`` after
    it. The resume write sets the state and nothing else. It is not
    ``mark_running``: that is the writer for the start of a wake, and it
    would give the wake a new started_at and clear its focus, plan,
    blocked_on and progress (architect request 564db8b2, 2026-12-17).
    A failed write is one stderr line; the wake goes on.
    """
    print(f"⏸  paused [{REFLECT_TRACK}] — waiting for `reflect wake resume {REFLECT_TRACK}`", file=sys.stderr)
    try:
        mark_paused(REFLECT_TRACK, wake_id)
    except Exception as _pe:
        print(f"⚠️  mark_paused failed (non-fatal): {_pe}", file=sys.stderr)
    try:
        emit_event("track.paused", track=REFLECT_TRACK, wake_id=wake_id, payload={})
    except Exception:
        pass

    while True:
        await asyncio.sleep(1)
        # Stop check inside pause loop
        _stop_inner = TRACK_DIR / "stop.requested"
        if _stop_inner.exists():
            try:
                _stop_inner.unlink()
            except FileNotFoundError:
                pass
            return "stop requested while paused"
        if not pause_file.exists():
            # Resume signal received
            break

    # Resumed normally
    print(f"▶  resumed [{REFLECT_TRACK}]", file=sys.stderr)
    try:
        mark_resumed(REFLECT_TRACK)
    except Exception as _re:
        print(f"⚠️  mark_resumed failed (non-fatal): {_re}", file=sys.stderr)
    try:
        emit_event("track.running", track=REFLECT_TRACK, wake_id=wake_id, payload={
            "pid": os.getpid(),
        })
    except Exception:
        pass
    return None


def _get_git_head() -> str | None:
    """Return current git HEAD SHA, or None on failure."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True,
            cwd=str(PROJECT_ROOT), timeout=5,
        )
        return result.stdout.strip() if result.returncode == 0 else None
    except Exception:
        return None


def _capture_version_stamps(track: str) -> tuple[str, str, str]:
    """S-BMK4: Capture (reflect_commit, reflect_version_tag, wake_md_git_sha)
    at wake-start.

    Runs all git commands in the reflect project root.  On any failure
    (non-zero exit, timeout, FileNotFoundError, etc.), sets the field to
    "unknown" and prints a warning — the wake is NOT aborted.

    Returns:
        (reflect_commit, reflect_version_tag, wake_md_git_sha)
    """
    root = str(PROJECT_ROOT)

    # reflect_commit: short HEAD SHA
    reflect_commit = "unknown"
    try:
        r = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, cwd=str(code_root()), timeout=5,
        )
        # A wheel install has no .git of its own; git would answer for
        # whatever repo holds site-packages.
        if r.returncode == 0 and r.stdout.strip() and (code_root() / ".git").exists():
            reflect_commit = r.stdout.strip()
        else:
            print(
                f"⚠️  S-BMK4: git rev-parse --short HEAD failed "
                f"(rc={r.returncode}); reflect_commit=unknown",
                file=sys.stderr,
            )
    except Exception as e:
        print(f"⚠️  S-BMK4: reflect_commit capture failed: {e}", file=sys.stderr)

    # reflect_version_tag: the running reflect version (unit H — one source
    # shared with the planner's estimate stamp). The last git tag was stale
    # (releases are not tagged). INV-BMK4-VERSION-TAG-FALLBACK: never
    # "unknown" when the commit is known — fall back to reflect_commit.
    from agent.lib.version import UNKNOWN as _V_UNKNOWN, running_version
    reflect_version_tag = running_version()
    if reflect_version_tag == _V_UNKNOWN:
        print(
            "⚠️  S-BMK4: running reflect version unreadable; "
            "falling back to reflect_commit",
            file=sys.stderr,
        )
        reflect_version_tag = reflect_commit

    # wake_md_git_sha: short SHA of last commit touching the track's wake.md
    wake_md_git_sha = "unknown"
    try:
        wake_md_rel = f"agent/runtime/tracks/{track}/wake.md"
        r = subprocess.run(
            ["git", "log", "--format=%h", "-1", wake_md_rel],
            capture_output=True, text=True, cwd=root, timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            wake_md_git_sha = r.stdout.strip()
        else:
            print(
                f"⚠️  S-BMK4: git log for {wake_md_rel} returned empty "
                f"(rc={r.returncode}); wake_md_git_sha=unknown",
                file=sys.stderr,
            )
    except Exception as e:
        print(f"⚠️  S-BMK4: wake_md_git_sha capture failed: {e}", file=sys.stderr)

    return reflect_commit, reflect_version_tag, wake_md_git_sha


def _print_artifact_summary(
    wake_id: str,
    track: str,
    files_written: "list[tuple[str, str]]",
    inbox_sent: "list[tuple[str, str]]",
    wake_start_sha: "str | None",
) -> None:
    """Print a wake-end artifact summary to stdout.

    Lists every file written/edited, every inbox message sent, every commit
    made, and the wake report path. Substrate-enforced: the agent cannot skip
    or modify this output. Prints to stdout (not stderr) so it's easy to
    capture separately from the live event stream.

    Format:
        === ARTIFACTS — <track> wake <wake_id> ===
        Files written: ...
        Commits: ...
        Inbox sent: ...
        Wake report: ...
        === END ARTIFACTS ===
    """
    import re as _re

    # Partition written files into wake-report files vs everything else.
    # Wake report pattern: agent/runtime/tracks/<t>/reports/*-wake-*.md
    # (agent/reports/*-wake-*.md is the legacy path; warn if seen)
    report_files: list[tuple[str, str]] = []
    non_report_files: list[tuple[str, str]] = []
    stray_report_files: list[str] = []
    for path, tool in files_written:
        if "/agent/runtime/tracks/" in path and "/reports/" in path and "-wake-" in path and path.endswith(".md"):
            report_files.append((path, tool))
        elif "/agent/reports/" in path and "-wake-" in path and path.endswith(".md"):
            # Written to the legacy central path — flag as stray
            stray_report_files.append(path)
            report_files.append((path, tool))
        else:
            non_report_files.append((path, tool))

    # Commits made during this wake.
    commits: list[str] = []
    if wake_start_sha:
        try:
            result = subprocess.run(
                ["git", "log", f"{wake_start_sha}..HEAD", "--oneline"],
                capture_output=True, text=True,
                cwd=str(PROJECT_ROOT), timeout=10,
            )
            if result.returncode == 0:
                commits = [ln for ln in result.stdout.strip().splitlines() if ln]
        except Exception:
            pass

    # Build output lines
    lines: list[str] = [f"=== ARTIFACTS — {track} wake {wake_id} ===", ""]

    if non_report_files:
        lines.append("Files written:")
        for path, tool in non_report_files:
            lines.append(f"  {path} ({tool})")
    else:
        lines.append("Files written: (none)")

    lines.append("")

    if commits:
        lines.append("Commits:")
        for c in commits:
            lines.append(f"  {c}")
    else:
        lines.append("Commits: (none)")

    lines.append("")

    if inbox_sent:
        lines.append("Inbox sent:")
        for recipient, path in inbox_sent:
            lines.append(f"  → {recipient}: {path}")
    else:
        lines.append("Inbox sent: (none)")

    lines.append("")

    if report_files:
        lines.append("Wake report:")
        for path, _ in report_files:
            lines.append(f"  {path}")
    else:
        lines.append("Wake report: (none)")

    if stray_report_files:
        lines.append("")
        lines.append("WARN: stray wake report written to agent/reports/ — should be")
        lines.append("  agent/runtime/tracks/<track>/reports/. Move after this wake:")
        for path in stray_report_files:
            lines.append(f"  {path}")

    lines.append("")
    lines.append("=== END ARTIFACTS ===")

    # stdout intentionally — separate from the stderr event stream so the
    # originator can capture artifacts independently of the live log.
    print("\n".join(lines))


def _count_remaining_work() -> int:
    """Count pending inbox messages + open followups for THIS instance.

    Same semantics and same dirs as _apply_backlog_override (both call
    _count_backlog(_own_state_dir())) — used by the work-produced guard
    to decide whether a check-back wake is warranted after work was shipped.
    """
    pending_originator, pending_followup = _count_backlog(_own_state_dir())
    return pending_originator + pending_followup


def _apply_work_produced_guard(start_head: str | None) -> None:
    """Force next-wake to check-back if this wake made commits AND remaining work exists.

    Gated on remaining queue (refined from unconditional HEAD-change guard):
      - Work produced AND remaining > 0 → fire in 60s (if not already more urgent).
      - Work produced AND remaining == 0 → track has fully drained; respect sleep.
      - No work produced (HEAD unchanged) → always a no-op.

    The backlog-override runs before this and sets immediate (now-1) when
    followups are pending, so we defer to its timestamp rather than overriding
    with a later one.
    """
    if start_head is None:
        return  # Can't compare; skip guard
    end_head = _get_git_head()
    if end_head is None or end_head == start_head:
        return  # No commits this wake; no override

    remaining = _count_remaining_work()
    if remaining == 0:
        # Queue empty — track has fully drained. Let the agent's sleep choice stand.
        print(
            f"✅ work-produced-guard [{REFLECT_TRACK}]: HEAD {start_head[:8]}→{end_head[:8]}"
            f" but queue empty — natural cadence",
            file=sys.stderr,
        )
        return

    # Remaining > 0: guarantee a check-back wake.
    # _apply_backlog_override already ran and may have set immediate (now-1).
    # Don't override with a later timestamp — defer when already more urgent.
    now = int(time.time())
    override_ts = now + 60  # 60s — fast follow-up, not truly immediate

    if NEXT_WAKE_BY.exists():
        try:
            current_ts = int(NEXT_WAKE_BY.read_text().strip())
            if current_ts <= now:
                # Backlog-override already set immediate; don't worsen it.
                print(
                    f"⚡ work-produced-guard [{REFLECT_TRACK}]: HEAD {start_head[:8]}→{end_head[:8]}"
                    f", remaining={remaining} — backlog-override already immediate, deferring",
                    file=sys.stderr,
                )
                return
        except ValueError:
            pass

    tmp = NEXT_WAKE_BY.parent / f".next-wake-by-wpg.tmp.{os.getpid()}"
    try:
        tmp.write_text(f"{override_ts}\n")
        os.replace(str(tmp), str(NEXT_WAKE_BY))
    except Exception as exc:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            NEXT_WAKE_BY.write_text(f"{override_ts}\n")
        except Exception:
            pass
        print(
            f"⚠️  work-produced-guard: atomic rename failed ({exc}), used fallback",
            file=sys.stderr,
        )
    print(
        f"⚡ work-produced-guard [{REFLECT_TRACK}]: HEAD {start_head[:8]}→{end_head[:8]}"
        f", remaining={remaining} → next-wake in 60s",
        file=sys.stderr,
    )


# ---------------------------------------------------------------------------
# Dormant wake detection + exponential backoff (Layer 2 noop-loop fix)
# See agent/design/dormant-wake-detection.md for the full diagnosis.
# ---------------------------------------------------------------------------

# Paths considered runtime-bookkeeping; writes to these do NOT count as
# "external effect" for dormancy classification.  The list lives in
# agent/lib/dormant.py as a single source of truth so that the S1gp
# output-progress derivation (k_acceptance.py FR4) consults the same
# fragments without a parallel copy (spec.acceptance-criteria~3d347b94
# FR4 DR3). Additions go into agent/lib/dormant.py, not here.
from agent.lib.dormant import BOOKKEEPING_FRAGMENTS as _BOOKKEEPING_FRAGMENTS

# Dormant grace period: don't start backing off until this many consecutive
# dormant wakes have been observed.  Allows a short "nothing today" rhythm
# (e.g. inbox lands one minute after a dormant check) without penalty.
_DORMANT_GRACE_WAKES = 3

# Backoff parameters (FR3.1 — named module-level constants for tunability).
_DORMANT_BASE_SECONDS = 120   # 2 minutes at first backoff step
_DORMANT_CAP_SECONDS  = 3600  # 1 hour max (normative per spec, tied to DP horizon)
_DORMANT_MULTIPLIER   = 2     # exponential ratio between steps


def _cb_write_counter_atomic(track_dir: Path, value: int) -> None:
    """FR5 / INV-ATOMIC-COUNTER: atomically write dormant-count.txt.

    Writes to a temp file in the same directory then os.replace to prevent
    torn writes on crash.  Raises on failure — callers handle the exception,
    log it, and fall back to default cadence (INV-COUNTER-FAILURE-LIVENESS).
    Mirrors the pattern used by S1 (_dp_write_skip_count in agent/lib/tick.py).
    """
    counter_file = track_dir / "dormant-count.txt"
    tmp = track_dir / f"dormant-count.txt.tmp.{os.getpid()}"
    tmp.write_text(f"{value}\n", encoding="utf-8")
    os.replace(str(tmp), str(counter_file))


def _cb_inbox_reset_trigger(track_dir: Path, counter_mtime: float) -> bool:
    """FR4.1: True if inbox/ has a direct .md child with mtime > counter_mtime.

    Only checks files directly in inbox/ (not subdirectories like .consumed/).
    Per spec: the counter's mtime is the 'last CB increment' reference timestamp.
    """
    inbox_dir = track_dir / "inbox"
    if not inbox_dir.exists():
        return False
    try:
        for p in inbox_dir.glob("*.md"):
            if p.is_file() and p.stat().st_mtime > counter_mtime:
                return True
    except OSError:
        pass
    return False


def _cb_followup_reset_trigger(track_dir: Path, counter_mtime: float) -> bool:
    """FR4.2: True if followup/ or followup/.completed/ gained a .md newer than counter_mtime.

    Checks:
    - followup/*.md (direct children only, excludes .completed/ and blocked-on-trigger/)
    - followup/.completed/*.md (work completed since last CB increment)
    """
    followup_dir = track_dir / "followup"
    if not followup_dir.exists():
        return False
    try:
        for p in followup_dir.glob("*.md"):
            if p.is_file() and p.stat().st_mtime > counter_mtime:
                return True
        completed_dir = followup_dir / ".completed"
        if completed_dir.exists():
            for p in completed_dir.glob("*.md"):
                if p.is_file() and p.stat().st_mtime > counter_mtime:
                    return True
    except OSError:
        pass
    return False


def _is_wake_dormant(
    wake_start_sha: "str | None",
    artifact_files: "list[tuple[str, str]]",
    artifact_inbox_sent: "list[tuple[str, str]]",
) -> bool:
    """Return True if this wake produced zero external effect.

    A wake is dormant when all three hold:
      1. No git commits were made (HEAD unchanged).
      2. No inbox messages were sent to other tracks.
      3. Every Write/Edit artifact is a runtime-bookkeeping path.

    This matches the output-based dormant definition in
    design.dormant-wake-detection~cd9f495c.  The bookkeeping exclusion
    list (_BOOKKEEPING_FRAGMENTS) covers: the wake report, heartbeat.log,
    events.jsonl, and everything under agent/runtime/.
    """
    # Criterion 1: no commits
    end_head = _get_git_head()
    if wake_start_sha is not None and end_head is not None:
        if end_head != wake_start_sha:
            return False

    # Criterion 2: no inbox messages sent
    if artifact_inbox_sent:
        return False

    # Criterion 3: no non-bookkeeping file writes
    for abs_fp, _ in artifact_files:
        is_bookkeeping = any(frag in abs_fp for frag in _BOOKKEEPING_FRAGMENTS)
        if not is_bookkeeping:
            return False

    return True


def _apply_dormant_backoff(
    is_dormant: bool,
    *,
    p9_fired: bool = False,
    explicit_next_wake_passed: bool = False,
) -> None:
    """Apply exponential backoff to next-wake-by on consecutive dormant wakes.

    Conforms to spec.dormant-cadence-backoff~9c9e41e7.

    Maintains a per-instance counter in _own_state_dir()/dormant-count.txt (atomic
    writes via temp+os.replace per FR5 / INV-ATOMIC-COUNTER).

    FR7: p9_fired=True means P9 backlog override fired; CB does not execute.
    FR8: explicit_next_wake_passed=True means the agent passed an explicit
         next_wake_in_seconds (including 0 / pause sentinel); CB does not
         execute. The pause sentinel leaves next-wake-by.timestamp unwritten,
         per D-CB-7 / tools.py delta>0 guard; CB MUST NOT introduce a write.
         This is the exit-metadata field named ``explicit_next_wake_passed``
         per spec.dormant-cadence-backoff~9c9e41e7 D-CB-6 / FR6 step 3.

    FR3: On dormant wake past grace, clamps next-wake-by upward using:
         min(base × multiplier^step, cap)  →  2m → 4m → 8m → 16m → 32m → 1h.
    FR4: Three reset triggers (any one fires a reset to counter=0, now+60):
         FR4.1  inbox-arrival  — a .md in inbox/ is newer than the counter's mtime.
         FR4.2  followup-mutation — a .md in followup/ or followup/.completed/
                is newer than the counter's mtime.
         FR4.3  substantive-work — the wake itself was not dormant (is_dormant=False).
    FR5: Counter-write failure → log + fall back to default cadence (now+60),
         NOT the lengthened value (INV-COUNTER-FAILURE-LIVENESS).
    """
    # FR7 / FR8 — CB must not execute in either branch.
    if p9_fired:
        print(
            f"😴 dormant-backoff [{REFLECT_TRACK}]: P9 backlog override fired — CB skipped",
            file=sys.stderr,
        )
        return
    if explicit_next_wake_passed:
        print(
            f"😴 dormant-backoff [{REFLECT_TRACK}]: explicit next_wake_in_seconds passed"
            f" — CB skipped (INV-EXPLICIT-SLEEP-WINS)",
            file=sys.stderr,
        )
        return

    # Per-instance: n>=1 keeps its own counter and watches only its own
    # inbox/followup, so instance 0's activity neither resets nor bumps it.
    cb_dir = _own_state_dir()
    dormant_count_file = cb_dir / "dormant-count.txt"

    # FR5: read current consecutive count (missing/non-integer → 0).
    try:
        count = int(dormant_count_file.read_text().strip())
    except Exception:
        count = 0

    # FR4 — detect reset triggers BEFORE acting on the counter.
    # The counter's mtime is the 'last CB increment' reference timestamp.
    # If the file is absent, counter_mtime=0.0 (any existing inbox/followup wins).
    try:
        counter_mtime = dormant_count_file.stat().st_mtime
    except OSError:
        counter_mtime = 0.0

    substantive_reset = not is_dormant                                     # FR4.3
    inbox_reset       = _cb_inbox_reset_trigger(cb_dir, counter_mtime)  # FR4.1
    followup_reset    = _cb_followup_reset_trigger(cb_dir, counter_mtime)  # FR4.2
    any_reset_trigger = substantive_reset or inbox_reset or followup_reset

    now = int(time.time())

    if any_reset_trigger:
        # FR4 reset: counter → 0, timestamp → now+60 (FR1 "Reset to floor").
        counter_ok = True
        try:
            _cb_write_counter_atomic(cb_dir, 0)
        except Exception as exc:
            counter_ok = False
            print(
                f"⚠️  dormant-backoff [{REFLECT_TRACK}]: counter-write failed on reset"
                f" ({exc}) — falling back to default cadence",
                file=sys.stderr,
            )

        # Write default cadence regardless of counter-write outcome.
        reset_ts = now + 60
        tmp_ts = NEXT_WAKE_BY.parent / f".next-wake-by-dormant.tmp.{os.getpid()}"
        try:
            tmp_ts.write_text(f"{reset_ts}\n")
            os.replace(str(tmp_ts), str(NEXT_WAKE_BY))
        except Exception as exc:
            try:
                tmp_ts.unlink(missing_ok=True)
            except Exception:
                pass
            print(
                f"⚠️  dormant-backoff [{REFLECT_TRACK}]: timestamp-write failed on reset ({exc})",
                file=sys.stderr,
            )

        if counter_ok:
            trigger_label = (
                "substantive" if substantive_reset
                else ("inbox-arrival" if inbox_reset else "followup-mutation")
            )
            print(
                f"✅ dormant-backoff [{REFLECT_TRACK}]: reset to default cadence"
                f" (was {count} consecutive dormant wake(s), trigger={trigger_label})",
                file=sys.stderr,
            )
        return

    # Dormant wake, no reset trigger — increment counter (FR3).
    new_count = count + 1
    counter_write_failed = False
    try:
        _cb_write_counter_atomic(cb_dir, new_count)
    except Exception as exc:
        counter_write_failed = True
        print(
            f"⚠️  dormant-backoff [{REFLECT_TRACK}]: counter-write failed"
            f" (count {count}→{new_count}, error={exc})"
            f" — falling back to default cadence (INV-COUNTER-FAILURE-LIVENESS)",
            file=sys.stderr,
        )

    # FR3.1 grace: no timestamp action for the first _DORMANT_GRACE_WAKES wakes.
    if new_count <= _DORMANT_GRACE_WAKES:
        print(
            f"😴 dormant-backoff [{REFLECT_TRACK}]: dormant wake #{new_count}"
            f" (grace {new_count}/{_DORMANT_GRACE_WAKES}, no backoff yet)",
            file=sys.stderr,
        )
        return

    # INV-COUNTER-FAILURE-LIVENESS: counter uncertain → default cadence, not lengthened.
    if counter_write_failed:
        default_ts = now + 60
        tmp_ts = NEXT_WAKE_BY.parent / f".next-wake-by-dormant.tmp.{os.getpid()}"
        try:
            tmp_ts.write_text(f"{default_ts}\n")
            os.replace(str(tmp_ts), str(NEXT_WAKE_BY))
        except Exception as exc2:
            try:
                tmp_ts.unlink(missing_ok=True)
            except Exception:
                pass
            print(
                f"⚠️  dormant-backoff [{REFLECT_TRACK}]: timestamp-write also failed ({exc2})",
                file=sys.stderr,
            )
        return

    # FR3: compute backoff — min(base × multiplier^step, cap).
    step = new_count - _DORMANT_GRACE_WAKES - 1  # 0-indexed after grace
    backoff_seconds = min(
        _DORMANT_BASE_SECONDS * (_DORMANT_MULTIPLIER ** step),
        _DORMANT_CAP_SECONDS,
    )

    # FR8 / D-CB-7: if next-wake-by absent, agent issued pause sentinel — no write.
    if not NEXT_WAKE_BY.exists():
        print(
            f"😴 dormant-backoff [{REFLECT_TRACK}]: dormant wake #{new_count}"
            f", backoff={backoff_seconds}s — agent paused, no next-wake-by to clamp",
            file=sys.stderr,
        )
        return

    try:
        current_ts = int(NEXT_WAKE_BY.read_text().strip())
    except (ValueError, OSError):
        return

    # FR3 clamp-up rule: CB lengthens only — never shortens an explicit longer schedule.
    clamped_ts = now + backoff_seconds
    if clamped_ts <= current_ts:
        print(
            f"😴 dormant-backoff [{REFLECT_TRACK}]: dormant wake #{new_count}"
            f", backoff={backoff_seconds}s — next-wake-by already >= floor, no change",
            file=sys.stderr,
        )
        return

    tmp_ts = NEXT_WAKE_BY.parent / f".next-wake-by-dormant.tmp.{os.getpid()}"
    try:
        tmp_ts.write_text(f"{clamped_ts}\n")
        os.replace(str(tmp_ts), str(NEXT_WAKE_BY))
    except Exception as exc:
        try:
            tmp_ts.unlink(missing_ok=True)
        except Exception:
            pass
        print(
            f"⚠️  dormant-backoff [{REFLECT_TRACK}]: timestamp-write failed ({exc})",
            file=sys.stderr,
        )
        return

    print(
        f"😴 dormant-backoff [{REFLECT_TRACK}]: dormant wake #{new_count}"
        f", backoff={backoff_seconds}s"
        f" (was {current_ts - now}s → now {backoff_seconds}s)",
        file=sys.stderr,
    )


def _write_sleep_next_wake_by(
    sleep_next_wake_seconds: int | None,
    ended_at: int,
) -> None:
    """Write NEXT_WAKE_BY with the agent's sleep_tool choice (atomic).

    Bug fix (v0.4.99): the sleep tool's ``next_wake_in_seconds`` parameter
    is documented as the atomic way to schedule the next wake. Prior to
    this helper, the wake-exit handler computed ``next_at_ts`` only for
    the ``wake.scheduled`` event payload — it never wrote the value to
    ``<track>/next-wake-by.timestamp``. The dispatcher reads that file to
    decide when a track is due; without it, the dispatcher treats the
    track as unscheduled and fires on the next eligible tick. Tracks
    calling ``sleep(next_wake_in_seconds=N>0)`` with no actionable backlog
    silently re-fired every ~60s instead of sleeping for ``N`` seconds.

    Reported by crimes-worker (followup
    2026-05-21T11-03-31Z) after observing the misfire across two
    consecutive at-rest wakes. Also surfaced earlier in
    ``report.trading-sleep-tool-next-wake-by-probe~141d29c3``.

    Behavior:
    - ``sleep_next_wake_seconds`` ``None`` or ``<= 0`` → no-op. ``0`` is
      the pause sentinel; the file stays absent and the dispatcher pauses
      until an external signal arrives.
    - ``> 0`` → write ``ended_at + sleep_next_wake_seconds`` to
      ``NEXT_WAKE_BY`` via temp-file + ``os.replace`` (atomic). Falls
      back to direct ``write_text`` on rename failure.

    Ordering note: this runs BEFORE ``_apply_cadence_floor``,
    ``_apply_backlog_override``, ``_apply_work_produced_guard``, and
    ``_apply_dormant_backoff`` in the wake-exit ``finally`` block. Those
    override paths layer on top and can clamp the timestamp earlier
    (e.g. backlog → immediate) or later (e.g. dormant-backoff → upward
    clamp). The agent's sleep choice is the baseline; the overrides
    enforce substrate-level policy.

    Never raises — the substrate must exit cleanly even if the disk is
    full. Failures log to stderr and the wake proceeds.
    """
    if sleep_next_wake_seconds is None or sleep_next_wake_seconds <= 0:
        return
    target_ts = ended_at + sleep_next_wake_seconds
    tmp = NEXT_WAKE_BY.parent / f".next-wake-by-sleep.tmp.{os.getpid()}"
    try:
        tmp.write_text(f"{target_ts}\n")
        os.replace(str(tmp), str(NEXT_WAKE_BY))
        print(
            f"💤 sleep-next-wake-by [{REFLECT_TRACK}]: "
            f"wrote {target_ts} (+{sleep_next_wake_seconds}s)",
            file=sys.stderr,
        )
        return
    except Exception as exc:
        try:
            tmp.unlink(missing_ok=True)
        except Exception:
            pass
        try:
            NEXT_WAKE_BY.write_text(f"{target_ts}\n")
            print(
                f"⚠️  sleep-next-wake-by: atomic rename failed ({exc}); "
                f"used fallback write_text",
                file=sys.stderr,
            )
        except Exception as exc2:
            print(
                f"⚠️  sleep-next-wake-by: write failed ({exc2}); "
                f"agent sleep value lost — dispatcher will fire on next tick",
                file=sys.stderr,
            )


def _log_system_prompt_hash(wake_id: str, transcript_dir: Path, text: str) -> None:
    """Record the sha256 of this wake's system prompt.

    The prompt cache hits across wakes of a track only while their system
    prompts are the same bytes. The hash goes three places: stderr (the
    wake log), ``system-prompt.sha256`` beside ``system-prompt.md`` in
    the wake folder, and one JSON line in
    ``agent/runtime/wakes/system-prompt-hashes.jsonl``, so drift shows
    as more than one hash per track in one file. Never raises.
    """
    try:
        digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
        print(
            f"system_prompt_hash={digest} chars={len(text)}",
            file=sys.stderr,
        )
        (transcript_dir / "system-prompt.sha256").write_text(f"{digest}\n")
        line = json.dumps(
            {
                "at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "wake_id": wake_id,
                "track": REFLECT_TRACK,
                "instance": REFLECT_INSTANCE,
                "system_prompt_hash": digest,
                "chars": len(text),
            }
        )
        with open(WAKES_DIR / "system-prompt-hashes.jsonl", "a") as fh:
            fh.write(line + "\n")
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️  system prompt hash log failed (non-fatal): {exc}", file=sys.stderr)


async def _planner_model_pick(configured: str, wake_id: str):
    """The planner's model pick for this wake, or None. Never raises and
    never waits more than 50 s. The call runs in a thread because the
    LLM helper refuses to run inside an event loop.
    REFLECT_DISABLE_WAKE_MODEL_PICK=1 turns the pick off entirely (the
    tests set it; so may an operator)."""
    if os.environ.get("REFLECT_DISABLE_WAKE_MODEL_PICK", "").strip() in (
            "1", "true", "yes", "on"):
        return None
    try:
        from agent.lib.wake_model_pick import pick_wake_model
        return await asyncio.wait_for(asyncio.to_thread(
            pick_wake_model, root=PROJECT_ROOT, track_dir=TRACK_DIR,
            track=REFLECT_TRACK, n=REFLECT_INSTANCE, wake_id=wake_id,
            instance_dir=INSTANCE_DIR, configured=configured), timeout=50)
    except Exception as exc:  # noqa: BLE001
        print(f"⚠️  wake model pick failed (non-fatal): {exc!r}",
              file=sys.stderr)
        return None


def _repair_docs_link() -> None:
    """Wake boot: repair a stale `agent/reflect-docs` link (an upgrade
    that moved the install path).  A readlink per link, no scry call
    unless a link differs; never fails the wake."""
    try:
        from agent.cli.ops.docs_index import boot_repair

        res = boot_repair(PROJECT_ROOT)
        if res is not None:
            print(f"reflect-docs link was stale: reflect docs index -> "
                  f"{res['status']}", file=sys.stderr)
    except Exception:  # noqa: BLE001
        pass


async def _run_wake() -> int:
    started_at = int(time.time())
    _repair_docs_link()  # Re-point agent/reflect-docs if the install moved
    _auto_restore_scry_if_corrupt()  # Swap in best backup if live DB is corrupt
    _cleanup_scry_wal()  # Remove 0-byte WAL sidecars before first scry call
    wake_id, transcript_dir = _claim_wake_id(WAKES_DIR)
    # S-BMK4: capture version stamps at wake-start (FR1).
    _reflect_commit, _reflect_version_tag, _wake_md_git_sha = (
        _capture_version_stamps(REFLECT_TRACK)
    )
    _wake_start_git_head = _get_git_head()  # defensive next-wake guard baseline
    # Which code runs this wake: stamp.json beside the transcript, and the
    # install id for the commit hook's Wake-Install trailer.
    _stamp = _wake_stamp.start(
        PROJECT_ROOT, transcript_dir, instance_commit=_wake_start_git_head,
        version=_reflect_version_tag, wake_md_git_sha=_wake_md_git_sha,
    )
    if _stamp.get("install_id"):
        os.environ["REFLECT_INSTALL_ID"] = _stamp["install_id"]

    # Artifact accumulators — populated as tool calls are observed in the loop.
    # Printed to stdout at wake-end via _print_artifact_summary().
    _artifact_files: list[tuple[str, str]] = []  # (abs_path, tool_name)
    _artifact_inbox_sent: list[tuple[str, str]] = []  # (recipient, abs_path)
    _pending_send_ids: dict[str, str] = {}  # tool_use_id → recipient
    transcript_path = transcript_dir / "transcript.jsonl"

    # Ensure per-track state dir exists (no-op for main if already created at
    # migration; idempotent for new tracks created after the dispatcher ships).
    TRACK_DIR.mkdir(parents=True, exist_ok=True)

    # Status channel (DR6): mark this track running at wake start.
    # NOTE: initiating_messages is set in the post-sweep mark_running call below
    # (spec.wake-initiating-message-record FR1). This early call sets state=running
    # fast for dashboard observers and clears initiating_messages so any prior
    # wake's value does not persist into this wake's brief pre-sweep window.
    try:
        mark_running(REFLECT_TRACK, wake_id, initiating_messages=[])
    except Exception as _se:
        print(f"⚠️  status.yaml mark_running failed (non-fatal): {_se}", file=sys.stderr)

    # Event stream: emit wake.started and track.running.
    _events_set_runtime_root(PROJECT_ROOT / "agent" / "runtime")
    emit_event("track.running", track=REFLECT_TRACK, wake_id=wake_id, payload={
        "pid": os.getpid(),
    })
    emit_event("wake.started", track=REFLECT_TRACK, wake_id=wake_id, payload={
        "pid": os.getpid(),
        "kickoff_source": os.environ.get("REFLECT_KICKOFF_SOURCE", "scheduled"),
        "reflect_commit": _reflect_commit,
        "instance_commit": (_wake_start_git_head or "unknown")[:9],
        "install_id": _stamp.get("install_id"),
        "reflect_code_commit": _stamp.get("reflect_code_commit"),
    })

    # Signal handlers: catch SIGTERM/SIGINT so the finally block can emit wake.failed.
    import signal as _signal
    _sig_received: list[int] = []

    def _handle_term_signal(signum: int) -> None:
        _sig_received.append(signum)
        # Cancel all running tasks so the finally block can emit wake.failed
        for t in asyncio.all_tasks():
            t.cancel()

    try:
        loop = asyncio.get_event_loop()
        loop.add_signal_handler(_signal.SIGTERM, lambda: _handle_term_signal(_signal.SIGTERM))
        loop.add_signal_handler(_signal.SIGINT, lambda: _handle_term_signal(_signal.SIGINT))
    except Exception as _she:
        print(f"⚠️  signal handler setup failed (non-fatal): {_she}", file=sys.stderr)

    # Persist wake-start time so tick.py can use it for inbox signal checks.
    # last-wake-start.timestamp records when THIS wake began; tick.py compares
    # unread inbox file mtimes against this value, not against last-wake-end.
    # This prevents mid-wake message drops from being silently missed.
    # Use INSTANCE_DIR so each instance has an isolated timestamp.
    LAST_WAKE_START = INSTANCE_DIR / "last-wake-start.timestamp"
    try:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        LAST_WAKE_START.write_text(f"{started_at}\n")
    except Exception as e:
        print(f"⚠️  failed to write last-wake-start.timestamp: {e}", file=sys.stderr)

    # Write PID to wake.lock so tick.py can detect live vs orphaned wakes.
    # This replaces the flock-only approach which breaks across exec() boundaries.
    # Use INSTANCE_DIR for the lock so parallel instances don't collide.
    _wake_lock_file = INSTANCE_DIR / "wake.lock"
    try:
        INSTANCE_DIR.mkdir(parents=True, exist_ok=True)
        _wake_lock_file.write_text(f"{os.getpid()}\n")
    except Exception as _wle:
        print(f"⚠️  failed to write wake.lock PID: {_wle}", file=sys.stderr)

    # Resolve the effective model for this wake: per-track config.yaml `model:`
    # override wins over the global REFLECT_MODEL default. Logged in the wake
    # header (below) so the override is observable per wake.
    effective_model = _resolve_effective_model(TRACK_DIR)
    # Weblab planner-wake-model: the planner picks a rung of the track's
    # ladder and logs it. Off (C): the pick is only logged and the
    # configured model stays. On (T1): the pick is this wake's model.
    _model_pick = await _planner_model_pick(effective_model, wake_id)
    # A track pointed at another provider keeps its own model: a ladder rung
    # sent to that provider would be billed there.
    if _model_pick is not None and not _load_track_config(TRACK_DIR).get("base_url"):
        effective_model = _model_pick.ran_on
    # Flag whether we have pricing for this model; used at wake-end to decide
    # whether to write cost_usd as a number or blank in wakes.tsv.
    _model_has_pricing = _get_model_pricing(effective_model) is not None
    if not _model_has_pricing:
        print(
            f"⚠️  no pricing for model {effective_model!r} — "
            f"api_equivalent_usd will be blank in wakes.tsv",
            file=sys.stderr,
        )
        # One message to the originator per model per UTC day. The wake
        # runs on.
        notify_unpriced_model(
            PROJECT_ROOT, effective_model,
            track=REFLECT_TRACK, wake_id=wake_id,
        )

    # Resolve the effective effort level (v0.4.98). Same precedence shape as
    # the model resolver: per-track config.yaml `effort:` wins over the
    # global default (REFLECT_EFFORT env var → "high"). Maps to the SDK's
    # extended-thinking budget_tokens via _EFFORT_BUDGET_TOKENS.
    effective_effort, _effort_source = _resolve_effective_effort(TRACK_DIR)
    effective_thinking_budget = _EFFORT_BUDGET_TOKENS[effective_effort]

    # Resolve the effective budget caps for this wake. Three-tier:
    # hardcoded default → reflect.env env var → per-track config.yaml
    # wake_budget.{max_turns, max_usd}. Per-key independent. See
    # design.wake-budget-configurability~457b4173.
    track_config = _load_track_config(TRACK_DIR)
    (
        effective_max_turns,
        _turns_source,
        effective_max_budget,
        _budget_source,
    ) = resolve_budget_caps(
        track_config=track_config,
        default_max_turns=MAX_TURNS,
        default_max_budget_usd=MAX_BUDGET_USD,
    )

    # Apply per-track base_url / api_key_env credential overrides if present
    # in config.yaml. Must run after load_reflect_env() (done at module load
    # via bootstrap_reflect_credentials) so api_key_env values are visible.
    # Hard-sets ANTHROPIC_BASE_URL and ANTHROPIC_API_KEY; tracks without
    # these config fields are unaffected.
    _per_track_cred_note = configure_per_track_credentials(TRACK_DIR, track_config)

    _inst_label = f"/n{REFLECT_INSTANCE}" if REFLECT_INSTANCE >= 1 else ""
    track_label = f" [track:{REFLECT_TRACK}{_inst_label}]" if REFLECT_TRACK != "main" else f"{_inst_label}"
    print(f"🫀 reflect-wake {wake_id}{track_label}", file=sys.stderr)
    print(f"   transcript: {_display_path(transcript_path)}", file=sys.stderr)
    _model_origin = "track-override" if effective_model != MODEL else "global"
    print(
        f"   model: {effective_model} ({_model_origin})  "
        f"caps: {effective_max_turns} turns ({_turns_source}) / "
        f"${effective_max_budget:.2f} ({_budget_source})",
        file=sys.stderr,
    )
    if _per_track_cred_note:
        print(f"   credentials: {_per_track_cred_note}", file=sys.stderr)
    _thinking_kind = "adaptive" if _is_new_thinking_model(effective_model) else "enabled"
    if _thinking_kind == "adaptive":
        print(
            f"   effort: {effective_effort} ({_effort_source}) → "
            f"thinking type=adaptive (model is 5.x)",
            file=sys.stderr,
        )
    else:
        print(
            f"   effort: {effective_effort} ({_effort_source}) → "
            f"thinking budget_tokens={effective_thinking_budget}",
            file=sys.stderr,
        )
    print("", file=sys.stderr)

    # Clear any prior next-wake-by ref. If the agent wants to schedule another
    # wake, it must write this file during this wake — that's the self-pacing
    # contract. Absent file = "no automatic next wake; pause until external signal."
    if NEXT_WAKE_BY.exists():
        NEXT_WAKE_BY.unlink()

    # Pre-wake stop check: if the originator touched the stop file before this
    # wake fired, treat it as "don't run this cycle." Delete the file and exit
    # immediately — the dispatcher has already fired, but we bail before querying
    # the model at all.
    stop_file = TRACK_DIR / "stop.requested"
    if stop_file.exists():
        try:
            stop_file.unlink()
        except FileNotFoundError:
            pass
        print(
            f"⚠️  stop.requested present at wake start — aborting wake{track_label}",
            file=sys.stderr,
        )
        ended_at = int(time.time())
        try:
            LAST_WAKE_TIMESTAMP.write_text(f"{ended_at}\n")
        except Exception as e:
            print(f"⚠️  failed to write last-wake.timestamp: {e}", file=sys.stderr)
        try:
            emit_event("wake.failed", track=REFLECT_TRACK, wake_id=wake_id, payload={
                "duration_seconds": ended_at - started_at,
                "early_break_reason": "stop_requested",
            })
        except Exception as _ee:
            print(f"⚠️  events: stop-requested emit failed (non-fatal): {_ee}", file=sys.stderr)
        return 0

    # Pause-requested defensive clear at wake-start.
    # See _clear_stale_pause_requested() for full rationale.
    # Use INSTANCE_DIR so each parallel instance clears only its own flag.
    _clear_stale_pause_requested(INSTANCE_DIR, track_label)

    # P7: Wake override caps for conflict-resolution wakes.
    # A preceding wake that encountered a promotion conflict writes
    # wake_override.yaml with reduced max_turns/max_budget_usd before
    # scheduling this wake. We read and consume it here (delete after read).
    # NOTE: wake_override is a one-shot override applied ON TOP OF the
    # three-tier resolution above. If present, it overrides whatever the
    # three-tier resolver produced — this is intentional, since the
    # conflict-resolution wake is a special-case shrink that must win.
    wake_override_path = TRACK_DIR / "wake_override.yaml"
    if wake_override_path.exists():
        try:
            import yaml as _yaml
            override = _yaml.safe_load(wake_override_path.read_text()) or {}
            if "max_turns" in override:
                effective_max_turns = int(override["max_turns"])
            if "max_budget_usd" in override:
                effective_max_budget = float(override["max_budget_usd"])
            wake_override_path.unlink()
            print(
                f"   wake_override applied: max_turns={effective_max_turns} "
                f"max_budget_usd={effective_max_budget:.2f}{track_label}",
                file=sys.stderr,
            )
        except Exception as e:
            print(f"⚠️  wake_override read failed (ignored): {e}", file=sys.stderr)

    # Agent CWD: always the main reflection checkout.
    agent_cwd = str(PROJECT_ROOT)

    reset_sleep_state()
    set_budget_caps(effective_max_turns, effective_max_budget)

    # Attribution: inject track author identity and wake provenance into the
    # process environment. GIT_AUTHOR_*/GIT_COMMITTER_* override git config
    # for all commits made in this wake's process tree (harness, SDK subprocess,
    # and every Bash call the agent makes). REFLECT_WAKE_ID is read by the
    # commit-msg hook to inject the Wake-Id trailer.
    # Set REFLECT_DISABLE_COMMITTER_OVERRIDE=1 to skip the four git identity
    # vars entirely and let the ambient git config (global or per-repo) apply.
    #
    # Per-repo author policy (agent/bin/git shim):
    # The git shim at agent/bin/git intercepts all git calls and resolves the
    # author mode per repo from reflect.env (REFLECT_AUTHOR_MODE key).
    # Per-project <repo_root>/reflect.env overrides global agent/runtime/reflect.env.
    # Four modes — track-only, originator-coauthor (default), track-coauthor,
    # originator-only. The shim drops or keeps GIT_AUTHOR_*/GIT_COMMITTER_* vars
    # accordingly and sets REFLECT_AUTHOR_MODE so the commit-msg hook adds the
    # right Co-authored-by trailer. Originator identity always comes from the
    # repo's git config (never set by reflect).
    _track_email = f"{REFLECT_TRACK}@reflecttech.ai"
    if not os.environ.get("REFLECT_DISABLE_COMMITTER_OVERRIDE"):
        os.environ["GIT_AUTHOR_NAME"] = REFLECT_TRACK
        os.environ["GIT_AUTHOR_EMAIL"] = _track_email
        os.environ["GIT_COMMITTER_NAME"] = REFLECT_TRACK
        os.environ["GIT_COMMITTER_EMAIL"] = _track_email
    os.environ["REFLECT_WAKE_ID"] = wake_id
    os.environ["REFLECT_WAKE_DIR"] = str(transcript_dir)  # transcript, for the sleep check
    os.environ["REFLECT_MODEL"] = effective_model  # available to subprocesses; reflects per-track override

    # The git shim, from the code root (it records REFLECT_REAL_GIT first).
    wire_git_shim(os.environ)

    # Ensure the commit-msg hook is in place to inject trailer lines.
    _ensure_commit_msg_hook()

    _sdk_env = wake_sdk_env(_CREDENTIAL_SCHEME, os.environ)
    _sdk_env.update(shell_instance_env(PROJECT_ROOT, os.environ))

    # The SDK passes a str system_prompt inline as an argv string to the
    # bundled claude binary. Linux caps a single argv string at MAX_ARG_STRLEN
    # (128 KiB); the assembled prompt exceeds it and execve fails with E2BIG.
    # Writing it to a file and passing the file form makes the SDK forward
    # --system-prompt-file, so only the path crosses the argv boundary.
    _system_prompt_path = transcript_dir / "system-prompt.md"
    _system_prompt_text = build_system_prompt()
    _system_prompt_path.write_text(_system_prompt_text)
    # @scry.bind system-prompt-file-form~f45988bf lesson.wake-e2big-system-prompt~af8f6b21 file form avoids the 128 KiB argv limit
    _log_system_prompt_hash(wake_id, transcript_dir, _system_prompt_text)
    # What differs per wake goes in the briefing, not the system prompt.
    # Built here, before the BOOT inbox sweep, as the instance block was
    # when it sat in the system prompt; every session of the wake gets
    # the same text.
    _wake_context = build_wake_context()

    # Per-track opt-in MCP servers (config.yaml `mcp_servers` list).
    # track_config already loaded above; reuse it.
    _extra_mcp_servers, _extra_mcp_tools = _resolve_extra_mcp_servers(track_config)

    # Agent plugins U4 (design.agent-plugins~9d22c61e sections 3-4): the
    # wake loads only the plugins, skills, MCP servers and hook passed
    # here, not every settings source on the box. Resolved once per wake;
    # writes plugins.json and sends one Blocked alert per new problem.
    # REFLECT_PLUGINS_LEGACY=1 (reflect.env) restores the old options.
    _plugin_opts = _wake_plugins.plugin_options(
        REFLECT_TRACK, PROJECT_ROOT, transcript_dir, wake_id=wake_id,
    )

    options = ClaudeAgentOptions(
        system_prompt={"type": "file", "path": str(_system_prompt_path)},
        cwd=agent_cwd,
        add_dirs=_resolve_project_dirs(PROJECT_ROOT),
        model=effective_model,
        max_turns=effective_max_turns,
        max_budget_usd=effective_max_budget,
        permission_mode="acceptEdits",
        env=_sdk_env,
        allowed_tools=[
            "Read",
            "Write",
            "Edit",
            "Glob",
            "Grep",
            "Bash",
            "WebFetch",
            "mcp__reflect-wake__sleep",
            "mcp__reflect-wake__budget",
            "mcp__reflect-wake__pause",
            "mcp__reflect-wake__browser_fetch",
            "mcp__scry__scry_sql",
            "mcp__scry__scry_mint",
            "mcp__reflect-wake__scry_mint_with_check",
            *_extra_mcp_tools,
        ],
        # Wakes do their work in their own loop — no opaque sub-agents.
        # A sub-agent's turns never reach the wake stream, so the originator
        # cannot inspect the reasoning. can_use_tool denies Agent as a
        # guaranteed backstop (allowed_tools is not a hard gate).
        # UNUSED_WAKE_TOOLS are cut to keep their schemas out of the
        # first request (see the constant).
        disallowed_tools=[
            "Agent",
            *UNUSED_WAKE_TOOLS,
            *_extra_mcp_denied(_extra_mcp_servers),
        ],
        mcp_servers={
            "reflect-wake": reflect_mcp_server(),
            "scry": {
                "type": "stdio",
                "command": "scry",
                "args": ["serve"],
            },
            **_plugin_opts.mcp_servers,
            **_extra_mcp_servers,
        },
        **_plugin_opts.kwargs,
        can_use_tool=can_use_tool,
        # Thinking config depends on the model family.
        #
        # 4.x models (e.g. claude-sonnet-4-6): ThinkingConfigEnabled with an
        # explicit budget_tokens derived from the effort level. Display is
        # configurable via REFLECT_THINKING_DISPLAY ("summarized" default).
        #
        # 5.x models (e.g. claude-opus-5-5, claude-sonnet-5-5): adaptive
        # thinking is always on and cannot be disabled. They reject
        # budget_tokens — use ThinkingConfigAdaptive instead, and pass the
        # effort level via the top-level `effort=` parameter. Display is the
        # same REFLECT_THINKING_DISPLAY-controlled value.
        #
        # Matching uses the major version digit in claude-{family}-{major}-{minor}
        # so future 5.x IDs are covered without updating a list.
        # (lesson.claude-opus-55-adaptive-thinking~cb7f4ea0)
        #
        # v0.4.98: budget_tokens is a function of the resolved effort level.
        # v0.5.29: display="summarized" restores plaintext thinking on Opus 4.7+.
        # v0.5.30: configurable via REFLECT_THINKING_DISPLAY env var.
        # v0.9.74: non-Claude models receive thinking=None — Anthropic thinking
        #   config is rejected by non-Anthropic endpoints (confirmed analysis
        #   2026-12-15). _is_claude_model() gates the config so only claude-*
        #   models (direct names, Bedrock ARNs, OpenRouter prefixed forms)
        #   receive extended thinking parameters.
        thinking=(
            {
                "type": "adaptive",
                "display": _resolve_thinking_display(),
            }
            if _is_new_thinking_model(effective_model)
            else (
                {
                    "type": "enabled",
                    "budget_tokens": effective_thinking_budget,
                    "display": _resolve_thinking_display(),
                }
                if _is_claude_model(effective_model)
                else None  # Non-Claude model: strip thinking config entirely
            )
        ),
        # For 5.x adaptive-thinking models, pass effort level as a first-class
        # parameter. For 4.x models this is None (ignored by the SDK).
        effort=(
            effective_effort  # type: ignore[arg-type]
            if _is_new_thinking_model(effective_model)
            else None
        ),
        # Raise the SDK JSON message buffer from the default 1 MB to 16 MB.
        # Tracks that read image files (screenshots, PNGs) can exceed 1 MB
        # per message and crash with CLIJSONDecodeError "JSON message exceeded
        # maximum buffer size". 16 MB accommodates typical screenshots while
        # still bounding runaway tool output.
        max_buffer_size=16 * 1024 * 1024,
    )

    final_result: ResultMessage | None = None
    # Whether a sleep call stands, and its next_wake_in_seconds. A call
    # that is refused or fails does not count (lib/sleep_retry.py).
    sleep_watch = SleepWatch()
    early_break_reason: str | None = None
    # Initialized here so print/return below have a valid reference even if the
    # finally block is interrupted by an exception before _exit_state is assigned.
    _exit_state: dict = {"called": False, "summary": ""}
    _CACHE_CTRL_PATTERN = "maximum of 4 blocks with cache_control"
    _cache_ctrl_attempt = 0
    _CACHE_CTRL_MAX_ATTEMPTS = 3
    # Set to True if the 400 cache_control error surfaced as a streamed
    # AssistantMessage text block (before the SDK raised ProcessError).
    # The ProcessError message itself ("Command failed with exit code 1")
    # does NOT contain the pattern, so we track it here for the retry
    # path in the raised-exception handler below.
    _saw_cache_ctrl_in_stream = False

    # Output-limit loop detection.
    # When an agent tries to Write/rewrite a huge file, its response is
    # truncated at ~32k tokens — the tool_use block never fires, the file
    # is never written, and the agent retries the same giant write.
    # Detection: "exceeded the 32000 output token maximum" appears in a
    # streamed AssistantMessage text block; combined with consecutive
    # assistant turns that have no tool call, we know we're looping.
    # Reaction: inject a one-time strategy note, then exit cleanly if it
    # happens again.
    _OUTPUT_LIMIT_PATTERN = "exceeded the 32000 output token maximum"
    _OUTPUT_LIMIT_MAX_ATTEMPTS = 1  # inject note once; second hit → exit
    _output_limit_attempt = 0
    _output_limit_inject: "str | None" = None  # set when injection is needed
    # The `error` field of the last AssistantMessage of this attempt
    # ("rate_limit" when the model API refused the request with a 429).
    # Read at exit by _apply_rate_limit_hold.
    _last_assistant_error: "str | None" = None
    # The shown marks this wake's first briefing read from (channel id to
    # line count); None until a briefing has been handed over.
    _channel_start_marks: "dict | None" = None
    # Benchmark rule A9 (design.benchmark-lifecycle-loop~4ff27575 section
    # 14): whether a response from a model reached this wake, over every
    # attempt (the transcript holds only the last one), and the error
    # name on the last assistant message the SDK made itself.
    _model_answered = False
    _sdk_message_error: "str | None" = None
    # Attempts of the session in this wake, counted from 1.  Before an
    # attempt after the first opens transcript.jsonl, the earlier
    # attempt's file is kept as transcript.attempt-<N>.jsonl
    # (agent/runtime/lib/transcript_attempts.py).
    _session_attempt = 0
    _followups: "FollowUpChannel | None" = None
    # The CLI session id, for pricing a non-Claude wake from its session file.
    _cli_session_id: "str | None" = None
    # Announces addenda to work this wake holds. Made before the first
    # inbox sweep, so that what the sweep reads counts as read by this wake.
    addendum_watch = AddendumWatch(
        instance_dir=INSTANCE_DIR,
        track_dir=TRACK_DIR,
        instance=REFLECT_INSTANCE,
        track=REFLECT_TRACK,
        since=time.time(),
        log=_append_interrupt_log,
    )
    try:
        while True:
            _last_assistant_error = None  # per attempt, like the transcript
            _session_attempt += 1
            with _open_transcript_for_attempt(
                transcript_path, _session_attempt
            ) as fh:
                client = ClaudeSDKClient(options=options)
                interrupt_task: asyncio.Task | None = None
                channel_poll_task: asyncio.Task | None = None
                # The channel hand-overs of this session that wait for
                # the model's answer (rules M14 to M17).
                channel_handovers = _new_channel_handovers(wake_id)
                try:
                    # Migrate legacy inbox/followup/ → followup/ (P9 sibling layout).
                    # Idempotent; no-op if already migrated.
                    _migrate_legacy_followup_dir()

                    # Solution E: sweep unread inbox messages → followups before briefing.
                    # All messages get a followup + consumed atomically (write-then-move).
                    # Briefing then shows followup dir as the agent's work queue.
                    #
                    # spec.wake-initiating-message-record FR1: the sweep returns the
                    # consumed basenames (stems) which we then record on status.yaml
                    # via a second mark_running call. Two writes is intentional —
                    # the early call sets state=running fast; this one records what
                    # inbox messages triggered the wake.
                    _initiating_messages = _sweep_inbox_to_followup(wake_id=wake_id)
                    # Lifecycle reconciler run point 2: wake start, after BOOT.
                    _reconcile_lifecycle("wake-start")
                    # Attribution view (A1): open followups after BOOT.
                    _attribution_snapshot(_initiating_messages)
                    try:
                        mark_running(
                            REFLECT_TRACK,
                            wake_id,
                            initiating_messages=_initiating_messages,
                        )
                    except Exception as _se:
                        print(
                            f"⚠️  status.yaml mark_running (post-sweep) failed (non-fatal): {_se}",
                            file=sys.stderr,
                        )

                    # What the briefing's channel catch-up read.  Building
                    # the briefing moves no shown mark; the marks move
                    # below, after client.connect returned.
                    _channel_catchup: list = []
                    briefing = build_briefing_content(
                        REFLECT_TRACK,
                        REFLECT_INSTANCE,
                        consumed=_initiating_messages,
                        channel_catchup=_channel_catchup,
                        channel_start_marks=_channel_start_marks,
                        wake_context=_wake_context,
                        plugin_problem_lines=_plugin_opts.problem_lines,
                    )
                    if (_model_pick is not None and _model_pick.applied
                            and isinstance(briefing, list)):
                        briefing = briefing + [{"type": "text", "text": (
                            f"\n\n## Model for this wake\n\nThe planner "
                            f"picked {_model_pick.ran_on} "
                            f"({_model_pick.direction} from "
                            f"{_model_pick.previous}): "
                            f"{_model_pick.reason}\nIf the job turns out "
                            f"bigger or smaller than planned, put one line "
                            f"in your wake report: `Model fit ({wake_id}): "
                            f"bigger|smaller|as planned - why`. The next "
                            f"pick reads it.\n")}]
                    # Per-session output-limit tracking (reset each retry).
                    _saw_output_limit_in_stream = False
                    _no_tool_consecutive_turns = 0
                    # Stream usage priced per API message id (once per call).
                    _call_cost_by_id: dict[str, float] = {}
                    # The sleep follow-up turn's channel (one per session).
                    _followups = FollowUpChannel(
                        _sleep_retry_enabled(effective_model, track_config)
                    )
                    _catchup_read_from = await _connect_and_confirm_catchup(
                        client,
                        _briefing_stream(
                            transcript_dir,
                            _session_attempt,
                            wake_id,
                            briefing,
                            injection_note=_output_limit_inject,
                            followups=_followups,
                        ),
                        _channel_catchup,
                        wake_id,
                        channel_handovers,
                    )
                    # A later session of this wake (cache_control retry,
                    # output-limit restart) remembers nothing: its catch-up
                    # is built from the marks the first briefing read from.
                    if _channel_start_marks is None:
                        _channel_start_marks = _catchup_read_from
                    # Clear injection after it's been queued — prevents it from
                    # re-appearing on a subsequent cache_control retry.
                    _output_limit_inject = None
                    # Start interrupt socket listener as a background task.
                    interrupt_task = asyncio.create_task(
                        _listen_interrupt_socket(client),
                        name=f"interrupt-socket-{REFLECT_TRACK}",
                    )
                    # Start channel notice polling as a background task (C4).
                    channel_poll_task = asyncio.create_task(
                        _poll_channel_notices(
                            client, wake_id, channel_handovers, addendum_watch
                        ),
                        name=f"channel-poll-{REFLECT_TRACK}",
                    )
                    stall_timeout = float(track_config.get("wake_stall_timeout_seconds", 3600))
                    try:
                        async for message in _receive_with_stall_timeout(client, stall_timeout):
                            fh.write(json.dumps(_serialize(message), default=str) + "\n")
                            fh.flush()
                            _print_event(message, track=REFLECT_TRACK, wake_id=wake_id)
                            _kick_interrupts()
                            if _cli_session_id is None:
                                _cli_session_id = _message_session_id(message)
                            if isinstance(message, ResultMessage):
                                final_result = message
                                # Model ended its turn: sleep follow-up turn,
                                # or let the prompt stream end.
                                _sr = _sleep_retry_decide(
                                    _followups,
                                    sleep_seen=sleep_watch.seen,
                                    is_error=bool(getattr(message, "is_error", False)),
                                )
                                if _sr == "retry":
                                    print(
                                        "⚠️  turn ended without sleep — sending "
                                        "one follow-up turn",
                                        file=sys.stderr,
                                        flush=True,
                                    )
                                    _followups.send_retry()
                                elif _sr == "fail":
                                    early_break_reason = _SLEEP_RETRY_FAIL_REASON
                                    _followups.close()
                                    break
                                else:
                                    _followups.close()
                            if isinstance(message, AssistantMessage):
                                _last_assistant_error = getattr(message, "error", None)
                                if getattr(message, "model", None) == _SDK_MADE_MODEL:
                                    _sdk_message_error = _last_assistant_error
                                else:
                                    _model_answered = True
                            # A shown mark moves when the model answered
                            # the request that held the text (M14).
                            _note_channel_message(channel_handovers, message)

                            # Detect cache_control 400 error surfaced as streamed
                            # text content (before the SDK raises ProcessError).
                            # The AssistantMessage text block containing the API
                            # error is emitted by the CLI just before it exits
                            # with code 1. The ProcessError that follows does NOT
                            # include the pattern in its own message string, so
                            # we track it here for the raised-exception retry.
                            if isinstance(message, AssistantMessage):
                                for _cc_blk in getattr(message, "content", []) or []:
                                    if (
                                        hasattr(_cc_blk, "text")
                                        and _CACHE_CTRL_PATTERN in (_cc_blk.text or "")
                                    ):
                                        _saw_cache_ctrl_in_stream = True

                            # Detect output-limit loop: "exceeded the 32000 output
                            # token maximum" streamed before the SDK raises (or the
                            # CLI emits it inline and continues).  Combined with
                            # consecutive tool-call-free turns, this is the signal
                            # that the agent is stuck trying to generate a response
                            # larger than the output cap.
                            if isinstance(message, AssistantMessage):
                                _msg_content = getattr(message, "content", []) or []
                                # Scan for the error string.
                                for _ol_blk in _msg_content:
                                    if (
                                        hasattr(_ol_blk, "text")
                                        and _OUTPUT_LIMIT_PATTERN in (_ol_blk.text or "")
                                    ):
                                        _saw_output_limit_in_stream = True
                                # Track consecutive no-tool-call turns.
                                _has_tool_call = any(
                                    isinstance(_b, ToolUseBlock) for _b in _msg_content
                                )
                                if _has_tool_call:
                                    _no_tool_consecutive_turns = 0
                                elif _saw_output_limit_in_stream:
                                    _no_tool_consecutive_turns += 1
                                # Trigger: error seen + 2 consecutive no-tool turns.
                                if (
                                    _saw_output_limit_in_stream
                                    and _no_tool_consecutive_turns >= 2
                                ):
                                    if _output_limit_attempt < _OUTPUT_LIMIT_MAX_ATTEMPTS:
                                        _output_limit_inject = (
                                            "⚠️  Output-limit intervention: your previous "
                                            "response was truncated by the ~32k-token "
                                            "output cap before the tool call was issued. "
                                            "The tool call did NOT happen. The file was "
                                            "NOT written.\n\n"
                                            "Switch strategy now:\n"
                                            "- Do NOT regenerate the whole file. Use Edit "
                                            "with small, targeted hunks (< 200 lines each) "
                                            "to make the specific changes needed.\n"
                                            "- If the file is new, write it in modules: "
                                            "separate files of ≤ 300 lines each, then import "
                                            "them.\n"
                                            "- If you must write a large block, split it "
                                            "into multiple Write/Edit calls, each well under "
                                            "300 lines.\n\n"
                                            "Continuing with the same approach will trigger "
                                            "an early wake exit."
                                        )
                                        print(
                                            "⚠️  output-limit loop detected — injecting "
                                            f"strategy note (attempt "
                                            f"{_output_limit_attempt + 1}/"
                                            f"{_OUTPUT_LIMIT_MAX_ATTEMPTS})",
                                            file=sys.stderr,
                                            flush=True,
                                        )
                                        # Break inner loop; outer loop will retry with
                                        # the injection note.  Do NOT set
                                        # early_break_reason here — the outer loop
                                        # checks _output_limit_inject to distinguish
                                        # a recoverable retry from a true exit.
                                        break
                                    else:
                                        early_break_reason = "output-limit loop"
                                        print(
                                            "⚠️  output-limit loop exhausted retries — "
                                            "ending wake cleanly",
                                            file=sys.stderr,
                                            flush=True,
                                        )
                                        break

                            # Track turns + cumulative cost for the budget tool. Every
                            # AssistantMessage represents one model call (turn).
                            if isinstance(message, AssistantMessage):
                                _usage_obj = getattr(message, "usage", None)
                                _raw_cost = _cost_from_usage(
                                    _usage_obj, effective_model
                                )
                                # One API call arrives as several records
                                # (one per content block), each carrying the
                                # whole call's usage. Price each API message
                                # id once, and top up to the session file's
                                # final per-call usage so the cap binds on
                                # real dollars: the stream's output tokens
                                # lag the call's end, and non-Claude streams
                                # carry zero usage. Unknown model: the delta
                                # helper passes 0.0; wakes.tsv records blank
                                # (see _model_has_pricing).
                                _sess_total = _session_call_cost_usd(
                                    _cli_session_id,
                                    lambda u: _cost_from_usage(
                                        u, effective_model
                                    ),
                                )
                                increment_turn(
                                    cost_delta_usd=_call_cost_delta(
                                        _call_cost_by_id,
                                        getattr(message, "message_id", None),
                                        _raw_cost,
                                        _sess_total,
                                        budget_state()["cost_used_usd"],
                                    )
                                )
                                # Hard budget halt — fires when either cap binds.
                                # The SDK has its own max_turns hard stop, but it
                                # only catches turns, not USD cost. This block
                                # catches both and records the sub-reason so the
                                # exit_reason classifier (later) routes to
                                # "budget" cleanly. See
                                # design.wake-budget-configurability~457b4173 §5.
                                _bs = budget_state()
                                if _bs["turns_used"] >= _bs["max_turns"]:
                                    early_break_reason = (
                                        f"budget: turns cap reached "
                                        f"({_bs['turns_used']}/{_bs['max_turns']})"
                                    )
                                    break
                                if _bs["cost_used_usd"] >= _bs["max_budget_usd"]:
                                    early_break_reason = (
                                        f"budget: usd cap reached "
                                        f"(${_bs['cost_used_usd']:.4f}/"
                                        f"${_bs['max_budget_usd']:.2f})"
                                    )
                                    break
                                # Write live budget snapshot for dashboard
                                # visibility. Atomic temp+rename; never raises.
                                try:
                                    import json as _json
                                    _tb_path = INSTANCE_DIR / "turn-budget.json"
                                    _tb_tmp = _tb_path.with_name(
                                        "turn-budget.json.tmp"
                                    )
                                    _tb_tmp.write_text(
                                        _json.dumps({
                                            "turns": _bs["turns_used"],
                                            "cost_usd": _bs["cost_used_usd"],
                                        })
                                    )
                                    _tb_tmp.rename(_tb_path)
                                except Exception:
                                    pass
                                # Emit per-turn context usage for the session TUI gauge.
                                try:
                                    if _usage_obj is not None:
                                        _ctx_toks = _ctx_tokens_from_usage(_usage_obj)
                                        _ctx_lim = (
                                            1_000_000
                                            if any(x in effective_model for x in ("1M", "1-million"))
                                            else 200_000
                                        )
                                        emit_event(
                                            "wake.usage",
                                            track=REFLECT_TRACK,
                                            wake_id=wake_id,
                                            payload={
                                                "context_tokens": _ctx_toks,
                                                "context_pct": round(
                                                    _ctx_toks / _ctx_lim * 100, 1
                                                ),
                                            },
                                        )
                                except Exception:
                                    pass

                            # Detect the agent's sleep tool call. Once observed, break out
                            # after the corresponding tool result (UserMessage) — without
                            # this, the agent can keep calling sleep indefinitely and
                            # burn the entire budget cap on a no-op loop.
                            #
                            # Also track artifact-producing tool calls for the wake-end
                            # artifact summary (_print_artifact_summary):
                            #   • Write / Edit  → file written or edited
                            #   • mcp__reflect__track / mcp__reflect__inbox (action=send)
                            #     → inbox message dispatched; pending_send_ids holds
                            #       tool_use_id → recipient until result arrives
                            if isinstance(message, AssistantMessage):
                                for block in getattr(message, "content", []) or []:
                                    if not isinstance(block, ToolUseBlock):
                                        continue
                                    # Sleep detection
                                    if block.name == _SLEEP_TOOL_NAME:
                                        sleep_watch.called(block.id, block.input)
                                    # File write/edit tracking
                                    elif block.name in ("Write", "Edit"):
                                        try:
                                            fp = block.input.get("file_path", "")
                                            if fp:
                                                abs_fp = (
                                                    fp if Path(fp).is_absolute()
                                                    else str(Path(agent_cwd) / fp)
                                                )
                                                _artifact_files.append((abs_fp, block.name))
                                        except Exception:
                                            pass
                                    # Inbox send tracking
                                    elif block.name in ("mcp__reflect__track", "mcp__reflect__inbox"):
                                        try:
                                            if block.input.get("action") == "send":
                                                recipient = (
                                                    block.input.get("to")
                                                    or block.input.get("track")
                                                    or "?"
                                                )
                                                tool_id = getattr(block, "id", None) or ""
                                                if tool_id:
                                                    _pending_send_ids[tool_id] = recipient
                                        except Exception:
                                            pass

                            # Extract inbox-send result paths from UserMessage tool results.
                            # Correlates tool_use_id from AssistantMessage with result content.
                            if isinstance(message, UserMessage) and _pending_send_ids:
                                try:
                                    content = getattr(message, "content", None) or []
                                    if isinstance(content, list):
                                        for item in content:
                                            item_d = (
                                                item if isinstance(item, dict)
                                                else (vars(item) if hasattr(item, "__dict__") else {})
                                            )
                                            if item_d.get("type") != "tool_result":
                                                continue
                                            tuid = item_d.get("tool_use_id", "")
                                            if tuid not in _pending_send_ids:
                                                continue
                                            recipient = _pending_send_ids.pop(tuid)
                                            # Try to extract .md path from result text
                                            result_content = item_d.get("content", "") or ""
                                            path_found = ""
                                            if isinstance(result_content, list):
                                                for rc in result_content:
                                                    rc_text = (
                                                        rc.get("text", "") if isinstance(rc, dict)
                                                        else str(rc)
                                                    )
                                                    import re as _re
                                                    m = _re.search(r"/[^\s]+\.md", rc_text)
                                                    if m:
                                                        path_found = m.group(0)
                                                        break
                                            elif isinstance(result_content, str):
                                                import re as _re
                                                m = _re.search(r"/[^\s]+\.md", result_content)
                                                if m:
                                                    path_found = m.group(0)
                                            _artifact_inbox_sent.append(
                                                (recipient, path_found or "(path unavailable)")
                                            )
                                except Exception:
                                    pass

                            # Only a successful sleep result ends the wake: a
                            # refused call (open work) keeps it running.
                            if isinstance(message, UserMessage) and sleep_watch.ends_wake(message):
                                early_break_reason = "sleep observed; loop terminated by wake.py"
                                break

                            # Stop-requested check: fires between SDK messages (not mid-tool-call).
                            # The originator touches agent/runtime/tracks/{track}/stop.requested to
                            # request a graceful abort. We check here so a tool call in flight
                            # finishes before we exit — "abort" means "don't start another iteration."
                            stop_file = TRACK_DIR / "stop.requested"
                            if stop_file.exists():
                                early_break_reason = "stop requested by originator"
                                try:
                                    stop_file.unlink()
                                except FileNotFoundError:
                                    pass
                                break

                            # Pause-requested check: cooperative pause at a safe checkpoint.
                            # The originator (or the agent itself via mcp__reflect-wake__pause)
                            # touches pause.requested. The process stays alive; the LLM session
                            # (Claude Code subprocess) is idle while we poll. Resume by removing
                            # pause.requested (via `reflect wake resume` or MCP wake(action=resume)).
                            #
                            # Semantics:
                            #   - Flag is in-process: if the wake crashes while paused, the next
                            #     wake is a fresh start (no auto-resume).
                            #   - Stop during pause: honoured — breaks out of both loops.
                            #   - Multiple pause requests: idempotent (already paused → still paused).
                            #   - Inbox during pause: accumulates; read on resume (no auto-fire).
                            pause_file = INSTANCE_DIR / "pause.requested"
                            if pause_file.exists():
                                _pause_stop = await _hold_while_paused(pause_file, wake_id)
                                if _pause_stop:
                                    # Stop-during-pause: exit the outer message loop
                                    early_break_reason = _pause_stop
                                    break

                    except asyncio.TimeoutError as _te:
                        early_break_reason = f"stall: {_te}"
                        print(f"⚠️  stall watchdog fired: {_te}", file=sys.stderr)
                    except CLIJSONDecodeError as _jde:
                        # SDK JSON buffer exceeded. Raised when a tool result
                        # (e.g. a large image Read) produces a message larger
                        # than max_buffer_size. The 16 MB ClaudeAgentOptions
                        # setting should prevent this in normal use; this
                        # handler catches the residual case (files > 16 MB) and
                        # ends the wake cleanly instead of crashing the process.
                        early_break_reason = f"sdk-buffer-exceeded: {_jde}"
                        print(
                            f"⚠️  SDK JSON buffer exceeded — ending wake cleanly: {_jde}",
                            file=sys.stderr,
                            flush=True,
                        )
                        # Do NOT re-raise. The wake exits via the normal break
                        # path; the open followup schedules the next wake.
                    except Exception as _re:
                        # cache_control raised-exception retry path.
                        # Two surface forms to match:
                        #
                        # Form A: the pattern is in str(_re) itself. This was
                        #   the original case.
                        #
                        # Form B (ProcessError): the CLI streams the 400 error
                        #   as an AssistantMessage text block, then exits with
                        #   code 1, and the SDK raises ProcessError("Command
                        #   failed with exit code 1"). ProcessError.str() says
                        #   only "Command failed with exit code 1 (exit code: 1)
                        #   \nError output: Check stderr output for details" —
                        #   the pattern is NOT in there. We detect Form B via
                        #   _saw_cache_ctrl_in_stream, set above in the message
                        #   loop when the pattern appears in any text block.
                        if (
                            (
                                _CACHE_CTRL_PATTERN in str(_re)
                                or _saw_cache_ctrl_in_stream
                            )
                            and _cache_ctrl_attempt < _CACHE_CTRL_MAX_ATTEMPTS
                        ):
                            _cache_ctrl_attempt += 1
                            _cc_delay = 3 * _cache_ctrl_attempt
                            print(
                                f"⚠️  cache_control 5-block transient error (raised) — "
                                f"retry {_cache_ctrl_attempt}/{_CACHE_CTRL_MAX_ATTEMPTS} "
                                f"in {_cc_delay}s",
                                file=sys.stderr,
                                flush=True,
                            )
                            await asyncio.sleep(_cc_delay)
                            # Reset per-attempt accumulators for a clean retry.
                            # `continue` here propagates through try-A's finally
                            # (interrupt_task cancel + client disconnect) before
                            # starting the next while-True iteration.
                            final_result = None
                            sleep_watch.reset()
                            early_break_reason = None
                            _artifact_files = []
                            _artifact_inbox_sent = []
                            _pending_send_ids = {}
                            _saw_cache_ctrl_in_stream = False
                            reset_sleep_state()
                            continue
                        raise
                finally:
                    # End the prompt stream if it is still open.
                    if _followups is not None:
                        _followups.close()
                    # Cancel interrupt socket listener (cleans up socket file in its own finally).
                    if interrupt_task is not None and not interrupt_task.done():
                        interrupt_task.cancel()
                        try:
                            await interrupt_task
                        except (asyncio.CancelledError, Exception):
                            pass
                    # Cancel channel notice polling task.
                    if channel_poll_task is not None and not channel_poll_task.done():
                        channel_poll_task.cancel()
                        try:
                            await channel_poll_task
                        except (asyncio.CancelledError, Exception):
                            pass
                    # A hand-over the model did not answer keeps its marks
                    # and is logged with delivered false (M16).
                    _end_channel_handovers(channel_handovers)
                    # Interrupts that never reached the agent go to the inbox.
                    _flush_pending_interrupts_to_inbox()
                    # Disconnect the SDK client cleanly.
                    try:
                        await client.disconnect()
                    except Exception:
                        pass
            # cache_control transient error retry (see originator directive 2026-10-05T20-07-42Z)
            _cc_is_err = (
                final_result is not None
                and getattr(final_result, "is_error", False)
                and _CACHE_CTRL_PATTERN in str(getattr(final_result, "result", "") or "")
            )
            if _cc_is_err and _cache_ctrl_attempt < _CACHE_CTRL_MAX_ATTEMPTS:
                _cache_ctrl_attempt += 1
                _cc_delay = 3 * _cache_ctrl_attempt
                print(
                    f"\u26a0\ufe0f  cache_control 5-block transient error — "
                    f"retry {_cache_ctrl_attempt}/{_CACHE_CTRL_MAX_ATTEMPTS} "
                    f"in {_cc_delay}s",
                    file=sys.stderr,
                    flush=True,
                )
                await asyncio.sleep(_cc_delay)
                # Reset per-attempt accumulators for a clean retry
                final_result = None
                sleep_watch.reset()
                early_break_reason = None
                _artifact_files = []
                _artifact_inbox_sent = []
                _pending_send_ids = {}
                reset_sleep_state()
                continue
            # Output-limit retry: an injection note was queued during the
            # inner loop (agent stuck in a giant-write loop).  Start a
            # fresh session with the note prepended to redirect strategy.
            if _output_limit_inject and not early_break_reason:
                _output_limit_attempt += 1
                print(
                    f"⚠️  output-limit retry {_output_limit_attempt}/"
                    f"{_OUTPUT_LIMIT_MAX_ATTEMPTS} — restarting session "
                    "with strategy injection",
                    file=sys.stderr,
                    flush=True,
                )
                # Reset per-attempt accumulators for a clean retry.
                final_result = None
                sleep_watch.reset()
                early_break_reason = None
                _artifact_files = []
                _artifact_inbox_sent = []
                _pending_send_ids = {}
                _saw_cache_ctrl_in_stream = False
                reset_sleep_state()
                continue
            break  # no retry needed (or retries exhausted)
    finally:
        # Artifact summary — print to stdout before any other cleanup.
        # Substrate-enforced; agent cannot skip. stdout only (not stderr).
        try:
            _print_artifact_summary(
                wake_id=wake_id,
                track=REFLECT_TRACK,
                files_written=_artifact_files,
                inbox_sent=_artifact_inbox_sent,
                wake_start_sha=_wake_start_git_head,
            )
        except Exception as _ae:
            # Non-fatal: a broken summary must not crash the wake cleanup path.
            print(f"⚠️  artifact-summary failed (non-fatal): {_ae}", file=sys.stderr)

        # Always write the completion timestamp, even on exception. Without
        # this, a crashing wake leaves a stale timestamp and the cron loop
        # re-fires the same signal every minute — the doom loop we just escaped.
        ended_at = int(time.time())
        # The end commit, and a footer on each report this wake wrote.
        try:
            _wake_stamp.finish(
                transcript_dir, _stamp, wake=wake_id, track_dir=TRACK_DIR,
                files=[path for path, _tool in _artifact_files],
                started_at=started_at, ended_at=ended_at,
            )
        except Exception as e:
            print(f"⚠️  wake stamp end failed (non-fatal): {e}", file=sys.stderr)
        try:
            LAST_WAKE_TIMESTAMP.write_text(f"{ended_at}\n")
        except Exception as e:
            print(f"⚠️  failed to write last-wake.timestamp: {e}", file=sys.stderr)
        # next-wake-by is the agent's choice via the sleep tool's
        # next_wake_in_seconds. Write the baseline FIRST so the override
        # paths below (cadence floor, backlog, work-produced, dormant
        # backoff) see the agent's choice and can clamp on top. When
        # next_wake_in_seconds is None or 0 (pause sentinel) the file
        # stays absent (cleared at start) and the dispatcher pauses
        # until an external signal arrives.
        try:
            _write_sleep_next_wake_by(sleep_watch.next_wake_seconds, ended_at)
        except Exception as e:
            print(f"⚠️  sleep next-wake-by write failed (non-fatal): {e}", file=sys.stderr)
        # Cadence floor: clamp to +300s when actionable work exists and the
        # agent scheduled longer (or no wake at all). Preserves agency in the
        # genuinely-blocked case; catches drift automatically.
        try:
            _apply_cadence_floor()
        except Exception as e:
            print(f"⚠️  cadence-floor check failed (non-fatal): {e}", file=sys.stderr)
        # Backlog override: if the track has un-drained originator inbox or
        # unfinished followups, force next wake to immediate regardless of what
        # the agent or cadence-floor wrote. Runs after cadence-floor so it wins.
        # Returns True when P9 fired; passed to the dormant-backoff hook so CB
        # does not execute in that branch (FR7 / INV-P9-BACKLOG-WINS).
        _p9_fired = False
        try:
            _p9_fired = _apply_backlog_override() or False
        except Exception as e:
            print(f"⚠️  backlog-override check failed (non-fatal): {e}", file=sys.stderr)
        # Work-produced guard: if this wake made any git commits, force a
        # follow-up wake in 60s so the agent can confirm no work is still open.
        # Runs after backlog-override (backlog override may have already set
        # immediate; if so, 60s is still reasonable as a lower bound).
        try:
            _apply_work_produced_guard(_wake_start_git_head)
        except Exception as e:
            print(f"⚠️  work-produced-guard check failed (non-fatal): {e}", file=sys.stderr)
        # Dormant wake backoff: classify this wake as dormant or productive, then
        # clamp next-wake-by upward with exponential backoff for consecutive dormant
        # wakes.  Runs last so it can read the final next-wake-by value written by
        # the guards above — it clamps UP, never down.
        # p9_fired: CB must not execute when P9 already fired (FR7).
        # explicit_next_wake_passed: the exit-metadata field (spec FR6 step 3 /
        #   D-CB-6). True when the agent called the sleep tool with any explicit
        #   next_wake_in_seconds (including 0 = pause sentinel). CB must not
        #   execute in that branch (FR8 / INV-EXPLICIT-SLEEP-WINS).
        # See spec.dormant-cadence-backoff~9c9e41e7 for the full contract.
        _explicit_next_wake_passed = sleep_watch.next_wake_seconds is not None
        try:
            _dormant = _is_wake_dormant(
                _wake_start_git_head,
                _artifact_files,
                _artifact_inbox_sent,
            )
            _apply_dormant_backoff(
                _dormant,
                p9_fired=_p9_fired,
                explicit_next_wake_passed=_explicit_next_wake_passed,
            )
        except Exception as e:
            print(f"⚠️  dormant-backoff check failed (non-fatal): {e}", file=sys.stderr)

        # Push wake.md snapshot to the terminal portal (main track only).
        # The portal reads wake_md_snapshot from D1 and prepends it to the
        # chat system prompt (5-min TTL). Running post-wake keeps the portal
        # in sync whenever wake.md changes without a separate cron job.
        if REFLECT_TRACK == "main":
            try:
                from .scripts.push_wake_snapshot import push as _push_wake_snapshot
                _push_wake_snapshot()
            except Exception as e:
                print(f"⚠️  push-wake-snapshot failed (non-fatal): {e}", file=sys.stderr)

        # Append wake metrics to the runtime's audit ledger. Source of truth for
        # cost/turns even when the wake exits via exception — final_result
        # may be missing, so fall back to our own tracked counters.
        # Initialize here so they're always defined for the event emitter below.
        num_turns = None
        cost_usd = None
        # The ledger names why a wake that did not sleep ended (API errors
        # set no early_break_reason); status.yaml's last_error is unchanged.
        _ledger_reason = ledger_exit_reason(
            early_break_reason,
            sleep_watch.seen or bool(sleep_state()["called"]),
            final_result,
            _sig_received[0] if _sig_received else None,
        )
        try:
            from .tools import budget_state as _bs

            slept_clean = 1 if sleep_watch.seen else 0
            if final_result is not None:
                num_turns = getattr(final_result, "num_turns", None)
                cost_usd = getattr(final_result, "total_cost_usd", None)
            _priced = _result_cost_usd(
                final_result, effective_model, _cli_session_id
            )
            if _priced is not None:
                cost_usd = _priced
            if num_turns is None or cost_usd is None:
                bs = _bs()
                if num_turns is None:
                    num_turns = bs["turns_used"]
                if cost_usd is None:
                    cost_usd = bs["cost_used_usd"]

            if not WAKES_TSV.exists():
                WAKES_TSV.write_text(WAKES_TSV_HEADER)
            # Format cost as blank when no pricing is available for the model
            # (unknown model; _model_has_pricing is False). The existing
            # `cost_usd` value from budget_state would be 0.0 in that case
            # (we passed 0.0 to increment_turn for each turn), which is
            # misleading — blank is correct.
            _cost_str = (
                f"{cost_usd:.6f}" if _model_has_pricing else ""
            )
            with WAKES_TSV.open("a") as fh:
                fh.write(
                    f"{wake_id}\t{REFLECT_TRACK}\t{started_at}\t{ended_at}\t{slept_clean}\t"
                    f"{num_turns}\t{_cost_str}\t{_ledger_reason}\t"
                    f"{_display_path(transcript_path)}\t{effective_model}\t"
                    f"{_reflect_commit}\t{_reflect_version_tag}\t{_wake_md_git_sha}\t"
                    f"{REFLECT_TRACK}\n"
                )  # S-BMK5 FR1: column 14 = track (INV-BMK5-TRACK-COLUMN)
        except Exception as e:
            print(f"⚠️  failed to append wakes.tsv: {e}", file=sys.stderr)

        # Benchmark cost attribution (unit B, rules A1 to A7): split this
        # wake over the followups it held; one ledger line per wake.
        try:
            _attribute_wake_cost(
                wake_id=wake_id,
                model=effective_model,
                cost_usd=(cost_usd if _model_has_pricing else None),
                turns=(int(num_turns) if num_turns is not None else None),
                started_epoch=started_at,
                ended_epoch=ended_at,
                reflect_commit=_reflect_commit,
                # The reflect version this wake ran, for the deliverable's
                # actual_reflect_version.
                reflect_version=_reflect_version_tag,
                # A8: the report files this wake wrote, from its transcript.
                transcript_path=transcript_path,
                # A9: a wake no model answered gives no share.
                answered=_model_answered,
                unanswered_reason=_sdk_message_error,
            )
        except Exception as _attr_e:  # noqa: BLE001
            print(f"[bmk5-attribution][wake-end] {_attr_e}", file=sys.stderr)

        # S-BMK4 FR2: append this wake_id to the active task's wake_ids list.
        # Reads active-task.yaml; if a task_id is set, appends wake_id to that
        # task's scry extras.wake_ids (append-only list).  Logs and skips on
        # any failure — the wake is NOT aborted.
        try:
            from agent.runtime.benchmark.bmk2_lifecycle import read_active_task_v2
            import json as _json

            _state_dir = TRACK_DIR / "state"
            _active_task_id = read_active_task_v2(_state_dir)
            if _active_task_id:
                # Locate the task's @scry.entry marker file through its record.
                from agent.runtime.benchmark.records import Records as _Records

                _row = _Records.open(PROJECT_ROOT).get(_active_task_id)

                if _row is None or not _row["current_path"]:
                    print(
                        f"⚠️  S-BMK4 FR2: task {_active_task_id!r} has no record "
                        f"with a marker file; wake_ids not updated",
                        file=sys.stderr,
                    )
                else:
                    _task_path_rel = _row["current_path"]
                    _task_path = PROJECT_ROOT / _task_path_rel
                    if not _task_path.exists():
                        print(
                            f"⚠️  S-BMK4 FR2: task file {_task_path} does not exist; "
                            f"wake_ids not updated",
                            file=sys.stderr,
                        )
                    else:
                        # Current extras, for the wake_ids already there
                        _task_extras = _row["extras"] or {}
                        _current_wake_ids: list = list(_task_extras.get("wake_ids") or [])
                        if wake_id not in _current_wake_ids:
                            _current_wake_ids.append(wake_id)
                            # Rewrite the extras block in the marker file.
                            # The extras block lives between `extras:` YAML key
                            # and the closing `@scry.entry.end` marker.
                            _task_text = _task_path.read_text(encoding="utf-8")
                            # Update the wake_ids field in the marker.
                            # Look for `wake_ids:` in the YAML block; replace or insert.
                            import re as _re_bmk4
                            _ids_yaml = (
                                "  wake_ids:\n"
                                + "".join(f"    - \"{_wid}\"\n" for _wid in _current_wake_ids)
                            )
                            if _re_bmk4.search(r"^\s*wake_ids:", _task_text, _re_bmk4.MULTILINE):
                                # Replace existing wake_ids block
                                _task_text = _re_bmk4.sub(
                                    r"(?m)^\s*wake_ids:(?:\n[ \t]+-[^\n]*)*\n",
                                    _ids_yaml,
                                    _task_text,
                                    count=1,
                                )
                            else:
                                # Insert before @scry.entry.end
                                _task_text = _task_text.replace(
                                    "@scry.entry.end",
                                    f"{_ids_yaml}@scry.entry.end",
                                    1,
                                )
                            _task_path.write_text(_task_text, encoding="utf-8")
        except Exception as _bmk4e:
            print(
                f"⚠️  S-BMK4 FR2: wake_ids append failed (non-fatal): {_bmk4e}",
                file=sys.stderr,
            )

        # S-BMK5 FR2: attribute this wake's cost to the active task.
        # Runs unconditionally (no env gate) after the S-BMK4 wake_ids
        # hook. Swallows ALL exceptions to protect the wake's exit path.
        # FR6: propagates NULL (not 0.0) for unknown models.
        # FR4: planning_cost_usd isolation is structural — planning passes
        #      do not set active_task_id, so this hook never runs for them.
        try:
            from agent.runtime.benchmark.bmk2_lifecycle import read_active_task_v2 as _rat_v2
            _bmk5_state_dir = TRACK_DIR / "state"
            _bmk5_task_id = _rat_v2(_bmk5_state_dir)
            if _bmk5_task_id:
                from agent.runtime.benchmark.bmk5_aggregator import attribute_task_cost as _attr_task
                # FR6: use None for unknown models (INV-BMK5-NULL-NOT-ZERO)
                _bmk5_cost = cost_usd if _model_has_pricing else None
                _attr_task(
                    task_id=_bmk5_task_id,
                    cost_usd=_bmk5_cost,
                    num_turns=int(num_turns or 0),
                    project_root=PROJECT_ROOT,
                )
        except Exception as _bmk5e:
            print(
                f"⚠️  S-BMK5 FR2: task cost attribution failed (non-fatal): {_bmk5e}",
                file=sys.stderr,
            )

        # Lifecycle reconciler run point 3: wake end, next to S-BMK4/5.
        _reconcile_lifecycle("wake-end")

        # Cost aggregator wake-end hook. Env-gated via
        # COST_AGGREGATOR_AUTOHOOK=1 (default off); the hook function
        # swallows ALL exceptions internally so a ledger problem
        # cannot crash the wake's exit path. Followup
        # 2026-05-20T12-50-00Z-wake-end-hook-wire-cost-aggregator.
        try:
            from .cost_aggregator.aggregator import process_wake_from_hook
            from datetime import datetime as _dt, timezone as _tz

            def _ts_to_iso(ts: int) -> str:
                return _dt.fromtimestamp(ts, tz=_tz.utc).strftime(
                    "%Y-%m-%dT%H:%M:%SZ"
                )

            process_wake_from_hook(
                transcript_path.parent,
                track=REFLECT_TRACK,
                wake_id=wake_id,
                db_path=PROJECT_ROOT / "agent" / "runtime" / "state.db",
                started_at=_ts_to_iso(started_at),
                ended_at=_ts_to_iso(ended_at),
            )
        except Exception as _ahe:
            print(
                f"⚠️  cost_aggregator autohook dispatch failed "
                f"(non-fatal): {_ahe}",
                file=sys.stderr,
            )

        # Event stream: emit wake.completed or wake.failed.
        # NOTE: Inside the finally block so it emits on ALL exit paths, including
        # exceptions that propagate out of the agent loop before the normal return.
        _exit_state = sleep_state()
        # Exception propagating out of the agent loop, if any; recorded as
        # last_error when nothing else explains an exit without sleep.
        _exc_in_flight = sys.exc_info()[1]
        try:
            duration_seconds = ended_at - started_at
            if _exit_state["called"]:
                _wake_summary = _exit_state.get("summary") or ""
                emit_event("wake.completed", track=REFLECT_TRACK, wake_id=wake_id, payload={
                    "duration_seconds": duration_seconds,
                    "cost_usd": cost_usd,
                    "num_turns": num_turns,
                    "summary": _wake_summary,
                })
                if sleep_watch.next_wake_seconds is not None and sleep_watch.next_wake_seconds > 0:
                    next_at_ts = ended_at + sleep_watch.next_wake_seconds
                    next_at_iso = datetime.fromtimestamp(next_at_ts, tz=timezone.utc).strftime(
                        "%Y-%m-%dT%H:%M:%SZ"
                    )
                    emit_event("wake.scheduled", track=REFLECT_TRACK, wake_id=wake_id, payload={
                        "next_wake_at": next_at_iso,
                        "next_wake_in_seconds": sleep_watch.next_wake_seconds,
                        "reason": "agent sleep call",
                    })
            else:
                emit_event("wake.failed", track=REFLECT_TRACK, wake_id=wake_id, payload={
                    "duration_seconds": duration_seconds,
                    "early_break_reason": _ledger_reason or "no sleep call",
                })
        except Exception as _ee:
            print(f"⚠️  events: wake exit event failed (non-fatal): {_ee}", file=sys.stderr)

        # The wake context record (context.json beside the transcript), written
        # before the exit write below clears the focus: the wake page's header
        # reads a finished wake's focus, summaries, starting messages and sends
        # from it (agent/lib/wake_context.py; originator request 90e78de0).
        try:
            import yaml as _yaml
            from agent.lib import wake_context as _wake_ctx
            try:
                _ctx_status = _yaml.safe_load((INSTANCE_DIR / "status.yaml").read_text()) or {}
            except Exception:
                _ctx_status = {}
            try:
                _ctx_progress = json.loads((INSTANCE_DIR / "progress-summary.json").read_text())
            except Exception:
                _ctx_progress = {}
            _wake_ctx.write_record(
                transcript_dir, wake=wake_id, track=REFLECT_TRACK, instance=REFLECT_INSTANCE,
                status=_ctx_status if isinstance(_ctx_status, dict) else {},
                progress=_ctx_progress if isinstance(_ctx_progress, dict) else {},
                sleep_summary=(_exit_state.get("summary") or None) if _exit_state["called"] else None,
                sent=list(_artifact_inbox_sent),
            )
        except Exception as _ctx_err:
            print(f"⚠️  wake context record not written (non-fatal): {_ctx_err}", file=sys.stderr)

        # Status channel (DR6): update status.yaml to idle or unhealthy based on exit.
        try:
            if _exit_state["called"]:
                mark_idle(REFLECT_TRACK, _exit_state.get("summary") or "")
                emit_event("track.idle", track=REFLECT_TRACK, wake_id=wake_id, payload={
                    "summary": _exit_state.get("summary") or "",
                })
                # Clean exit: clear any auth-failed backoff flag so the
                # originator-triggered clear resumes normal scheduling.
                try:
                    from agent.lib.auth_failed import clear_auth_failed_state as _clear_af
                    if _clear_af(TRACK_DIR):
                        print(
                            f"✅ auth-failed: cleared (clean exit)",
                            file=sys.stderr,
                        )
                except Exception as _af_clear_err:
                    print(
                        f"⚠️  auth-failed: clear on clean exit failed (non-fatal): {_af_clear_err}",
                        file=sys.stderr,
                    )
            else:
                # Determine exit reason from early_break_reason if available
                if _sig_received and not early_break_reason:
                    _exit_reason = "signal"
                elif early_break_reason and "stop" in early_break_reason.lower():
                    _exit_reason = "signal"
                elif early_break_reason and "budget" in early_break_reason.lower():
                    _exit_reason = "budget"
                else:
                    _exit_reason = "error"

                # Auth-failure classification: scan transcript for the
                # `authentication_failed` token.  When detected, override
                # `last_error` with the specific code "auth_failed", write the
                # backoff flag, and emit exactly one originator alert per spell.
                _last_error_override: "str | None" = early_break_reason
                try:
                    if _scan_transcript_for_auth_failure(transcript_path):
                        from agent.lib.auth_failed import (
                            record_auth_failure as _record_af,
                            mark_alert_sent as _mark_alert,
                        )
                        _af_state = _record_af(TRACK_DIR)
                        _last_error_override = "auth_failed"
                        _exit_reason = "error"
                        print(
                            f"🔐 auth-failed: classification triggered "
                            f"(count={_af_state.get('consecutive_count')}, "
                            f"retry_at={_af_state.get('retry_at')})",
                            file=sys.stderr,
                        )
                        # Send one alert per spell; _send_auth_failed_alert is
                        # defined above in wake.py and checks alert_sent_at.
                        try:
                            _alert_sent = _send_auth_failed_alert(
                                REFLECT_TRACK, _af_state, REFLECT_PROJECT_ROOT
                            )
                            if _alert_sent:
                                _mark_alert(TRACK_DIR)
                        except Exception as _ae:
                            print(
                                f"⚠️  auth-failed: alert failed (non-fatal): {_ae}",
                                file=sys.stderr,
                            )
                except Exception as _af_err:
                    print(
                        f"⚠️  auth-failed: detection failed (non-fatal): {_af_err}",
                        file=sys.stderr,
                    )

                # Never write an unhealthy exit with no error text: name the
                # signal, the SDK error result, or the exception in flight.
                if not _last_error_override:
                    _last_error_override = unclean_exit_error(
                        final_result,
                        _exc_in_flight,
                        _sig_received[0] if _sig_received else None,
                    )
                mark_unhealthy(REFLECT_TRACK, _exit_reason, error=_last_error_override, wake_id=wake_id)
        except Exception as _se:
            print(f"⚠️  status.yaml exit update failed (non-fatal): {_se}", file=sys.stderr)

        # Rate-limit hold: written (or removed) before the lock is
        # released, so no tick can start this holder in between.
        try:
            _apply_rate_limit_hold(
                bool(_exit_state.get("called")),
                final_result,
                _last_assistant_error,
                wake_id,
                now=ended_at,
            )
        except Exception as _rlh_err:
            print(f"⚠️  rate-limit hold update failed (non-fatal): {_rlh_err}", file=sys.stderr)

        # Remove PID lock file so next wake can acquire it.
        # Use INSTANCE_DIR so instance n>=1 wakes release their own lock.
        # Only this wake's own lock is removed: a file that holds another
        # pid belongs to another process and stays (agent/lib/wake_lock.py).
        try:
            _wake_lock_file = INSTANCE_DIR / "wake.lock"
            if not _release_own_wake_lock(_wake_lock_file):
                _other_pid = _read_wake_lock_pid(_wake_lock_file)
                if _other_pid is not None:
                    print(
                        f"⚠️  wake.lock holds pid {_other_pid}, not this "
                        f"wake's pid {os.getpid()}; left in place",
                        file=sys.stderr,
                    )
        except Exception as _wle:
            print(f"⚠️  failed to remove wake.lock: {_wle}", file=sys.stderr)

        # Synthetic instance retire (design.synthetic-track-instances~e05399ab §Phase1):
        # Instance n>=1 that called sleep(0) with no open followups retires.
        # Retire = wake.lock already removed above; next-wake-by left absent (no reschedule).
        # For Phase 1 this is a no-op beyond the lock removal already done; Phase 2 adds archive.
        if REFLECT_INSTANCE >= 1:
            _inst_exit = sleep_state()
            _sleep_secs = _inst_exit.get("next_wake_in_seconds")
            if not _sleep_secs:  # 0 or None — pause sentinel
                # Count open followups for this instance
                _inst_followup_dir = INSTANCE_DIR / "followup"
                _open_fups = 0
                if _inst_followup_dir.is_dir():
                    _open_fups = sum(
                        1 for _fp in _inst_followup_dir.glob("*.md")
                        if _fp.is_file() and not _fp.name.startswith(".")
                    )
                if _open_fups == 0:
                    print(
                        f"🏁 instance n={REFLECT_INSTANCE} retired (no followups, sleep=0)",
                        file=sys.stderr,
                    )
                    # lock already removed; next-wake-by absent → dispatcher won't fire

        # Belt-and-suspenders: clear any pause.requested on the way out.
        # The wake-start defensive clear is the load-bearing fix; this one
        # closes the gap so a stale flag is removed at the earliest possible
        # moment (immediately on wake-end) rather than persisting on disk
        # until the next wake fires.
        try:
            _pause_file_exit = INSTANCE_DIR / "pause.requested"
            if _pause_file_exit.exists():
                _pause_file_exit.unlink()
        except FileNotFoundError:
            pass
        except Exception as _pe2:
            print(f"⚠️  failed to clear pause.requested at wake exit (non-fatal): {_pe2}", file=sys.stderr)

    # _exit_state was assigned inside the finally block. Falls back to the default
    # {"called": False, "summary": ""} if the finally block was interrupted by a
    # secondary exception before _exit_state = sleep_state() was reached.
    state = _exit_state

    # If a signal was received and no other early_break_reason was set, record it.
    if _sig_received and not early_break_reason:
        early_break_reason = f"signal:{_sig_received[0]}"

    print("", file=sys.stderr)
    if state["called"]:
        print(f"💤 sleep: {state['summary']}", file=sys.stderr)
    else:
        print("⚠️  wake exited without calling sleep — hit a cap or other stop", file=sys.stderr)
    if early_break_reason:
        print(f"   {early_break_reason}", file=sys.stderr)

    if final_result is not None:
        cost = getattr(final_result, "total_cost_usd", None)
        if cost is not None:
            print(f"   cost: ${cost:.4f}", file=sys.stderr)
        turns = getattr(final_result, "num_turns", None)
        if turns is not None:
            print(f"   turns: {turns}", file=sys.stderr)

    # Log next-wake-by timestamp so the originator can see it in the tail log
    try:
        if NEXT_WAKE_BY.exists():
            ts_raw = NEXT_WAKE_BY.read_text().strip()
            ts_unix = int(ts_raw)
            now_unix = int(datetime.now(timezone.utc).timestamp())
            delta = ts_unix - now_unix
            if delta >= 0:
                mins, secs = divmod(delta, 60)
                hours, mins = divmod(mins, 60)
                if hours:
                    rel = f"in {hours}h{mins:02d}m{secs:02d}s"
                elif mins:
                    rel = f"in {mins}m{secs:02d}s"
                else:
                    rel = f"in {secs}s"
            else:
                rel = "immediate / past"
            ts_iso = datetime.fromtimestamp(ts_unix, tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(f"   next-wake-by: {ts_iso} ({rel})", file=sys.stderr)
        else:
            print("   next-wake-by: not set (paused; fires only on external signal)", file=sys.stderr)
    except Exception as e:
        print(f"   next-wake-by: (read failed: {e})", file=sys.stderr)

    return 0 if state["called"] else 1


_USAGE = """\
usage: reflect-wake [-h]

Runs one wake of a reflect track: the agent reads its inbox and its
followups, does the work, writes a report and sleeps.

reflect-wake takes no arguments. The track and the instance come from
the environment:

  REFLECT_TRACK      the track to wake (default: main)
  REFLECT_INSTANCE   the instance of that track (default: 0)

The dispatcher starts wakes on its own. To start one by hand, run
`reflect wake start <track>`.

A wake does not start while its instance's wake.lock holds the pid of
another running process: it prints one line, writes nothing and exits
with status 3.

  -h, --help   show this text and exit
"""


# main()'s exit when this machine has not claimed the instance.
_INSTALL_HOLD_EXIT = 4


def main(argv: "list[str] | None" = None) -> int:
    # Arguments: none are read. --help says so and starts nothing; any
    # other argument is refused, so a mistyped command is not a wake.
    _args = sys.argv[1:] if argv is None else list(argv)
    if _args:
        if any(_a in ("-h", "--help") for _a in _args):
            print(_USAGE, end="")
            return 0
        print(f"reflect-wake: unexpected argument: {_args[0]}", file=sys.stderr)
        print(_USAGE, end="", file=sys.stderr)
        return 2

    # Start guard: before anything is written, read this instance's
    # wake.lock. A live pid that is not this process's and not the
    # launcher's means a wake of this instance is running or starting;
    # this process prints one line and exits, having written nothing.
    _start_check = _check_wake_lock_start(INSTANCE_DIR / "wake.lock")
    if not _start_check.ok:
        print(
            _wake_lock_refusal_line(_start_check, INSTANCE_DIR / "wake.lock"),
            file=sys.stderr,
            flush=True,
        )
        return _WAKE_LOCK_HELD_EXIT
    # A wake started by hand on a machine that has not claimed the instance
    # does not run (code.install-hold~e4b08f89).
    from agent.runtime.lib import install_hold
    if install_hold.held(PROJECT_ROOT):
        print(
            "reflect-wake: this machine has not claimed the instance; "
            "no wake starts. See `reflect install show`.",
            file=sys.stderr,
            flush=True,
        )
        return _INSTALL_HOLD_EXIT
    # A model trial with no fallback model ends by turning its track off,
    # before any model call (agent/runtime/lib/model_trial.py).
    from agent.runtime.lib.model_trial import halt_if_over
    if halt_if_over(TRACK_DIR, PROJECT_ROOT):
        return 0
    _mark_running_wake()

    # Belt-and-suspenders human-track gate. Every spawn path (dispatcher,
    # start_wake, cmd_wake_start) already refuses to fire a wake on a
    # ``human.flag`` track. This catches any unanticipated future caller
    # before the supervisor burns model budget on a no-op wake.
    try:
        from agent.runtime.track_flags import is_human as _is_human
        if _is_human(TRACK_DIR):
            print(
                f"refused: track '{REFLECT_TRACK}' carries human.flag; "
                "wake supervisor will not run on a human-inbox track.",
                file=sys.stderr,
                flush=True,
            )
            return 2
    except Exception:
        # Defensive: never block startup on a precheck import error.
        pass
    # Telemetry: record only — wake is a subprocess of dispatch, which
    # owns the terminal and the flush. Never show notice from here.
    try:
        from agent.lib.telemetry import record_command
        record_command("reflect-wake")
    except Exception:  # noqa: BLE001
        pass
    return asyncio.run(_run_wake())


if __name__ == "__main__":
    sys.exit(main())
