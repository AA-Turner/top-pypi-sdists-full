"""Visible-evidence smoke: real G.close_scoped → real publisher → real estimator."""
from __future__ import annotations
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from agent.runtime.cost_aggregator import SqliteLedger, process_wake
from agent.runtime.cost_estimator import (
    SqliteCorpus, LocalCorpusPublisher, Estimator,
)
from agent.runtime.deliverable.a_marker import DeliverableMarker

# We construct a deliverable marker manually rather than via the
# declarer (module I) to keep the smoke focused on the cost path.

with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    # 1. Ledger + a few wakes attributed to one deliverable.
    ledger = SqliteLedger(td / "state.db")
    deliverable_id = "deliverable.cost-rollup-demo~aabbccdd"
    import json
    for n, (started, ended) in enumerate([
        ("2026-05-20T11:00:00Z", "2026-05-20T11:25:00Z"),
        ("2026-05-20T11:30:00Z", "2026-05-20T11:55:00Z"),
        ("2026-05-20T12:00:00Z", "2026-05-20T12:40:00Z"),
    ]):
        wake_dir = td / "track-demo" / f"wake-{n}"
        wake_dir.mkdir(parents=True)
        with (wake_dir / "transcript.jsonl").open("w") as f:
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 5000, "output_tokens": 800,
                          "cache_creation_input_tokens": 1000,
                          "cache_read_input_tokens": 20000},
            }) + "\n")
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 3000, "output_tokens": 500},
            }) + "\n")
        row = process_wake(
            wake_dir, deliverable_id=deliverable_id,
            ledger=ledger, started_at=started, ended_at=ended,
        )
        print(f"  wake-{n}: cost=${row.cost_usd:.4f} turns={row.assistant_turns} input={row.input_tokens}")

    total_cost = ledger.sum_cost_by_deliverable(deliverable_id)
    print(f"\nLedger total cost for {deliverable_id}: ${total_cost:.4f}")

    # 2. Build a closed marker stub + invoke G.close_scoped.
    from agent.runtime.deliverable import g_closeout
    marker = DeliverableMarker(
        id=deliverable_id,
        
        status="active",
        weight=0.5,
        summary="Demo cost-rollup deliverable for the cost_aggregator + cost_estimator smoke. Implements an agent / runtime primitive.",
        extras={
            "shape": "scoped",
            "lifecycle": "active",
            "opened_at": "2026-05-20T11:00:00Z", "track": "track-demo",
            "estimate_cost_usd": 1.00,
            "estimate_wakes": 3,
            "estimate_wall_clock_hours": 2.0,
            "estimate_wake_time_hours": 1.5,
        },
        tags=["topic:demo"],
        rationale="smoke",
        applies="smoke",
        seeded_questions=["smoke?"],
    )

    corpus = SqliteCorpus(td / "estimator.db")
    publisher = LocalCorpusPublisher(corpus=corpus)
    outcome = g_closeout.close_scoped(
        marker,
        closed_at=datetime(2026, 5, 20, 13, 0, 0, tzinfo=timezone.utc),
        ledger=ledger,
        publisher=publisher,
        drift_reason="smoke test",
        publish=True,
        persist=False,  # don't write the marker file in /tmp
    )
    print(f"\nG.close_scoped outcome:")
    print(f"  actuals.cost_usd  = ${outcome.actuals['actual_cost_usd']:.4f}")
    print(f"  actuals.wakes     = {outcome.actuals['actual_wakes']}")
    print(f"  actuals.turns     = {outcome.actuals['actual_turns']}")
    print(f"  actuals.tokens_in = {outcome.actuals['actual_tokens_input']}")
    print(f"  drift fields      = {sorted(outcome.drift_summary.fields.keys())}")
    print(f"  publish.published_at = {outcome.publish_outcome.published_at}")
    print(f"  publish.failed       = {outcome.publish_outcome.failed}")

    # 3. The corpus has the row; estimate against it.
    print(f"\nCorpus rows: {corpus.total_rows()}")
    est = Estimator(corpus)
    result = est.estimate("Implement a new agent / runtime primitive")
    print(f"\nEstimator response for 'new agent runtime primitive':")
    print(f"  scope_label      = {result.scope_label}")
    print(f"  cost low/mid/high = ${result.cost_usd.low:.4f}/${result.cost_usd.mid:.4f}/${result.cost_usd.high:.4f}")
    print(f"  wakes low/mid/high = {result.wakes.low:.1f}/{result.wakes.mid:.1f}/{result.wakes.high:.1f}")
    print(f"  wall-clock l/m/h = {result.wall_clock_hours.low:.2f}/{result.wall_clock_hours.mid:.2f}/{result.wall_clock_hours.high:.2f}h")
    print(f"  closest analogs = {len(result.closest_analogs)}")
    for a in result.closest_analogs:
        print(f"    - {a.id}: ${a.cost_usd:.4f} ({a.wakes} wakes, similarity={a.similarity})")

    ledger.close()
    corpus.close()
print("\nSmoke OK — close → publish → estimate flow complete")
