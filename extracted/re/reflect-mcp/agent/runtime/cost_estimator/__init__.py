# @scry.bind impl~ce010001 design.cost-estimator-api~fdf6a34e
"""Cost estimator package.

Per design.cost-estimator-api~fdf6a34e, this is:

  1. The local sqlite mirror of the customer-facing
     ``estimator_corpus`` D1 table — a queryable corpus of
     closed deliverables.
  2. A ``CorpusPublisher`` implementation satisfying the
     ``agent.runtime.deliverable.h_publisher.CorpusPublisher``
     protocol, so step 6 of the deliverable primitive's close-
     out flow (g_closeout.py) actually publishes somewhere.
  3. The estimator API surface
     (``estimate_cost`` / ``estimate_wakes`` /
      ``estimate_wall_clock``) the directive calls out, used by
     the substrate (and eventually customers via reflecttech.ai)
     to predict an unrun job's cost from a scope description.

Phase 1 scope (resolved per design §9 — originator decisions
2026-05-20T04:08Z):

  - Single D1-shape ``estimator_corpus`` table, mirrored locally
    in sqlite at ``agent/runtime/state.db`` for the substrate.
  - Source = ``'internal'`` only; gateway customer source is
    deferred to when the gateway exists.
  - Anonymization 3a only (categorical-label classification);
    3b LLM-rewrite + 3c tenant-id hashing are scaffolded but
    LLM-rewrite is no-op in Phase 1 (no LLM dependency).
  - Analog retrieval = exact-label match + sort-by-similarity
    of cost range (no embeddings until N>50).
  - Estimator percentile ranges (p20/p50/p80) over matched
    analogs.

Public surface:

  ``SqliteCorpus(db_path)``
      The corpus store. Backs publish + query.

  ``LocalCorpusPublisher(corpus)``
      A ``CorpusPublisher`` G can call at deliverable close.

  ``Estimator(corpus)``
      The query side. Exposes ``estimate_cost``,
      ``estimate_wakes``, ``estimate_wall_clock``, and the
      richer ``estimate(scope_text)`` that returns the design §5
      payload.

  ``classify_scope(scope_text)``
      The keyword classifier (anonymization 3a).
"""

from __future__ import annotations

from .corpus import SqliteCorpus, CorpusRow, ESTIMATOR_SCHEMA_DDL
from .classifier import classify_scope, SCOPE_TAXONOMY
from .publisher import LocalCorpusPublisher
from .estimator import (
    Estimator,
    EstimateResult,
    EstimateRange,
    NoAnalogsAvailable,
)


__all__ = [
    "CorpusRow",
    "ESTIMATOR_SCHEMA_DDL",
    "EstimateRange",
    "EstimateResult",
    "Estimator",
    "LocalCorpusPublisher",
    "NoAnalogsAvailable",
    "SCOPE_TAXONOMY",
    "SqliteCorpus",
    "classify_scope",
]
