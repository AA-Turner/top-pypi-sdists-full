# @scry.bind impl~ca010001 design.transcript-cost-aggregator~748c9396
"""Transcript cost aggregator package.

Per design.transcript-cost-aggregator~748c9396, this is the
deterministic out-of-wake parser + ledger that:

  1. Walks per-wake transcript.jsonl files.
  2. Sums per-AssistantMessage token usage.
  3. Applies an Anthropic-list rate card to compute cost_usd.
  4. Persists durable per-wake rows in a sqlite ledger.
  5. Exposes a Ledger implementation satisfying the
     ``agent.runtime.deliverable.f_actuals.Ledger`` protocol,
     so the deliverable primitive's at-close actuals path can
     read real per-wake costs from real transcripts.

Phase 1 scope (per directive 2026-05-20T12:31Z):

  - Single tenant ('internal') — no per-tenant rate cards.
  - Anthropic-list pricing only; no markup, no enterprise rates.
  - Local sqlite ledger at agent/runtime/state.db, table
    ``wake_cost``. No Cloudflare D1.
  - No transcript-pruning watchdog yet; Phase 1 is "if the file
    is on disk, we can parse it".

The package's public entry points:

  ``process_wake(wake_dir, *, deliverable_id, tenant_id)``
      Parse one wake's transcript and upsert one ledger row.

  ``SqliteLedger(db_path)``
      A Ledger implementation that
      ``deliverable.f_actuals.aggregate_actuals`` can consume.

  ``compute_cost_usd(usage, model)``
      Pure cost arithmetic — exposed for tests + callers that
      have already parsed usage.

The aggregator is non-LLM by construction (design §4.1) and
runs as an ordinary Python process, not as a wake.
"""

from __future__ import annotations

from .pricing import compute_cost_usd, ANTHROPIC_LIST_RATES
from .parser import (
    TranscriptParseError,
    WakeUsage,
    parse_transcript,
)
from .ledger import SqliteLedger, WakeCostRow
from .aggregator import (
    AggregatorError,
    BackfillRow,
    HOOK_ENV_VAR,
    LEGACY_TRACK_LABEL,
    backfill,
    process_wake,
    process_wake_from_hook,
)


__all__ = [
    "ANTHROPIC_LIST_RATES",
    "AggregatorError",
    "BackfillRow",
    "HOOK_ENV_VAR",
    "LEGACY_TRACK_LABEL",
    "SqliteLedger",
    "TranscriptParseError",
    "WakeCostRow",
    "WakeUsage",
    "backfill",
    "compute_cost_usd",
    "parse_transcript",
    "process_wake",
    "process_wake_from_hook",
]
