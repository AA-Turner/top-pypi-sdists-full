# @scry.bind impl~ce010007 design.cost-estimator-api~fdf6a34e
"""Conformance tests for cost_estimator.

CT-CE1  classify_scope returns labels from SCOPE_TAXONOMY only.
CT-CE2  hash_tenant_id is deterministic + collision-resistant
        (different tenants → different hashes; same tenant
        twice → same hash).
CT-CE3  LocalCorpusPublisher satisfies h_publisher.CorpusPublisher
        — accepts a closed deliverable marker, writes a corpus
        row whose actuals fields are extracted correctly.
CT-CE4  Estimator returns deterministic percentile ranges over a
        seeded corpus.
CT-CE5  Estimator.estimate_cost/wakes/wall_clock dispatch
        consistently with Estimator.estimate (single source of
        truth).
CT-CE6  end-to-end: G.close_scoped → LocalCorpusPublisher.publish
        → SqliteCorpus.upsert → Estimator returns a matching
        estimate. This is the directive's headline acceptance
        criterion: close → publish → estimate.

Invocation:
  python -m agent.runtime.cost_estimator.conformance
"""

from __future__ import annotations

import sys
import tempfile
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.runtime.cost_estimator import (
    Estimator,
    LocalCorpusPublisher,
    SCOPE_TAXONOMY,
    SqliteCorpus,
    classify_scope,
)
from agent.runtime.cost_estimator.corpus import (
    CorpusRow,
    hash_tenant_id,
)


def _ok(name: str, ok: bool, detail: str = "") -> None:
    mark = "PASS" if ok else "FAIL"
    sys.stdout.write(f"  [{mark}] {name}")
    if detail:
        sys.stdout.write(f" — {detail}")
    sys.stdout.write("\n")
    if not ok:
        raise AssertionError(name)


def ct_ce1_classifier_taxonomy() -> None:
    """All returned labels are members of SCOPE_TAXONOMY."""
    samples = [
        "Build a Cloudflare deploy script for the dashboard",
        "Investigation into the Acme corruption scandal",
        "Single-file rename refactor",
        "Multi-track spec for the new auth system",
        "Research the regulatory landscape of stablecoins",
        "Some completely off-topic gibberish about kittens",
    ]
    for s in samples:
        r = classify_scope(s)
        _ok(
            f"CT-CE1 label in taxonomy: {r.label!r}",
            r.label in SCOPE_TAXONOMY,
        )
    # Empty input -> 'other'.
    _ok(
        "CT-CE1 empty -> other",
        classify_scope("").label == "other",
    )


def ct_ce2_tenant_hash() -> None:
    """hash_tenant_id deterministic + distinct across tenants."""
    h_a1 = hash_tenant_id("acme")
    h_a2 = hash_tenant_id("acme")
    h_b1 = hash_tenant_id("beta")
    _ok("CT-CE2 deterministic", h_a1 == h_a2)
    _ok("CT-CE2 distinct tenants -> distinct hashes", h_a1 != h_b1)
    _ok("CT-CE2 hex length", len(h_a1) == 64)


# Fake marker class so we don't depend on a_marker import shape.
@dataclass
class _FakeMarker:
    id: str
    summary: str = ""
    extras: dict = field(default_factory=dict)


def ct_ce3_publisher_writes_row() -> None:
    """LocalCorpusPublisher.publish writes a corpus row."""
    with tempfile.TemporaryDirectory() as td:
        corpus = SqliteCorpus(Path(td) / "estimator.db")
        publisher = LocalCorpusPublisher(corpus=corpus)

        marker = _FakeMarker(
            id="deliverable.cost-aggregator-impl~aaaa1111",
            summary=(
                "Implement the transcript cost aggregator + "
                "estimator under agent/runtime/. Build the "
                "Cloudflare deploy hook later."
            ),
            extras={
                "actual_cost_usd": 1.23,
                "actual_wakes": 3,
                "actual_wall_clock_hours": 2.5,
                "actual_wake_time_hours": 1.1,
                "actual_turns": 22,
                "actual_tokens_input": 120000,
                "actual_tokens_output": 8000,
                "model": "claude-opus-4-7",
                "closed_at": "2026-05-20T13:00:00Z",
            },
        )
        publisher.publish(marker)
        row = corpus.fetch_by_id(marker.id)
        _ok("CT-CE3 row written", row is not None)
        _ok("CT-CE3 cost matches", abs(row.cost_usd - 1.23) < 1e-9)
        _ok("CT-CE3 wakes matches", row.wakes == 3)
        _ok("CT-CE3 model recorded", row.model == "claude-opus-4-7")
        # The summary contains 'cloudflare' + 'deploy' keywords,
        # but the agent / runtime primitive bucket has higher
        # priority in declaration order, so check it's in taxonomy
        _ok(
            "CT-CE3 scope_label in taxonomy",
            row.scope_label in SCOPE_TAXONOMY,
        )
        _ok(
            "CT-CE3 tenant_id_hash is hashed",
            row.tenant_id_hash != "internal" and len(row.tenant_id_hash) == 64,
        )
        corpus.close()


