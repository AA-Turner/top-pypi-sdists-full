# <!-- @scry.entry
# id: code.test-benchmark-reestimate~e96446b3
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:estimation"
#   - "estimation"
#   - "topic:backfill"
#   - "backfill"
#   - "topic:tests"
#   - "tests"
# summary: >
#   Tests for bmk8_reestimate and the pieces around it: the model
#   backfill reads a record's wake entries, fills a missing model or
#   version from wakes.tsv (version from the commit when the tag column
#   is a stale git tag), falls back to the wake that consumed the
#   message, and writes "unknown" when nothing is recoverable; the
#   re-estimate fills active records, leaves a record out of its own
#   analogs, gives finished work no ETA, never overwrites an estimate
#   and writes nothing on a second run; the dashboard shows the model
#   that did the work; track_work_model follows config, then
#   REFLECT_MODEL, then the default the wake uses. Also: test
#   backfill_models, test reestimate_active, WakeTable test,
#   consumed-wake test, wake_model test.
# rationale: >
#   The backfill and the re-estimate change every deliverable record
#   once. These tests pin what they may and may not write.
# applies: >
#   changing bmk8_reestimate, changing how the dashboard picks a
#   deliverable's model, changing track_work_model
# seeded_questions:
#   - "Which test covers the actual_model backfill?"
#   - "Which test covers re-estimating active deliverables?"
# @scry.entry.end -->
"""The model backfill, the one-time re-estimate, and what reads them."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.records_seed import mirror_rows
from agent.lib.wake_model import DEFAULT_MODEL, track_work_model
from agent.runtime.benchmark.bmk5_attribution import UNKNOWN
from agent.runtime.benchmark.bmk8_reestimate import (
    WakeTable,
    backfill_models,
    model_fields,
    reestimate_active,
)
from agent.runtime.benchmark.test_bmk8_accepted_analogs import (
    FABLE,
    HAIKU,
    accepted,
    make_db,
)

OPUS = "claude-opus-5-5"
HEADER = "wake_id\ttrack\tstarted_at\tended_at\tslept_clean\tnum_turns\tcost_usd\tearly_break_reason\ttranscript_path\tmodel\n"
# 2026-12-17T09:37:19Z
T0 = 1797500239


def wake_row(wid: str, started: int, model: str, commit: str, tag: str, track: str = "t") -> str:
    return (f"{wid}\t{track}\t{started}\t{started + 600}\t1\t10\t1.0\tsleep\tp\t"
            f"{model}\t{commit}\t{tag}\tabc\t{track}\n")


def table(tmp_path: Path, rows: list[str]) -> WakeTable:
    tsv = tmp_path / "wakes.tsv"
    tsv.write_text(HEADER + "".join(rows))
    return WakeTable(tsv, {"c0ffee1": "0.10.70"}.get)


def extras_of(db: Path, did: str) -> dict:
    mirror_rows(db)
    conn = sqlite3.connect(str(db))
    try:
        return json.loads(conn.execute(
            "SELECT extras FROM scry__doc WHERE id = ?", (did,)).fetchone()[0])
    finally:
        conn.close()


# ------------------------------------------------------------------
# The model that did the work
# ------------------------------------------------------------------


def test_backfill_reads_the_model_from_the_records_wake_entries(tmp_path):
    wid = "2026-12-17T09-37-19Z_t_n001"
    t = table(tmp_path, [wake_row(wid, T0, FABLE, "aaa", "0.10.135")])
    got = model_fields({"owning_track": "t", "estimate_model": HAIKU,
                        "wakes": [{"wake_id": wid, "model": FABLE, "cost_usd": 2.0}]}, t)
    assert got["actual_model"] == FABLE and got["actual_model_source"] == "wakes"
    assert got["actual_reflect_version"] == "0.10.135"
    # The entry gained the version it lacked and kept what it had.
    assert got["wakes"][0] == {"wake_id": wid, "model": FABLE, "cost_usd": 2.0,
                               "reflect_version": "0.10.135"}
    assert got["estimate_model"] == HAIKU


def test_backfill_fills_a_derived_entry_and_reads_a_stale_tag_from_the_commit(tmp_path):
    wid = "2026-12-17T09-37-19Z_t_n001"
    t = table(tmp_path, [wake_row(wid, T0, OPUS, "c0ffee1", "v0.9.33")])
    got = model_fields({"owning_track": "t",
                        "wakes": [{"wake_id": wid, "model": None, "derived": True}]}, t)
    assert got["actual_model"] == OPUS
    assert got["actual_reflect_version"] == "0.10.70"   # from the commit, not v0.9.33


def test_backfill_uses_the_wake_that_consumed_the_message(tmp_path):
    t = table(tmp_path, [
        wake_row("2026-12-17T09-00-00Z_t_n002", T0 - 2239, OPUS, "aaa", "0.10.100"),
        wake_row("2026-12-17T09-37-19Z_t_n002", T0, FABLE, "aaa", "0.10.135"),
        wake_row("2026-12-17T09-37-19Z_t_n003", T0, OPUS, "aaa", "0.10.135"),
    ])
    extras = {"owning_track": "t", "lifecycle_status": "accepted", "inbox_messages": [
        {"msg_path": "/r/agent/runtime/tracks/t/.instances/2/inbox/m.md",
         "consumed_at": "2026-12-17T09:37:20Z"}]}
    got = model_fields(extras, t)
    assert got["actual_model"] == FABLE and got["actual_model_source"] == "consumed-wake"
    assert "wakes" not in got


def test_backfill_marks_unknown_and_never_guesses_from_the_planner_stamp(tmp_path):
    t = table(tmp_path, [])
    got = model_fields({"owning_track": "t", "lifecycle_status": "accepted",
                        "estimate_model": HAIKU, "inbox_messages": []}, t)
    assert got["actual_model"] == UNKNOWN and got["actual_models"] == []
    assert got["actual_model_source"] == UNKNOWN
    # Work that has not started has no model to record.
    assert model_fields({"owning_track": "t", "lifecycle_status": "declared"}, t) is None
    # Work in progress whose wake has not ended (no wakes.tsv row yet) is
    # left alone: attribution writes its model when the wake ends.
    assert model_fields({"owning_track": "t", "lifecycle_status": "in-progress",
                         "inbox_messages": [{"msg_path": "/r/inbox/m.md",
                                             "consumed_at": "2026-12-17T09:37:20Z"}]}, t) is None


def test_backfill_models_counts_and_is_idempotent(tmp_path):
    wid = "2026-12-17T09-37-19Z_t_n001"
    t = table(tmp_path, [wake_row(wid, T0, FABLE, "aaa", "0.10.135")])
    db = make_db(tmp_path, [
        accepted(1, model=None, wakes=[{"wake_id": wid, "model": FABLE, "cost_usd": 1.0}]),
        accepted(2, model=None),
        accepted(3, model=None, lifecycle_status="declared"),
    ])
    first = backfill_models(db, t)
    assert first["written"] == 2
    assert first["by_source"] == {"wakes": 1, UNKNOWN: 1, "not-started": 1}
    assert extras_of(db, "deliverable.d1~00000001")["actual_model"] == FABLE
    assert "actual_model" not in extras_of(db, "deliverable.d3~00000003")
    assert backfill_models(db, t)["written"] == 0


# ------------------------------------------------------------------
# The one-time re-estimate
# ------------------------------------------------------------------


def _tracks(tmp_path: Path, model: str = FABLE) -> Path:
    (tmp_path / "tracks" / "t").mkdir(parents=True, exist_ok=True)
    (tmp_path / "tracks" / "t" / "config.yaml").write_text(f"model: {model}\n")
    return tmp_path / "tracks"


def test_reestimate_fills_active_records_and_leaves_itself_out(tmp_path):
    records = [accepted(i, cost=float(i)) for i in (1, 2, 3, 4)]
    records.append(accepted(5, model=None, lifecycle_status="in-progress",
                            actual_cost_usd=None, started_at="2026-12-17T05:00:00Z",
                            estimate_eta=None))
    records.append(accepted(6, model=None, lifecycle_status="declared",
                            actual_cost_usd=None, category="design"))
    db = make_db(tmp_path, records)
    got = reestimate_active(db, _tracks(tmp_path))
    assert got["written"] == 5
    assert got["filled_by_state"] == {"accepted": 4, "in-progress": 1}
    assert got["blank"] == {f"design on {FABLE}: 0 analog(s), fewer than 3": 1}

    # Record 4 (cost 4) is estimated from 1, 2 and 3, not from itself.
    done = extras_of(db, "deliverable.d4~00000004")
    assert done["estimate_cost_usd"] == 2.0 and done["estimate_analogs"] == 3
    assert done["estimate_source"] == "re-estimate" and done["estimate_work_model"] == FABLE
    # Finished work gets no ETA; the planner's stamp is untouched.
    assert done.get("estimate_eta") is None and done.get("estimate_expected_start") is None
    assert done["estimate_model"] == HAIKU and done["estimate_reflect_version"] == "0.8.2"

    # Work in progress gets an ETA from when it started; its model is the track's.
    open_ = extras_of(db, "deliverable.d5~00000005")
    assert open_["estimate_cost_usd"] == 2.5 and open_["estimate_analogs"] == 4
    assert open_["estimate_expected_start"] == "2026-12-17T05:00:00Z"
    assert open_["estimate_eta"] == "2026-12-17T05:20:00Z"

    assert extras_of(db, "deliverable.d6~00000006")["estimate_cost_usd"] is None
    assert reestimate_active(db, _tracks(tmp_path))["written"] == 0


def test_reestimate_never_overwrites_an_estimate_and_skips_closed_rows(tmp_path):
    records = [accepted(i) for i in (1, 2, 3)]
    records.append(accepted(4, estimate_cost_usd=99.0))
    closed = accepted(5)
    closed["status"] = "closed"
    records.append(closed)
    db = make_db(tmp_path, records)
    reestimate_active(db, _tracks(tmp_path))
    assert extras_of(db, "deliverable.d4~00000004")["estimate_cost_usd"] == 99.0
    assert "estimate_source" not in extras_of(db, "deliverable.d4~00000004")
    assert extras_of(db, "deliverable.d5~00000005")["estimate_cost_usd"] is None


def test_reestimate_dry_run_writes_nothing(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in (1, 2, 3, 4)])
    assert reestimate_active(db, _tracks(tmp_path), dry_run=True)["written"] == 4
    assert extras_of(db, "deliverable.d1~00000001")["estimate_cost_usd"] is None


# ------------------------------------------------------------------
# What reads the new fields
# ------------------------------------------------------------------


def test_dashboard_shows_the_model_that_did_the_work(tmp_path):
    from agent.dashboard.benchmarks import _deliverable_row

    def row(extras: dict) -> dict:
        r = {"id": "d", "summary": "s", "status": "active", "extras": json.dumps(extras)}
        return _deliverable_row(r)

    did = row({"estimate_model": HAIKU, "estimate_reflect_version": "0.8.2",
               "actual_model": FABLE, "actual_reflect_version": "0.10.135"})
    assert did["model"] == FABLE and did["reflect_version"] == "0.10.135"
    assert row({"estimate_model": HAIKU, "actual_model": UNKNOWN})["model"] == UNKNOWN
    assert row({"estimate_model": HAIKU, "estimate_work_model": OPUS})["model"] == OPUS
    assert row({"estimate_model": "claude-sonnet-4-6"})["model"] == "claude-sonnet-4-6"


def test_track_work_model_precedence_and_one_default(tmp_path):
    import agent.runtime.wake as wake

    assert wake.DEFAULT_MODEL is DEFAULT_MODEL
    (tmp_path / "config.yaml").write_text("model: claude-opus-5-5\n")
    assert track_work_model(tmp_path, env={"REFLECT_MODEL": FABLE}) == OPUS
    (tmp_path / "config.yaml").write_text("effort: high\n")
    assert track_work_model(tmp_path, env={"REFLECT_MODEL": FABLE}) == FABLE
    assert track_work_model(tmp_path, env={}) == DEFAULT_MODEL
    assert track_work_model(tmp_path / "missing", env={}) == DEFAULT_MODEL
