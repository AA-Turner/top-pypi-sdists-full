# @scry.bind impl~f0001001 spec.deliverable~5af0b171#FR1
# @scry.bind impl~f0001002 spec.deliverable~5af0b171#FR6
# @scry.bind impl~f0001003 spec.deliverable~5af0b171#DR8
# @scry.bind impl~f0001004 spec.deliverable~5af0b171#DR9
"""Module F — actuals aggregator (adapter to transcript-cost-aggregator).

Implements:

  FR1 actual_* fields  — produces the at-close actuals dict.
  FR6 step 1           — "Compute actuals" — sums and time math.
  DR8                  — actual_tracks_woken {count, set} consistency.
  DR9 Q1               — aggregate wake-time across every track that
                         attributed to the deliverable.

Public surface (one file, per decomposition):

  aggregate_actuals(deliverable_id, opened_at, closed_at, *, ledger)
    -> ActualsDict   # full aggregation from the ledger.

  incremental_apply(deliverable_id, wake_record, *, current_actuals,
                    closed_at=None)
    -> ActualsDict   # incremental application of one new wake record.

By construction `incremental_apply` over a sequence of records yields
the same ActualsDict as `aggregate_actuals` over the same set — that's
the F-J boundary that CT6 exercises.

F does NOT own:
  - the ledger itself (transcript-cost-aggregator owns; see
    design.transcript-cost-aggregator~748c9396).
  - drift_* fields (module G's close-out computes those).

The `Ledger` protocol below is a thin read-only adapter. A real
ledger implementation (sqlite, parquet, wakes.tsv) plugs in by
satisfying `iter_wakes_for_deliverable(deliverable_id)`. F never
mutates the ledger; the ledger writer is the transcript-cost-
aggregator, not F.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Iterable, Optional, Protocol

from agent.runtime.deliverable.a_marker import sync_tracks_woken


# ------------------------------------------------------------------
# Data shapes
# ------------------------------------------------------------------


@dataclass(frozen=True)
class WakeRecord:
    """F's view of one row in the per-wake cost ledger.

    This is the subset of `wake_cost` columns F actually needs. The
    full ledger schema is the transcript-cost-aggregator's concern;
    F adapts down to this projection so the F-J boundary is testable
    without dragging the full ledger into scope.

    Fields:
      wake_id          — unique wake identifier (string).
      track            — the track that ran the wake.
      started_at       — UTC datetime; wake start.
      ended_at         — UTC datetime; wake end.
      cost_usd         — float; the wake's cost. The "which cost basis"
                         (anthropic / tenant / customer-price) is
                         resolved by the ledger writer; F just sums
                         whichever the caller already chose to publish
                         on the record. By substrate convention this
                         is anthropic_cost_basis_usd for in-house
                         work and tenant_cost_basis_usd otherwise.
      assistant_turns  — int; sum of assistant messages in the wake.
      tokens_input     — int; raw input token sum (non-cache).
      tokens_output    — int; output token sum.
      external_calls   — int; count of non-substrate external API
                         calls observed in this wake. The precise
                         inclusion set is implementation-defined per
                         spec FR1 footnote on actual_external_calls;
                         the substrate's documented set is recorded
                         in agent/design/wake-cost-external-calls-
                         inclusion-set.md (see EXTERNAL_CALLS_DOC
                         below for the inline note while that doc is
                         pending).
    """

    wake_id: str
    track: str
    started_at: datetime
    ended_at: datetime
    cost_usd: float
    assistant_turns: int = 0
    tokens_input: int = 0
    tokens_output: int = 0
    external_calls: int = 0

    @property
    def duration_hours(self) -> float:
        """Wake duration in hours."""
        delta = self.ended_at - self.started_at
        return delta.total_seconds() / 3600.0


# Documentation hook for FR1's "implementation-defined" actual_external_calls
# inclusion set. Until the standalone doc lands, this string is the binding
# definition the substrate uses.
EXTERNAL_CALLS_DOC: str = (
    "actual_external_calls counts external (non-substrate) API calls "
    "observed in the wake. Counted: Anthropic API messages tool calls "
    "to non-mcp__reflect__* MCP servers, outbound HTTP/HTTPS via Bash "
    "(curl/wget). Not counted: scry MCP tool calls, reflect MCP tool "
    "calls, filesystem reads/writes, the model's own message turns "
    "(those are counted via assistant_turns)."
)


# Type alias for the actuals payload F produces.
ActualsDict = dict[str, Any]


# ------------------------------------------------------------------
# Ledger protocol (read-only)
# ------------------------------------------------------------------


class Ledger(Protocol):
    """Read-only adapter onto the per-wake cost ledger.

    The transcript-cost-aggregator owns the writer; F only reads.
    """

    def iter_wakes_for_deliverable(
        self, deliverable_id: str
    ) -> Iterable[WakeRecord]:
        """Yield every WakeRecord whose attribution resolved to
        `deliverable_id`. Order is not guaranteed; F aggregates
        order-independently (sums + max).
        """
        ...


# ------------------------------------------------------------------
# In-memory reference ledger (for tests + bootstrap)
# ------------------------------------------------------------------


@dataclass
class InMemoryLedger:
    """A trivial Ledger implementation backed by a Python list.

    Used by:
      - module J (CTs) to exercise F against deterministic input.
      - the bootstrap deliverable build, until a real wake_cost
        ledger is wired by the transcript-cost-aggregator.

    Production ledgers will replace this with an sqlite/parquet/
    wakes.tsv adapter that satisfies the Ledger protocol.
    """

    rows: list[tuple[str, WakeRecord]] = field(default_factory=list)
    # rows: list of (deliverable_id, WakeRecord)

    def add(self, deliverable_id: str, record: WakeRecord) -> None:
        self.rows.append((deliverable_id, record))

    def iter_wakes_for_deliverable(
        self, deliverable_id: str
    ) -> Iterable[WakeRecord]:
        for did, rec in self.rows:
            if did == deliverable_id:
                yield rec


# ------------------------------------------------------------------
# Time helpers
# ------------------------------------------------------------------


def _wall_clock_hours(opened_at: datetime, closed_at: datetime) -> float:
    delta = closed_at - opened_at
    return delta.total_seconds() / 3600.0


# ------------------------------------------------------------------
# Aggregation
# ------------------------------------------------------------------


def _zero_actuals() -> ActualsDict:
    """The neutral actuals — the identity element for incremental.

    Returned by aggregate_actuals when the ledger has zero rows for
    the deliverable. A close on this is still legal but typically
    rare; the close-out flow (G) decides what to do.
    """
    return {
        "actual_cost_usd": 0.0,
        "actual_wakes": 0,
        "actual_wake_time_hours": 0.0,
        "actual_wall_clock_hours": 0.0,
        "actual_turns": 0,
        "actual_tokens_input": 0,
        "actual_tokens_output": 0,
        "actual_tracks_woken": 0,
        "actual_tracks_woken_set": "",
        "actual_external_calls": 0,
    }


def aggregate_actuals(
    deliverable_id: str,
    opened_at: datetime,
    closed_at: datetime,
    *,
    ledger: Ledger,
) -> ActualsDict:
    """Compute the full FR1 `actual_*` fields by summing the ledger.

    `actual_wall_clock_hours` comes from `(closed_at - opened_at)` per
    FR6 step 1. The remaining `actual_*` fields are summed across
    every wake the ledger reports attributed to this deliverable,
    aggregated across all tracks (DR9 Q1).

    The output dict is what G writes onto the marker; G computes
    `drift_*_pct` from these.
    """
    actuals = _zero_actuals()
    actuals["actual_wall_clock_hours"] = _wall_clock_hours(
        opened_at, closed_at
    )
    tracks_seen: list[str] = []
    for rec in ledger.iter_wakes_for_deliverable(deliverable_id):
        actuals["actual_cost_usd"] += rec.cost_usd
        actuals["actual_wakes"] += 1
        actuals["actual_wake_time_hours"] += rec.duration_hours
        actuals["actual_turns"] += rec.assistant_turns
        actuals["actual_tokens_input"] += rec.tokens_input
        actuals["actual_tokens_output"] += rec.tokens_output
        actuals["actual_external_calls"] += rec.external_calls
        tracks_seen.append(rec.track)
    count, set_str = sync_tracks_woken(tracks_seen)
    actuals["actual_tracks_woken"] = count
    actuals["actual_tracks_woken_set"] = set_str
    return actuals


# ------------------------------------------------------------------
# Incremental application
# ------------------------------------------------------------------


def incremental_apply(
    deliverable_id: str,
    wake_record: WakeRecord,
    *,
    current_actuals: Optional[ActualsDict] = None,
    opened_at: Optional[datetime] = None,
    closed_at: Optional[datetime] = None,
) -> ActualsDict:
    """Fold one new WakeRecord into a running actuals dict.

    The wake-end hook (module E) calls this on every wake whose
    attribution resolved to `deliverable_id`. Result MUST be
    mathematically equal (token sums, set union, hour sums, etc.) to
    `aggregate_actuals` over the same set of records.

    `current_actuals=None` is the "no actuals yet" path — uses zero.

    `opened_at`/`closed_at`:
      - If both are provided, `actual_wall_clock_hours` is set from
        their delta. This is the close-time call path.
      - If neither is provided, `actual_wall_clock_hours` is left
        untouched (the running value carries forward). This is the
        per-wake path: the deliverable is still open, wall-clock will
        be recomputed at close.
    """
    if current_actuals is None:
        actuals = _zero_actuals()
    else:
        actuals = dict(current_actuals)
        # Carry forward; ensure all keys present (defensive).
        for k, v in _zero_actuals().items():
            actuals.setdefault(k, v)

    actuals["actual_cost_usd"] = (
        float(actuals["actual_cost_usd"]) + wake_record.cost_usd
    )
    actuals["actual_wakes"] = int(actuals["actual_wakes"]) + 1
    actuals["actual_wake_time_hours"] = (
        float(actuals["actual_wake_time_hours"])
        + wake_record.duration_hours
    )
    actuals["actual_turns"] = (
        int(actuals["actual_turns"]) + wake_record.assistant_turns
    )
    actuals["actual_tokens_input"] = (
        int(actuals["actual_tokens_input"]) + wake_record.tokens_input
    )
    actuals["actual_tokens_output"] = (
        int(actuals["actual_tokens_output"]) + wake_record.tokens_output
    )
    actuals["actual_external_calls"] = (
        int(actuals["actual_external_calls"])
        + wake_record.external_calls
    )

    # Union the track into the set.
    existing_set = actuals.get("actual_tracks_woken_set", "") or ""
    existing_tracks = [t for t in existing_set.split(",") if t]
    existing_tracks.append(wake_record.track)
    count, set_str = sync_tracks_woken(existing_tracks)
    actuals["actual_tracks_woken"] = count
    actuals["actual_tracks_woken_set"] = set_str

    if opened_at is not None and closed_at is not None:
        actuals["actual_wall_clock_hours"] = _wall_clock_hours(
            opened_at, closed_at
        )

    return actuals