def ct_ce4_estimator_percentiles() -> None:
    """Estimator returns deterministic ranges over a seeded corpus."""
    with tempfile.TemporaryDirectory() as td:
        corpus = SqliteCorpus(Path(td) / "estimator.db")
        # Seed 5 rows under "agent / runtime primitive"
        for i, cost in enumerate([0.10, 0.20, 0.50, 1.00, 5.00]):
            corpus.upsert(CorpusRow(
                id=f"deliverable.seed-{i}~ffff{i:04x}",
                source="internal",
                node_id=None,
                tenant_id_hash=hash_tenant_id("internal"),
                scope_label="agent / runtime primitive",
                scope_summary="seed",
                cost_usd=cost,
                wakes=i + 1,
                wall_clock_hours=float(i + 1) * 0.5,
                wake_time_hours=float(i + 1) * 0.25,
                turns=10 * (i + 1),
                tokens_input=1000 * (i + 1),
                tokens_output=200 * (i + 1),
                model="claude-opus-4-7",
                closed_at=f"2026-05-{20 - i:02d}T12:00:00Z",
                published_at="2026-05-20T13:00:00Z",
            ))

        est = Estimator(corpus)
        r = est.estimate("Build an agent runtime primitive for X")
        _ok("CT-CE4 scope_label matched", r.scope_label == "agent / runtime primitive")
        # Percentiles over [0.10, 0.20, 0.50, 1.00, 5.00]:
        # p20 between 0.10 and 0.20; p50 = 0.50; p80 between 1.00 and 5.00.
        _ok(
            "CT-CE4 p50 (mid) = 0.50",
            abs(r.cost_usd.mid - 0.50) < 1e-9,
            detail=f"got {r.cost_usd.mid}",
        )
        _ok(
            "CT-CE4 low <= mid <= high",
            r.cost_usd.low <= r.cost_usd.mid <= r.cost_usd.high,
        )
        _ok("CT-CE4 sample_n = 5", r.cost_usd.sample_n == 5)
        _ok("CT-CE4 closest analogs returned",
            len(r.closest_analogs) > 0)
        corpus.close()


def ct_ce5_dispatch_consistency() -> None:
    """estimate_cost/wakes/wall_clock match Estimator.estimate."""
    with tempfile.TemporaryDirectory() as td:
        corpus = SqliteCorpus(Path(td) / "estimator.db")
        corpus.upsert(CorpusRow(
            id="deliverable.x~1111aaaa",
            source="internal",
            node_id=None,
            tenant_id_hash=hash_tenant_id("internal"),
            scope_label="deploy / infrastructure change",
            scope_summary="deploy stuff",
            cost_usd=0.42,
            wakes=2,
            wall_clock_hours=1.5,
            wake_time_hours=0.6,
            turns=14,
            tokens_input=12000,
            tokens_output=1500,
            model="claude-opus-4-7",
            closed_at="2026-05-20T12:00:00Z",
            published_at="2026-05-20T13:00:00Z",
        ))
        est = Estimator(corpus)
        task = "Deploy the new dashboard worker to Cloudflare"
        full = est.estimate(task)
        _ok(
            "CT-CE5 estimate_cost agrees",
            est.estimate_cost(task).mid == full.cost_usd.mid,
        )
        _ok(
            "CT-CE5 estimate_wakes agrees",
            est.estimate_wakes(task).mid == full.wakes.mid,
        )
        _ok(
            "CT-CE5 estimate_wall_clock agrees",
            est.estimate_wall_clock(task).mid
            == full.wall_clock_hours.mid,
        )
        corpus.close()


def ct_ce6_close_publish_estimate_e2e() -> None:
    """End-to-end: close (simulated) → publish → estimate."""
    with tempfile.TemporaryDirectory() as td:
        corpus = SqliteCorpus(Path(td) / "estimator.db")
        publisher = LocalCorpusPublisher(corpus=corpus)
        # Simulate three closes against the same scope category.
        for i, (cost, wakes, hours) in enumerate([
            (0.30, 2, 1.0),
            (0.60, 3, 2.0),
            (1.20, 5, 3.5),
        ]):
            marker = _FakeMarker(
                id=f"deliverable.runtime-feat-{i}~dddd{i:04x}",
                summary="Add a new agent / runtime primitive for X",
                extras={
                    "actual_cost_usd": cost,
                    "actual_wakes": wakes,
                    "actual_wall_clock_hours": hours,
                    "actual_wake_time_hours": hours * 0.4,
                    "actual_turns": 20,
                    "actual_tokens_input": 50000,
                    "actual_tokens_output": 3000,
                    "model": "claude-opus-4-7",
                    "closed_at": f"2026-05-{18 + i:02d}T12:00:00Z",
                },
            )
            publisher.publish(marker)
        est = Estimator(corpus)
        new_task = "Implement a new agent / runtime primitive for cost rollup"
        result = est.estimate(new_task)
        _ok(
            "CT-CE6 scope correctly classified",
            result.scope_label == "agent / runtime primitive",
        )
        _ok(
            "CT-CE6 p50 cost = 0.60 (middle of {0.30, 0.60, 1.20})",
            abs(result.cost_usd.mid - 0.60) < 1e-9,
            detail=f"got {result.cost_usd.mid}",
        )
        _ok("CT-CE6 sample_n = 3", result.cost_usd.sample_n == 3)
        _ok(
            "CT-CE6 wakes p50 = 3",
            abs(result.wakes.mid - 3.0) < 1e-6,
        )
        _ok(
            "CT-CE6 total_rows = 3",
            result.total_rows == 3,
        )
        corpus.close()


def main() -> int:
    tests = [
        ct_ce1_classifier_taxonomy,
        ct_ce2_tenant_hash,
        ct_ce3_publisher_writes_row,
        ct_ce4_estimator_percentiles,
        ct_ce5_dispatch_consistency,
        ct_ce6_close_publish_estimate_e2e,
    ]
    sys.stdout.write("cost_estimator conformance:\n")
    for t in tests:
        sys.stdout.write(f"  {t.__name__}:\n")
        try:
            t()
        except AssertionError as exc:
            sys.stdout.write(f"  ABORT — {exc}\n")
            return 1
    sys.stdout.write("All cost_estimator CTs PASS\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
