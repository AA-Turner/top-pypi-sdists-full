# <!-- @scry.entry
# id: code.test-benchmark-estimates-accepted~112e1503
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
#   - "topic:tests"
#   - "tests"
# summary: >
#   Tests that the estimation engine counts accepted deliverables as
#   finished work: query_analogs finds analogs from records whose
#   lifecycle_status is accepted and that have actuals, matches them on
#   actual_model and not on the planner's estimate_model, leaves out
#   partial and unknown-model records and a record's own id; attribution
#   records the model and reflect version that did the work; the
#   planning pass leaves an estimate blank with fewer than three analogs,
#   matches on the track's model, keeps task estimates apart from
#   deliverable actuals and writes ETA fields json.dumps accepts. Also:
#   test accepted analogs, actual_model test, sparse-data rule test,
#   MIN_ANALOGS test, estimate_work_model test.
# rationale: >
#   Every estimate on the Benchmarks tab was blank because the corpus
#   read the scry status column. These tests fail if it does again.
# applies: >
#   changing query_analogs, changing what attribution writes on a
#   deliverable, changing _apply_estimation in the planning pass
# seeded_questions:
#   - "Which test covers analogs from accepted deliverables?"
#   - "Which test covers the sparse-data rule for estimates?"
# @scry.entry.end -->
"""Accepted deliverables as analogs; the recorded model; the sparse rule."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from agent.runtime.benchmark.bmk5_attribution import (
    UNKNOWN,
    actual_versions,
    apply_entry,
    make_entry,
)
from agent.runtime.benchmark.bmk8_estimation import MIN_ANALOGS, query_analogs
from agent.runtime.benchmark.bmk9_planning_pass import _apply_estimation
from tests.records_seed import seed_ledgers, mirror_rows

FABLE, HAIKU = "claude-fable-5-2", "claude-haiku-4-5"


def make_db(tmp_path: Path, records: list[dict]) -> Path:
    """A scry__doc table holding *records* (id, kind, status, extras)."""
    db = tmp_path / "project.db"
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS scry__doc (id TEXT PRIMARY KEY, kind TEXT, "
        "summary TEXT, status TEXT, weight REAL, extras TEXT, created_at TEXT, "
        "updated_at TEXT)"
    )
    for i, r in enumerate(records):
        conn.execute(
            "INSERT INTO scry__doc VALUES (?, ?, ?, ?, 0.7, ?, ?, ?)",
            (r["id"], r.get("kind", "deliverable"), r.get("summary", r["id"]),
             r.get("status", "active"), json.dumps(r["extras"]),
             f"2026-12-17T00:00:{i:02d}Z", f"2026-12-17T00:00:{i:02d}Z"),
        )
    conn.commit()
    conn.close()
    seed_ledgers(db)
    return db


def accepted(i: int, *, cost: float = 10.0, category: str = "code-shipping",
             model: str | None = FABLE, **more) -> dict:
    """An accepted planner record: scry status active, estimate_model Haiku."""
    extras = {
        "category": category, "owning_track": "t", "lifecycle_status": "accepted",
        "estimate_model": HAIKU, "estimate_reflect_version": "0.8.2",
        "estimate_cost_usd": None, "actual_cost_usd": cost, "actual_turns": 50.5,
        "actual_wall_clock_min": 20.4, "closed_at": f"2026-12-17T01:00:{i:02d}Z",
    }
    if model is not None:
        extras["actual_model"] = model
    extras.update(more)
    return {"id": f"deliverable.d{i}~0000000{i}", "status": "active", "extras": extras}


# ------------------------------------------------------------------
# query_analogs
# ------------------------------------------------------------------


def test_analogs_found_from_accepted_records_with_actuals(tmp_path):
    db = make_db(tmp_path, [accepted(i, cost=float(i)) for i in (1, 2, 3)])
    got = query_analogs("code-shipping", FABLE, "deliverable", db_path=db)
    assert got.matches == 3
    assert got.median_cost_usd == 2.0
    assert got.median_turns == 50 and got.median_wall_clock_min == 20


def test_analogs_matched_on_actual_model_not_planner_model(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in (1, 2, 3)])
    assert query_analogs("code-shipping", HAIKU, "deliverable", db_path=db).matches == 0
    assert query_analogs("code-shipping", FABLE, "deliverable", db_path=db).matches == 3


def test_analogs_leave_out_unfinished_partial_and_unknown(tmp_path):
    records = [
        accepted(1),
        accepted(2, lifecycle_status="in-progress"),
        accepted(3, actuals_partial=True),
        accepted(4, model=UNKNOWN),
        accepted(5, actual_cost_usd=None),
        accepted(6, category="design"),
    ]
    db = make_db(tmp_path, records)
    assert query_analogs("code-shipping", FABLE, "deliverable", db_path=db).matches == 1


def test_analogs_without_actual_model_use_costliest_wake_entry(tmp_path):
    wakes = [{"wake_id": "a", "model": "claude-opus-5-5", "cost_usd": 1.0},
             {"wake_id": "b", "model": FABLE, "cost_usd": 9.0}]
    db = make_db(tmp_path, [accepted(1, model=None, wakes=wakes)])
    assert query_analogs("code-shipping", FABLE, "deliverable", db_path=db).matches == 1
    assert query_analogs("code-shipping", "claude-opus-5-5", "deliverable", db_path=db).matches == 0


def test_analogs_unknown_actual_model_falls_back_to_wake_entries(tmp_path):
    """A record marked unknown that later gained a wake entry from a wake
    running older code still becomes an analog."""
    wakes = [{"wake_id": "a", "model": FABLE, "cost_usd": 9.0}]
    db = make_db(tmp_path, [accepted(1, model=UNKNOWN, wakes=wakes),
                            accepted(2, model=UNKNOWN)])
    assert query_analogs("code-shipping", FABLE, "deliverable", db_path=db).matches == 1


def test_analogs_exclude_the_record_itself(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in (1, 2, 3)])
    got = query_analogs("code-shipping", FABLE, "deliverable", db_path=db,
                        exclude_id="deliverable.d2~00000002")
    assert got.matches == 2


def test_closed_records_still_count_on_estimate_model(tmp_path):
    closed = accepted(1, model=None)
    closed["status"] = "closed"
    closed["extras"].pop("lifecycle_status")
    db = make_db(tmp_path, [closed])
    assert query_analogs("code-shipping", HAIKU, "deliverable", db_path=db).matches == 1


# ------------------------------------------------------------------
# Attribution records the model and version that did the work
# ------------------------------------------------------------------


def _entry(wake_id: str, model: str | None, cost: float, version: str | None = None) -> dict:
    return make_entry(wake_id=wake_id, instance=1, model=model, share=1.0,
                      cost_usd=cost, turns=10, wall_clock_min=5.0,
                      ended_at="2026-12-17T02:00:00Z", reflect_version=version)


def test_actual_model_recorded_from_the_wake_not_the_planner_stamp():
    extras = {"estimate_model": HAIKU, "estimate_reflect_version": "0.8.2"}
    out = apply_entry(extras, _entry("w1", FABLE, 4.0, "0.10.163"), partial=False)
    assert out["actual_model"] == FABLE and out["actual_models"] == [FABLE]
    assert out["actual_reflect_version"] == "0.10.163"
    assert out["wakes"][0]["reflect_version"] == "0.10.163"
    # The planner's stamp is not rewritten.
    assert out["estimate_model"] == HAIKU and out["estimate_reflect_version"] == "0.8.2"


def test_actual_model_is_the_one_with_the_largest_cost_share():
    one = apply_entry({}, _entry("w1", "claude-opus-5-5", 2.0, "0.10.100"), partial=False)
    two = apply_entry(one, _entry("w2", FABLE, 7.0, "0.10.163"), partial=False)
    three = apply_entry(two, _entry("w3", "claude-opus-5-5", 3.0, "0.10.100"), partial=False)
    assert three["actual_model"] == FABLE
    assert three["actual_models"] == [FABLE, "claude-opus-5-5"]
    assert three["actual_reflect_version"] == "0.10.163"


def test_actual_model_unknown_when_no_wake_names_one():
    got = actual_versions([{"wake_id": "w1", "model": None, "cost_usd": 3.0}])
    assert got["actual_model"] == UNKNOWN and got["actual_models"] == []
    assert got["actual_reflect_version"] == UNKNOWN


def test_actual_model_counts_wakes_when_no_cost_is_known():
    wakes = [{"wake_id": "w1", "model": FABLE}, {"wake_id": "w2", "model": FABLE},
             {"wake_id": "w3", "model": "claude-opus-5-5"}]
    assert actual_versions(wakes)["actual_model"] == FABLE


# ------------------------------------------------------------------
# Planning pass: sparse rule, work model, tasks, stored ETA
# ------------------------------------------------------------------


def _estimate(db: Path, **kw) -> dict:
    args = dict(extras={}, category="code-shipping", model=HAIKU,
                reflect_version="0.10.163", declared_at="2026-12-17T03:00:00Z",
                queue_depth=0, db_path=db, work_model=FABLE)
    args.update(kw)
    return _apply_estimation(**args)


def test_sparse_rule_blanks_a_category_with_too_few_analogs(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in range(1, MIN_ANALOGS)]
                 + [accepted(7, category="design"), accepted(8, category="design"),
                    accepted(9, category="design")])
    sparse = _estimate(db)
    assert sparse["estimate_analogs"] == MIN_ANALOGS - 1
    for key in ("estimate_cost_usd", "estimate_turns", "estimate_wall_clock_min",
                "estimate_expected_start", "estimate_eta"):
        assert sparse[key] is None, key
    # A category with enough analogs on the same database is filled.
    assert _estimate(db, category="design")["estimate_cost_usd"] == 10.0


def test_estimate_written_with_enough_analogs_and_storable_as_json(tmp_path):
    db = make_db(tmp_path, [accepted(i, cost=float(i)) for i in (1, 2, 3)])
    got = _estimate(db)
    assert got["estimate_cost_usd"] == 2.0 and got["estimate_analogs"] == 3
    assert got["estimate_expected_start"] == "2026-12-17T03:00:00Z"
    assert got["estimate_eta"] == "2026-12-17T03:20:00Z"
    # The dispatcher stores extras with json.dumps; a datetime would raise.
    json.dumps(got)


def test_estimate_looked_up_for_the_track_model_and_stamps_both(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in (1, 2, 3)])
    got = _estimate(db)
    assert got["estimate_model"] == HAIKU          # the planner's model
    assert got["estimate_work_model"] == FABLE     # the model matched on
    assert got["estimate_cost_usd"] == 10.0
    # With no work model the planner's own model is matched: no analogs.
    assert _estimate(db, work_model=None)["estimate_cost_usd"] is None


def test_task_estimate_is_not_taken_from_deliverables(tmp_path):
    db = make_db(tmp_path, [accepted(i) for i in (1, 2, 3)])
    got = _estimate(db, kind="task")
    assert got["estimate_analogs"] == 0 and got["estimate_cost_usd"] is None


def test_planning_pass_record_with_an_estimate_is_stored_by_the_dispatcher(tmp_path):
    """The whole path: plan a message, estimate it, insert the row."""
    from agent.runtime import dispatch
    from agent.runtime.benchmark.bmk9_planning_pass import InboxItemRef, run_planning_pass

    db = make_db(tmp_path, [accepted(i, cost=float(i)) for i in (1, 2, 3)])
    conn = sqlite3.connect(str(db))
    conn.execute("CREATE TABLE scry__doc_tag (doc_id TEXT, tag TEXT)")
    conn.commit()
    conn.close()
    answer = json.dumps({
        "action": "open_new", "summary": "Build feature X",
        "category": "code-shipping", "acceptance_check": "pytest -k x",
        "tasks": [{"summary": "Implement X", "category": "code-shipping",
                   "acceptance_check": "pytest -k x"}],
    })
    item = InboxItemRef(
        path="inbox/m.md", msg_at="2026-12-17T03:00:00Z",
        text="---\nfrom: originator\nto: t\nkind: request\n---\n\nBuild X.\n")
    out = run_planning_pass(
        inbox_items=[item], followup_items=[], model_fn=lambda p: (answer, 0.0),
        db_path=db, owning_track="t", model=HAIKU, reflect_version="0.10.163",
        work_model=FABLE)
    planned = out.new_deliverables[0]
    assert planned.extras["estimate_cost_usd"] == 2.0
    assert planned.extras["estimate_eta"] is not None
    # A task has no finished tasks to be estimated from.
    assert out.all_new_tasks[0].extras["estimate_cost_usd"] is None

    dispatch._insert_planning_records(db, out.new_deliverables, out.all_new_tasks)
    mirror_rows(db)
    conn = sqlite3.connect(str(db))
    stored = json.loads(conn.execute(
        "SELECT extras FROM scry__doc WHERE id = ?", (planned.scry_id,)).fetchone()[0])
    conn.close()
    assert stored["estimate_cost_usd"] == 2.0 and stored["estimate_work_model"] == FABLE
