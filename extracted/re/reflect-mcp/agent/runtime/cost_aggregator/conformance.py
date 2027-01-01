# @scry.bind impl~ca010007 design.transcript-cost-aggregator~748c9396
"""Conformance tests for cost_aggregator.

Mirrors the shape of ``agent.runtime.deliverable.j_conformance``
but focused on the cost-aggregator's invariants:

  CT-CA1  pricing arithmetic is deterministic and matches
          Anthropic's published per-mtok rates.
  CT-CA2  parse_transcript correctly sums tokens across
          multiple AssistantMessages in one transcript.
  CT-CA3  parse_transcript tolerates malformed lines + non-
          assistant messages (skips them silently).
  CT-CA4  SqliteLedger.upsert is idempotent — running twice on
          the same wake produces one row.
  CT-CA5  SqliteLedger.iter_wakes_for_deliverable satisfies the
          f_actuals.Ledger protocol: returns WakeRecord objects
          F can consume into actuals.
  CT-CA6  end-to-end: process_wake on a synthetic transcript →
          ledger row whose cost_usd matches manual arithmetic
          AND whose iteration is consumable by F's
          aggregate_actuals.
  CT-CA7  backfill walks both legacy + per-track layouts and is
          idempotent on re-run.
  CT-CA8  parse_transcript handles the SDK's ``{type, data: {...}}``
          envelope shape.
  CT-CA9  ledger compound PK ``(wake_id, track)`` — two rows with
          the same ``wake_id`` but different ``track`` coexist;
          UPSERT replaces the right row by (wake_id, track), not
          by wake_id alone.
  CT-CA10 wake-end hook ``process_wake_from_hook`` is env-gated
          (default off → no-op), writes one ledger row when set,
          and swallows downstream exceptions (broken transcript
          must not crash the wake's exit path).

Invocation:
  python -m agent.runtime.cost_aggregator.conformance
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from agent.runtime.cost_aggregator import (
    HOOK_ENV_VAR,
    LEGACY_TRACK_LABEL,
    SqliteLedger,
    backfill,
    compute_cost_usd,
    parse_transcript,
    process_wake,
    process_wake_from_hook,
)
from agent.runtime.deliverable.f_actuals import (
    WakeRecord,
    aggregate_actuals,
)


def _ok(name: str, ok: bool, detail: str = "") -> None:
    mark = "PASS" if ok else "FAIL"
    sys.stdout.write(f"  [{mark}] {name}")
    if detail:
        sys.stdout.write(f" — {detail}")
    sys.stdout.write("\n")
    if not ok:
        raise AssertionError(name)


def ct_ca1_pricing() -> None:
    """Pricing arithmetic matches Anthropic per-mtok rates."""
    # Opus 4.7 list: $15/Mtok input, $75/Mtok output.
    cost = compute_cost_usd(
        model="claude-opus-4-7",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
    )
    _ok("CT-CA1 opus input+output", abs(cost - 90.0) < 1e-9,
        detail=f"got {cost}")

    # Sonnet 4.7 list: $3/$15.
    cost2 = compute_cost_usd(
        model="claude-sonnet-4-7",
        input_tokens=500_000,
        output_tokens=200_000,
    )
    # 0.5 * 3 + 0.2 * 15 = 1.5 + 3.0 = 4.5
    _ok("CT-CA1 sonnet input+output", abs(cost2 - 4.5) < 1e-9,
        detail=f"got {cost2}")

    # Unknown model → zero (forensic mode).
    cost3 = compute_cost_usd(
        model="claude-nonexistent-99",
        input_tokens=1_000_000,
        output_tokens=1_000_000,
    )
    _ok("CT-CA1 unknown model zero", cost3 == 0.0)


def ct_ca2_parser_sums() -> None:
    """parse_transcript sums tokens across multiple messages."""
    with tempfile.TemporaryDirectory() as td:
        wake_dir = Path(td) / "wake-1"
        wake_dir.mkdir()
        transcript = wake_dir / "transcript.jsonl"
        with transcript.open("w") as f:
            for n in range(3):
                f.write(json.dumps({
                    "type": "AssistantMessage",
                    "model": "claude-opus-4-7",
                    "usage": {
                        "input_tokens": 1000,
                        "output_tokens": 500,
                        "cache_creation_input_tokens": 200,
                        "cache_read_input_tokens": 100,
                    },
                }) + "\n")
        usage = parse_transcript(transcript)
        _ok(
            "CT-CA2 input sum",
            usage.input_tokens == 3000,
            detail=f"got {usage.input_tokens}",
        )
        _ok(
            "CT-CA2 output sum",
            usage.output_tokens == 1500,
        )
        _ok(
            "CT-CA2 cache_5m sum",
            usage.cache_creation_5m_tokens == 600,
        )
        _ok(
            "CT-CA2 cache_read sum",
            usage.cache_read_tokens == 300,
        )
        _ok(
            "CT-CA2 turns count",
            usage.assistant_turns == 3,
        )
        _ok(
            "CT-CA2 primary model",
            usage.primary_model == "claude-opus-4-7",
        )


def ct_ca3_parser_tolerates_garbage() -> None:
    """parse_transcript skips malformed + non-assistant lines."""
    with tempfile.TemporaryDirectory() as td:
        wake_dir = Path(td) / "wake-2"
        wake_dir.mkdir()
        transcript = wake_dir / "transcript.jsonl"
        with transcript.open("w") as f:
            f.write("not json\n")
            f.write('{"type": "UserMessage", "content": "hi"}\n')
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 100, "output_tokens": 50},
            }) + "\n")
            f.write("\n")
            f.write('{"type": "AssistantMessage"}\n')  # no usage
        usage = parse_transcript(transcript)
        _ok(
            "CT-CA3 only valid message counted",
            usage.assistant_turns == 1,
            detail=f"got {usage.assistant_turns}",
        )
        _ok("CT-CA3 input_tokens", usage.input_tokens == 100)


def ct_ca4_ledger_idempotent() -> None:
    """SqliteLedger.upsert is idempotent on the compound PK."""
    with tempfile.TemporaryDirectory() as td:
        wake_dir = Path(td) / "track-x" / "wake-3"
        wake_dir.mkdir(parents=True)
        transcript = wake_dir / "transcript.jsonl"
        with transcript.open("w") as f:
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 1000, "output_tokens": 100},
            }) + "\n")

        ledger = SqliteLedger(Path(td) / "state.db")
        row1 = process_wake(
            wake_dir, deliverable_id="deliverable.x~aaaa1111",
            ledger=ledger,
        )
        row2 = process_wake(
            wake_dir, deliverable_id="deliverable.x~aaaa1111",
            ledger=ledger,
        )
        _ok(
            "CT-CA4 same wake_id both runs",
            row1.wake_id == row2.wake_id,
        )
        _ok(
            "CT-CA4 same track both runs",
            row1.track == row2.track,
        )
        cur = ledger.conn.execute(
            "SELECT COUNT(*) FROM wake_cost "
            "WHERE wake_id = ? AND track = ?",
            (row1.wake_id, row1.track),
        )
        count = cur.fetchone()[0]
        _ok("CT-CA4 exactly one row after upsert twice", count == 1)
        ledger.close()


def ct_ca5_ledger_protocol() -> None:
    """iter_wakes_for_deliverable yields WakeRecord objects F can use."""
    with tempfile.TemporaryDirectory() as td:
        wake_dir = Path(td) / "track-y" / "wake-4"
        wake_dir.mkdir(parents=True)
        transcript = wake_dir / "transcript.jsonl"
        with transcript.open("w") as f:
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 2000, "output_tokens": 500},
            }) + "\n")

        ledger = SqliteLedger(Path(td) / "state.db")
        process_wake(
            wake_dir,
            deliverable_id="deliverable.y~bbbb2222",
            ledger=ledger,
            started_at="2026-05-20T12:00:00Z",
            ended_at="2026-05-20T12:30:00Z",
        )
        records = list(
            ledger.iter_wakes_for_deliverable("deliverable.y~bbbb2222")
        )
        _ok("CT-CA5 one record yielded", len(records) == 1)
        rec = records[0]
        _ok("CT-CA5 is WakeRecord", isinstance(rec, WakeRecord))
        _ok(
            "CT-CA5 duration_hours = 0.5",
            abs(rec.duration_hours - 0.5) < 1e-6,
            detail=f"got {rec.duration_hours}",
        )
        ledger.close()


def ct_ca6_e2e_to_f_actuals() -> None:
    """End-to-end: aggregator → ledger → F.aggregate_actuals."""
    with tempfile.TemporaryDirectory() as td:
        ledger = SqliteLedger(Path(td) / "state.db")
        # Make three wakes, all attributed to the same deliverable.
        for n in range(3):
            wake_dir = Path(td) / f"track-z" / f"wake-{n}"
            wake_dir.mkdir(parents=True)
            transcript = wake_dir / "transcript.jsonl"
            with transcript.open("w") as f:
                f.write(json.dumps({
                    "type": "AssistantMessage",
                    "model": "claude-opus-4-7",
                    "usage": {"input_tokens": 1000, "output_tokens": 200},
                }) + "\n")
            process_wake(
                wake_dir,
                deliverable_id="deliverable.z~cccc3333",
                ledger=ledger,
                started_at=f"2026-05-20T1{n}:00:00Z",
                ended_at=f"2026-05-20T1{n}:30:00Z",
            )

        actuals = aggregate_actuals(
            "deliverable.z~cccc3333",
            datetime(2026, 5, 20, 10, 0, 0, tzinfo=timezone.utc),
            datetime(2026, 5, 20, 13, 0, 0, tzinfo=timezone.utc),
            ledger=ledger,
        )
        _ok("CT-CA6 actual_wakes = 3", actuals["actual_wakes"] == 3)
        # 3 wakes × 30min each = 1.5 hours wake time
        _ok(
            "CT-CA6 wake_time_hours = 1.5",
            abs(actuals["actual_wake_time_hours"] - 1.5) < 1e-3,
            detail=f"got {actuals['actual_wake_time_hours']}",
        )
        # Wall clock = closed - opened = 3 hours
        _ok(
            "CT-CA6 wall_clock_hours = 3.0",
            abs(actuals["actual_wall_clock_hours"] - 3.0) < 1e-3,
        )
        # Each wake's cost = (1000/1e6)*15 + (200/1e6)*75 = .015 + .015 = 0.03
        # Three wakes = $0.09
        _ok(
            "CT-CA6 actual_cost_usd matches",
            abs(actuals["actual_cost_usd"] - 0.09) < 1e-6,
            detail=f"got {actuals['actual_cost_usd']}",
        )
        _ok(
            "CT-CA6 tokens_input = 3000",
            actuals["actual_tokens_input"] == 3000,
        )
        ledger.close()


def ct_ca8_parser_data_envelope() -> None:
    """parse_transcript handles the SDK's ``{type, data: {...}}`` shape.

    Real transcripts the Claude Agent SDK writes wrap each event in a
    ``data`` envelope.  An earlier parser revision only handled the
    flat / ``message`` shapes and silently produced zero turns for
    every production wake.  This CT pins the regression.
    """
    with tempfile.TemporaryDirectory() as td:
        wake_dir = Path(td) / "main" / "wake-data-env"
        wake_dir.mkdir(parents=True)
        transcript = wake_dir / "transcript.jsonl"
        with transcript.open("w") as f:
            f.write(json.dumps({
                "type": "SystemMessage",
                "data": {"subtype": "init"},
            }) + "\n")
            f.write(json.dumps({
                "type": "AssistantMessage",
                "data": {
                    "model": "claude-opus-4-7",
                    "usage": {
                        "input_tokens": 100,
                        "cache_creation_input_tokens": 5000,
                        "cache_read_input_tokens": 200,
                        "output_tokens": 50,
                    },
                },
            }) + "\n")
            f.write(json.dumps({
                "type": "AssistantMessage",
                "data": {
                    "model": "claude-opus-4-7",
                    "usage": {
                        "input_tokens": 30,
                        "output_tokens": 10,
                    },
                },
            }) + "\n")
            f.write(json.dumps({
                "type": "UserMessage",
                "data": {"content": "hi"},
            }) + "\n")

        usage = parse_transcript(transcript)
        _ok("CT-CA8 turns counted", usage.assistant_turns == 2,
            detail=f"got {usage.assistant_turns}")
        _ok("CT-CA8 input sum", usage.input_tokens == 130,
            detail=f"got {usage.input_tokens}")
        _ok("CT-CA8 output sum", usage.output_tokens == 60)
        _ok("CT-CA8 cache_read", usage.cache_read_tokens == 200)
        _ok("CT-CA8 model detected",
            usage.primary_model == "claude-opus-4-7",
            detail=f"got {usage.primary_model}")
        _ok("CT-CA8 cost > 0", usage.cost_usd > 0.0,
            detail=f"got {usage.cost_usd}")


def ct_ca9_ledger_compound_pk() -> None:
    """Compound PK ``(wake_id, track)`` lets two tracks coexist.

    Pins the post-migration schema: two rows with the same
    ``wake_id`` but different ``track`` MUST coexist; UPSERT
    re-running over the same ``(wake_id, track)`` pair replaces
    only that pair's row; ``set_deliverable_id`` and ``fetch_row``
    require ``track`` and scope their effect to that one row.

    Pre-migration shape (``wake_id PRIMARY KEY``) would have
    collapsed the two rows on insert and silently dropped one
    track's cost — that's the regression this CT guards against.
    """
    with tempfile.TemporaryDirectory() as td:
        ledger = SqliteLedger(Path(td) / "state.db")
        # Two tracks fire at the same wall-clock second — same wake_id,
        # different track. Pre-migration this lost a row.
        wake_id = "2026-05-20T13-06-53Z"
        for track in ("track-alpha", "track-beta"):
            wake_dir = Path(td) / track / wake_id
            wake_dir.mkdir(parents=True)
            transcript = wake_dir / "transcript.jsonl"
            with transcript.open("w") as f:
                f.write(json.dumps({
                    "type": "AssistantMessage",
                    "model": "claude-opus-4-7",
                    "usage": {
                        "input_tokens": 1000 if track == "track-alpha" else 2000,
                        "output_tokens": 100,
                    },
                }) + "\n")
            process_wake(wake_dir, ledger=ledger, track=track)

        # Both rows must exist (this is the core regression guard).
        cur = ledger.conn.execute(
            "SELECT COUNT(*) FROM wake_cost WHERE wake_id = ?",
            (wake_id,),
        )
        n_total = cur.fetchone()[0]
        _ok(
            "CT-CA9 both (wake_id, track) rows coexist",
            n_total == 2,
            detail=f"got {n_total}",
        )

        # And each row carries the right track's data.
        alpha = ledger.fetch_row(wake_id, "track-alpha")
        beta = ledger.fetch_row(wake_id, "track-beta")
        _ok("CT-CA9 alpha fetch_row hit", alpha is not None)
        _ok("CT-CA9 beta fetch_row hit", beta is not None)
        _ok(
            "CT-CA9 alpha distinct input_tokens",
            alpha is not None and alpha.input_tokens == 1000,
            detail=f"alpha.input_tokens={alpha.input_tokens if alpha else None}",
        )
        _ok(
            "CT-CA9 beta distinct input_tokens",
            beta is not None and beta.input_tokens == 2000,
            detail=f"beta.input_tokens={beta.input_tokens if beta else None}",
        )

        # UPSERT on (wake_id, alpha) must NOT replace the (wake_id, beta) row.
        wake_dir_alpha = Path(td) / "track-alpha" / wake_id
        with (wake_dir_alpha / "transcript.jsonl").open("w") as f:
            f.write(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 1500, "output_tokens": 100},
            }) + "\n")
        process_wake(wake_dir_alpha, ledger=ledger, track="track-alpha")
        alpha2 = ledger.fetch_row(wake_id, "track-alpha")
        beta2 = ledger.fetch_row(wake_id, "track-beta")
        _ok(
            "CT-CA9 alpha row updated",
            alpha2 is not None and alpha2.input_tokens == 1500,
        )
        _ok(
            "CT-CA9 beta row untouched",
            beta2 is not None and beta2.input_tokens == 2000,
        )

        # set_deliverable_id is scoped to the (wake_id, track) row only.
        ledger.set_deliverable_id(wake_id, "track-alpha",
                                  "deliverable.compound~aaaa9999")
        alpha3 = ledger.fetch_row(wake_id, "track-alpha")
        beta3 = ledger.fetch_row(wake_id, "track-beta")
        _ok(
            "CT-CA9 alpha attributed",
            alpha3 is not None
            and alpha3.deliverable_id == "deliverable.compound~aaaa9999",
        )
        _ok(
            "CT-CA9 beta NOT attributed (different track)",
            beta3 is not None and beta3.deliverable_id is None,
        )

        # Final row count still 2.
        cur = ledger.conn.execute(
            "SELECT COUNT(*) FROM wake_cost WHERE wake_id = ?",
            (wake_id,),
        )
        n_final = cur.fetchone()[0]
        _ok("CT-CA9 final row count is 2", n_final == 2,
            detail=f"got {n_final}")
        ledger.close()


def ct_ca7_backfill_discovers_layouts() -> None:
    """backfill() finds wake dirs in both legacy + per-track layouts,
    is idempotent on re-run, and honors --since.
    """
    with tempfile.TemporaryDirectory() as td:
        root = Path(td) / "wakes"
        # Legacy layout: root/<wake-id>/transcript.jsonl
        legacy = root / "2026-05-19T01-00-00Z"
        legacy.mkdir(parents=True)
        (legacy / "transcript.jsonl").write_text(json.dumps({
            "type": "AssistantMessage",
            "model": "claude-opus-4-7",
            "usage": {"input_tokens": 1000, "output_tokens": 100},
        }) + "\n")
        # Current layout: root/<track>/<wake-id>/transcript.jsonl
        current_a = root / "main" / "2026-05-20T01-00-00Z"
        current_b = root / "main" / "2026-05-20T02-00-00Z"
        current_a.mkdir(parents=True)
        current_b.mkdir(parents=True)
        for p in (current_a, current_b):
            (p / "transcript.jsonl").write_text(json.dumps({
                "type": "AssistantMessage",
                "model": "claude-opus-4-7",
                "usage": {"input_tokens": 500, "output_tokens": 50},
            }) + "\n")
        # Junk dir that should be skipped (no leading "20", no transcript).
        (root / "junk").mkdir()

        ledger = SqliteLedger(Path(td) / "state.db")
        rows = list(backfill(root, ledger=ledger))
        _ok("CT-CA7 found 3 wake dirs", len(rows) == 3,
            detail=f"got {len(rows)}")
        statuses = [r.status for r in rows]
        _ok("CT-CA7 all ok", statuses == ["ok", "ok", "ok"],
            detail=str(statuses))
        # Legacy wake labeled with LEGACY_TRACK_LABEL.
        legacy_rows = [r for r in rows if r.wake_id.startswith("2026-05-19")]
        _ok("CT-CA7 legacy labeled", len(legacy_rows) == 1
            and legacy_rows[0].track == LEGACY_TRACK_LABEL,
            detail=f"track={legacy_rows[0].track if legacy_rows else None!r}")
        # Per-track wakes labeled with the parent dir name.
        track_rows = [r for r in rows if r.track == "main"]
        _ok("CT-CA7 per-track labeled", len(track_rows) == 2)

        # Idempotent: re-run produces same row count in the ledger.
        rows2 = list(backfill(root, ledger=ledger))
        _ok("CT-CA7 idempotent yields 3 again", len(rows2) == 3)
        n = ledger.conn.execute(
            "SELECT COUNT(*) FROM wake_cost"
        ).fetchone()[0]
        _ok("CT-CA7 ledger has 3 rows after 2 runs", n == 3,
            detail=f"got {n}")

        # --since prefix skips earlier wakes.
        rows3 = list(backfill(
            root, ledger=ledger, since="2026-05-20T00-00-00Z"
        ))
        skipped = [r for r in rows3 if r.status == "skipped"]
        processed = [r for r in rows3 if r.status == "ok"]
        _ok("CT-CA7 since skips legacy",
            len(skipped) == 1 and len(processed) == 2,
            detail=f"skipped={len(skipped)} ok={len(processed)}")
        ledger.close()


def ct_ca10_wake_end_hook() -> None:
    """``process_wake_from_hook`` is env-gated and never raises.

    Three behaviors guarded:

      (a) env var unset → returns None, NOT writes the row.
      (b) env var set → returns the row, ledger has 1 row for
          (wake_id, track) — proves the hook actually fires when
          wake.py's finally calls it.
      (c) broken transcript (no transcript.jsonl) → returns None
          and DOES NOT RAISE — the exit path's safety net works.
    """
    wake_id = "2026-05-20T14-22-00Z"
    track = "test-track"
    transcript_row = json.dumps({
        "type": "AssistantMessage",
        "model": "claude-opus-4-7",
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }) + "\n"

    # (a) env var unset → no-op.
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "state.db"
        wake_dir = Path(td) / "wakes" / track / wake_id
        wake_dir.mkdir(parents=True)
        (wake_dir / "transcript.jsonl").write_text(transcript_row)
        out = process_wake_from_hook(
            wake_dir,
            track=track,
            wake_id=wake_id,
            db_path=db_path,
            env={},  # explicit empty → HOOK_ENV_VAR unset
        )
        _ok("CT-CA10 disabled returns None", out is None)
        _ok("CT-CA10 disabled writes no DB",
            not db_path.exists(),
            detail=f"db_path.exists={db_path.exists()}")

    # (b) env var set → hook fires.
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "state.db"
        wake_dir = Path(td) / "wakes" / track / wake_id
        wake_dir.mkdir(parents=True)
        (wake_dir / "transcript.jsonl").write_text(transcript_row)
        out = process_wake_from_hook(
            wake_dir,
            track=track,
            wake_id=wake_id,
            db_path=db_path,
            env={HOOK_ENV_VAR: "1"},
        )
        _ok("CT-CA10 enabled returns a row", out is not None)
        _ok("CT-CA10 row carries wake_id",
            out is not None and out.wake_id == wake_id)
        _ok("CT-CA10 row carries track",
            out is not None and out.track == track)
        # Direct DB inspection: the row landed.
        ledger = SqliteLedger(db_path)
        try:
            cur = ledger.conn.execute(
                "SELECT COUNT(*) FROM wake_cost "
                "WHERE wake_id = ? AND track = ?",
                (wake_id, track),
            )
            n = cur.fetchone()[0]
            _ok("CT-CA10 wake_cost has 1 row for (wake_id, track)",
                n == 1, detail=f"got {n}")
            fetched = ledger.fetch_row(wake_id, track)
            _ok("CT-CA10 fetched row input_tokens",
                fetched is not None and fetched.input_tokens == 1000,
                detail=f"input_tokens="
                f"{fetched.input_tokens if fetched else None}")
        finally:
            ledger.close()

    # (c) broken transcript path → swallowed; returns None.
    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "state.db"
        wake_dir = Path(td) / "wakes" / track / wake_id
        wake_dir.mkdir(parents=True)
        # NO transcript.jsonl → process_wake raises AggregatorError;
        # the hook must swallow and return None without raising.
        out = process_wake_from_hook(
            wake_dir,
            track=track,
            wake_id=wake_id,
            db_path=db_path,
            env={HOOK_ENV_VAR: "1"},
        )
        _ok("CT-CA10 missing transcript returns None (swallowed)",
            out is None)


def main() -> int:
    tests = [
        ct_ca1_pricing,
        ct_ca2_parser_sums,
        ct_ca3_parser_tolerates_garbage,
        ct_ca4_ledger_idempotent,
        ct_ca5_ledger_protocol,
        ct_ca6_e2e_to_f_actuals,
        ct_ca7_backfill_discovers_layouts,
        ct_ca8_parser_data_envelope,
        ct_ca9_ledger_compound_pk,
        ct_ca10_wake_end_hook,
    ]
    sys.stdout.write("cost_aggregator conformance:\n")
    for t in tests:
        sys.stdout.write(f"  {t.__name__}:\n")
        try:
            t()
        except AssertionError as exc:
            sys.stdout.write(f"  ABORT — {exc}\n")
            return 1
    sys.stdout.write("All cost_aggregator CTs PASS\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
