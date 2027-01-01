# @scry.bind impl~ce010006 design.cost-estimator-api~fdf6a34e#5
"""Cost estimator query surface.

Per design §5 + the directive's acceptance criteria:

  estimate_cost(work_description)       -> EstimateRange (USD)
  estimate_wakes(work_description)      -> EstimateRange (int)
  estimate_wall_clock(work_description) -> EstimateRange (hrs)

Plus the richer ``estimate(scope_text)`` that returns the full
design §5 payload (cost + wakes + wall-clock + closest analogs +
corpus stats).

Phase 1 retrieval (per design §9 originator decision):
  - Exact-label match against the SCOPE_TAXONOMY classifier.
  - Sort matched rows by ``closed_at`` desc (recency proxy).
  - Compute percentile bounds (p20/p50/p80) over the matched
    rows' cost/wakes/wall-clock.

Embedding-based similarity is deferred to v2 once the corpus
has N>50 rows; at small N percentile ranges are the right tool.

Confidence handling:
  - Zero matches → ``NoAnalogsAvailable`` raised (or a fallback
    range if ``allow_fallback=True``).
  - One match → range collapses to {low: mid: high} all equal.
  - N matches → real percentile band.

Per design §5 the estimator does not call an LLM in Phase 1.
The label classifier is the single inference step, and it is
deterministic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .classifier import classify_scope
from .corpus import CorpusRow, SqliteCorpus


class NoAnalogsAvailable(Exception):
    """Raised when no corpus rows match the scope label.

    Callers may choose to catch this and present a "no estimate
    available — corpus is empty for this category" message, or
    fall back to whole-corpus statistics.
    """


@dataclass(frozen=True)
class EstimateRange:
    """Low/mid/high triple for one estimated dimension."""

    low: float
    mid: float
    high: float
    sample_n: int


@dataclass(frozen=True)
class AnalogRow:
    """A single closest-analog descriptor returned in the response."""

    id: str
    scope_label: str
    cost_usd: float
    wakes: Optional[int]
    wall_clock_hours: Optional[float]
    similarity: float
    corpus_weight: float


@dataclass(frozen=True)
class EstimateResult:
    """Full estimate response — mirrors design §5 payload shape.

    Fields:
      cost_usd          — EstimateRange in USD.
      wakes             — EstimateRange in wake count.
      wall_clock_hours  — EstimateRange in hours.
      scope_label       — Classifier output (the matched label).
      closest_analogs   — Top-k matched corpus rows.
      total_rows        — Total corpus size at query time.
      source_split      — Counts by 'internal' / 'gateway_customer'.
    """

    cost_usd: EstimateRange
    wakes: EstimateRange
    wall_clock_hours: EstimateRange
    scope_label: str
    closest_analogs: tuple[AnalogRow, ...]
    total_rows: int
    source_split: dict[str, int]


def _percentile(values: list[float], pct: float) -> float:
    """Compute a linear-interpolated percentile on a list of floats.

    ``pct`` is 0.0–1.0. Empty list → 0.0 (callers guard against
    this; the function should not be called with no data).
    """
    if not values:
        return 0.0
    sorted_vals = sorted(values)
    if len(sorted_vals) == 1:
        return sorted_vals[0]
    rank = pct * (len(sorted_vals) - 1)
    lower = int(rank)
    upper = min(lower + 1, len(sorted_vals) - 1)
    frac = rank - lower
    return sorted_vals[lower] * (1 - frac) + sorted_vals[upper] * frac


def _range_for_column(
    rows: list[CorpusRow], attr: str
) -> EstimateRange:
    """Compute an EstimateRange over one column of the matched rows.

    Skips rows whose attribute is None (the column was not
    populated at corpus-write time). Returns a zero range if no
    non-null values exist.
    """
    vals: list[float] = []
    for r in rows:
        v = getattr(r, attr, None)
        if v is None:
            continue
        vals.append(float(v))
    if not vals:
        return EstimateRange(low=0.0, mid=0.0, high=0.0, sample_n=0)
    return EstimateRange(
        low=_percentile(vals, 0.20),
        mid=_percentile(vals, 0.50),
        high=_percentile(vals, 0.80),
        sample_n=len(vals),
    )


def _similarity(row: CorpusRow, scope_label: str) -> float:
    """Phase 1 similarity: 1.0 iff label matches, else 0.

    Replaced by cosine-similarity-over-embeddings in v2 when
    corpus reaches N>50.
    """
    return 1.0 if row.scope_label == scope_label else 0.0


class Estimator:
    """Query the corpus to estimate cost/wakes/wall-clock.

    Construction:
      Estimator(corpus, *, top_k=5)

    The same Estimator instance can serve both substrate-self-
    scoping estimates (e.g. "how much will this declared
    deliverable cost?") and customer-facing estimates (when
    backed by the D1 corpus instead of local sqlite). The query
    path is identical.
    """

    def __init__(
        self, corpus: SqliteCorpus, *, top_k: int = 5
    ) -> None:
        self.corpus = corpus
        self.top_k = top_k

    # ------------------------------------------------------------------
    # Single-dimension query helpers (directive acceptance)
    # ------------------------------------------------------------------

    def estimate_cost(self, work_description: str) -> EstimateRange:
        """Return an EstimateRange for cost_usd."""
        result = self.estimate(work_description)
        return result.cost_usd

    def estimate_wakes(self, work_description: str) -> EstimateRange:
        """Return an EstimateRange for wake count."""
        result = self.estimate(work_description)
        return result.wakes

    def estimate_wall_clock(
        self, work_description: str
    ) -> EstimateRange:
        """Return an EstimateRange for wall-clock hours."""
        result = self.estimate(work_description)
        return result.wall_clock_hours

    # ------------------------------------------------------------------
    # Full estimate — design §5 response payload
    # ------------------------------------------------------------------

    def estimate(
        self,
        work_description: str,
        *,
        allow_fallback: bool = True,
    ) -> EstimateResult:
        """Return the full design §5 payload for *work_description*.

        Steps:
          1. Classify into a scope_label.
          2. Fetch corpus rows matching that label.
          3. If empty and ``allow_fallback`` is False, raise
             ``NoAnalogsAvailable``. If True, fall back to all
             rows in the corpus (the broadest possible analog).
          4. Compute percentile ranges over cost, wakes, hours.
          5. Build closest_analogs from top_k rows by recency.
          6. Return EstimateResult.
        """
        cls = classify_scope(work_description)
        scope_label = cls.label

        rows = self.corpus.rows_by_label(scope_label)
        used_fallback = False
        if not rows:
            if not allow_fallback:
                raise NoAnalogsAvailable(
                    f"no corpus rows for label {scope_label!r}"
                )
            # Fallback: use any rows we have, regardless of label.
            rows = self.corpus.all_rows()
            used_fallback = True
            if not rows:
                # Corpus is genuinely empty — return zero ranges
                # rather than raising; the caller can detect
                # sample_n=0 in the response.
                empty = EstimateRange(0.0, 0.0, 0.0, 0)
                return EstimateResult(
                    cost_usd=empty,
                    wakes=empty,
                    wall_clock_hours=empty,
                    scope_label=scope_label,
                    closest_analogs=(),
                    total_rows=0,
                    source_split={},
                )

        cost_range = _range_for_column(rows, "cost_usd")
        wakes_range = _range_for_column(rows, "wakes")
        wall_range = _range_for_column(rows, "wall_clock_hours")

        analog_rows = rows[: self.top_k]
        analogs = tuple(
            AnalogRow(
                id=r.id,
                scope_label=r.scope_label,
                cost_usd=r.cost_usd,
                wakes=r.wakes,
                wall_clock_hours=r.wall_clock_hours,
                similarity=(
                    _similarity(r, scope_label)
                    if not used_fallback
                    else 0.5
                ),
                corpus_weight=r.corpus_weight,
            )
            for r in analog_rows
        )

        return EstimateResult(
            cost_usd=cost_range,
            wakes=wakes_range,
            wall_clock_hours=wall_range,
            scope_label=scope_label,
            closest_analogs=analogs,
            total_rows=self.corpus.total_rows(),
            source_split=self.corpus.count_by_source(),
        )


__all__ = [
    "AnalogRow",
    "EstimateRange",
    "EstimateResult",
    "Estimator",
    "NoAnalogsAvailable",
]
