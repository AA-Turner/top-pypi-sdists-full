# @scry.bind impl~ce010004 design.cost-estimator-api~fdf6a34e#2a
# @scry.bind impl~ce010005 spec.deliverable~5af0b171#FR6
"""Local CorpusPublisher implementation.

Satisfies ``agent.runtime.deliverable.h_publisher.CorpusPublisher``
so the deliverable primitive's close-out flow (g_closeout.py step
6) can publish closed deliverable markers to the estimator corpus
without standing up D1 first.

What this module owns:

  ``LocalCorpusPublisher(corpus, *, source='internal',
                         tenant_id='internal',
                         node_id=None)``
    A publisher that, on receiving a closed marker, extracts the
    relevant fields, applies anonymization §3a (label
    classification) + §3c (tenant-id hash), and upserts a row
    into the local sqlite corpus.

Anonymization §3b (LLM-rewrite to generalized scope_summary) is
intentionally a no-op in Phase 1 — the directive said no LLM
dependency yet. The ``scope_summary`` column is populated with
the first 200 chars of the marker's ``summary`` for internal
rows, where PII concerns are lower; customer rows would skip
this step until 3b is implemented.

What this module does NOT own:

  - Computing actuals (that's the deliverable primitive's F).
  - Deciding whether to publish (that's G's
    ``publish_with_retry`` + the ``published_at`` sentinel).
  - The estimator query path (that's ``Estimator``).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Optional

# The h_publisher Protocol expects this exact shape. We accept
# `Any` to keep the boundary loose at type-check time; H's
# Protocol is structurally checked at runtime when G hands the
# marker over.
from agent.runtime.deliverable.h_publisher import (
    CorpusPublisher,
    PublishError,
)

from .classifier import classify_scope
from .corpus import CorpusRow, SqliteCorpus, hash_tenant_id


def _now_iso() -> str:
    return datetime.now(tz=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass
class LocalCorpusPublisher:
    """A CorpusPublisher that writes into a local SqliteCorpus.

    Phase 1 implementation. Production D1 publisher will satisfy
    the same Protocol shape (the constructor takes a different
    corpus type, but ``publish`` is identical).

    Construction args:
      corpus      — the SqliteCorpus to write into.
      source      — 'internal' (default) or 'gateway_customer'.
      tenant_id   — raw tenant id for the close. Hashed before
                    storage per design §3c.
      node_id     — optional substrate node identifier; None in
                    single-node Phase 1.
      key_owner   — 'reflect' (default) or 'customer'. Used by
                    the estimator's weighting logic when sources
                    diverge.
    """

    corpus: SqliteCorpus
    source: str = "internal"
    tenant_id: str = "internal"
    node_id: Optional[str] = None
    key_owner: str = "reflect"

    def publish(self, marker: Any) -> None:
        """Implements ``h_publisher.CorpusPublisher.publish``.

        Per Protocol contract: MAY raise any exception. G's
        ``publish_with_retry`` swallows exceptions and returns a
        failed ``PublishOutcome`` so the close itself is never
        rolled back. We raise ``PublishError`` on validation
        failures so the failure shape is consistent with H's
        reference publishers.
        """
        try:
            row = self._row_from_marker(marker)
        except KeyError as exc:
            raise PublishError(
                f"LocalCorpusPublisher: marker missing required "
                f"field: {exc}"
            ) from exc
        except Exception as exc:  # pragma: no cover — defensive
            raise PublishError(
                f"LocalCorpusPublisher: failed to extract row "
                f"from marker {getattr(marker, 'id', '?')!r}: "
                f"{exc}"
            ) from exc
        self.corpus.upsert(row)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _row_from_marker(self, marker: Any) -> CorpusRow:
        """Build a CorpusRow from a closed deliverable marker.

        Extracts the at-close FR1 actuals, classifies the scope
        text, hashes the tenant id, and assembles the row.
        Tolerates a missing closed_at gracefully — falls back to
        ``now`` — but the deliverable primitive's G should
        always supply it.
        """
        marker_id = getattr(marker, "id", None)
        if not marker_id:
            raise KeyError("id")

        extras = dict(getattr(marker, "extras", {}) or {})

        # Scope text: the marker's summary field (FR1 core).
        scope_text = (
            getattr(marker, "summary", None)
            or extras.get("scope_text")
            or extras.get("summary")
            or ""
        )
        cls = classify_scope(scope_text)

        # Actuals; defaults of None preserve the corpus column
        # semantics (NULL ⇒ "not known", not 0).
        actual_cost = extras.get("actual_cost_usd")
        if actual_cost is None:
            # The marker must have actuals at close per FR1;
            # missing means the publisher was called too early.
            raise KeyError("actual_cost_usd")

        closed_at = (
            extras.get("closed_at") or extras.get("published_at") or _now_iso()
        )

        scope_summary = scope_text[:200] if scope_text else None

        return CorpusRow(
            id=marker_id,
            source=self.source,
            node_id=self.node_id,
            tenant_id_hash=hash_tenant_id(self.tenant_id),
            scope_label=cls.label,
            scope_summary=scope_summary,
            cost_usd=float(actual_cost),
            wakes=_opt_int(extras.get("actual_wakes")),
            wall_clock_hours=_opt_float(
                extras.get("actual_wall_clock_hours")
            ),
            wake_time_hours=_opt_float(
                extras.get("actual_wake_time_hours")
            ),
            turns=_opt_int(extras.get("actual_turns")),
            tokens_input=_opt_int(extras.get("actual_tokens_input")),
            tokens_output=_opt_int(extras.get("actual_tokens_output")),
            model=extras.get("model"),
            closed_at=closed_at,
            published_at=_now_iso(),
            key_owner=self.key_owner,
            corpus_weight=1.0,
        )


def _opt_int(v: Any) -> Optional[int]:
    if v is None:
        return None
    return int(v)


def _opt_float(v: Any) -> Optional[float]:
    if v is None:
        return None
    return float(v)


__all__ = [
    "LocalCorpusPublisher",
]
