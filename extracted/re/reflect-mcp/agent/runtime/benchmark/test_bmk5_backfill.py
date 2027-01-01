# <!-- @scry.entry
# id: code.test-benchmark-derived-wake-backfill~a4fc1dee
# kind: code
# status: active
# weight: 0.5
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:threads"
#   - "threads"
#   - "backfill"
#   - "scope:tests"
#   - "tests"
# summary: >
#   Tests for bmk5_backfill, the writer of derived wake entries on
#   deliverable records: the entry shape, a second run that changes
#   nothing, a record with no row, an entry attribution already wrote
#   for the same wake, reports of a wake whose transcript was missing,
#   entry order, the dry run, and attribution adding an entry after a
#   backfill. Create mode: a missing row is put back from its saved
#   line with every saved field and the recreated marks, a second run
#   creates nothing, an existing row is never changed, a row with no
#   saved line is counted and not made up; a saved deliverable the
#   links file does not name is put back, one whose inbox message a
#   row already links is left out as replaced, a saved task row goes
#   back when its deliverable has a row, and a second run puts back
#   nothing. Also: test_bmk5_backfill,
#   idempotent backfill test, derived true entry, reports backfill
#   tests, recreate lost deliverable rows tests, create-from tests,
#   task rows put back tests, replaced deliverable test, message keys.
# rationale: >
#   Pins that the backfill changes only extras.wakes, never overwrites
#   what attribution wrote, and can be re-run after a database restore
#   without writing twice.
# applies: >
#   changing bmk5_backfill, changing the extras.wakes entry shape,
#   checking the backfill is idempotent
# seeded_questions:
#   - "Where are the tests for the derived wake backfill?"
#   - "test backfill idempotent extras.wakes"
# @scry.entry.end -->
"""Tests for bmk5_backfill.

Run:
    uv run pytest agent/runtime/benchmark/test_bmk5_backfill.py -q
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from agent.runtime.benchmark import bmk5_attribution as att
from agent.runtime.benchmark import bmk5_backfill as bf
from tests.records_seed import seed_ledgers, mirror_rows

W1 = "2026-12-15T15-53-17Z-n1"
W2 = "2026-12-17T00-27-10Z_worker_n001"
R1 = "agent/runtime/tracks/worker/reports/2026-12-15T16-08-35Z-wake-a.md"
R2 = "agent/runtime/tracks/worker/reports/2026-12-17T00-40-00Z-wake-b.md"


def _wake(wake_id=W1, *, instance=1, reports=(R1,), transcript=True, ended="2026-12-15T16:09:53Z"):
    return {"wake_id": wake_id, "instance": instance, "ended_at": ended,
            "started_at": "2026-12-15T15:53:17Z", "transcript_present": transcript,
            "reports": [{"path": p, "tool": "Write", "exists": True} for p in reports]}


def _rec(did="d.a", *wakes):
    return {"deliverable_id": did, "track": "worker", "wakes": list(wakes) or [_wake()]}


def _extras(**kw) -> dict:
    d = {"owning_track": "worker", "lifecycle_status": "accepted", "reopen_count": 0,
         "inbox_messages": [{"msg_path": "/x/tracks/worker/inbox/m.md"}]}
    d.update(kw)
    return d


def _db(tmp_path: Path, rows: dict[str, dict]) -> Path:
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS scry__doc (id TEXT PRIMARY KEY, kind TEXT, summary TEXT, "
            "status TEXT, weight REAL, extras TEXT, created_at TEXT, updated_at TEXT)"
        )
        for i, e in rows.items():
            c.execute("INSERT INTO scry__doc (id, kind, extras, updated_at) "
                      "VALUES (?, 'deliverable', ?, '2026-12-15T00:00:00Z')", (i, json.dumps(e)))
    seed_ledgers(db)
    return db


def _raw(db: Path, doc_id: str) -> tuple[str, str]:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return c.execute("SELECT extras, updated_at FROM scry__doc WHERE id=?", (doc_id,)).fetchone()


def _row(db: Path, doc_id: str) -> dict:
    return json.loads(_raw(db, doc_id)[0])


def test_writes_one_derived_entry_with_its_reports(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    res = bf.write_backfill(db, [_rec()], source="threads-backfill-2026-12-17")
    assert res["written"] == ["d.a"]
    assert _row(db, "d.a")["wakes"] == [{
        "wake_id": W1, "instance": 1, "model": None, "share": None, "cost_usd": None,
        "turns": None, "wall_clock_min": None, "ended_at": "2026-12-15T16:09:53Z",
        "reports": [R1], "derived": True, "derived_from": "threads-backfill-2026-12-17",
    }]


def test_second_run_changes_nothing(tmp_path):
    db = _db(tmp_path, {"d.a": _extras(), "d.b": _extras()})
    recs = [_rec("d.a"), _rec("d.b", _wake(W2, reports=(R2,)))]
    first = bf.write_backfill(db, recs)
    assert sorted(first["written"]) == ["d.a", "d.b"]
    # Make a second write visible if one happens.
    with sqlite3.connect(db) as c:
        c.execute("UPDATE scry__doc SET updated_at = 'after-first-run'")
    before = {i: _raw(db, i) for i in ("d.a", "d.b")}
    second = bf.write_backfill(db, recs)
    assert second["written"] == []
    assert sorted(second["unchanged"]) == ["d.a", "d.b"]
    assert {i: _raw(db, i) for i in ("d.a", "d.b")} == before


def test_only_the_wakes_key_changes(tmp_path):
    start = _extras(actual_cost_usd=None, estimate_cost_usd=3.5, closed_at="2026-12-15T16:10:00Z")
    db = _db(tmp_path, {"d.a": start})
    bf.write_backfill(db, [_rec()])
    after = _row(db, "d.a")
    assert {k: v for k, v in after.items() if k != "wakes"} == start
    assert "actual_wakes" not in after


def test_record_with_no_row_is_counted_and_creates_nothing(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    res = bf.write_backfill(db, [_rec("d.gone"), _rec("d.a")])
    assert res["no_row"] == ["d.gone"] and res["written"] == ["d.a"]
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT count(*) FROM scry__doc").fetchone()[0] == 1


def test_entry_attribution_wrote_keeps_its_fields_and_gains_reports(tmp_path):
    real = att.make_entry(wake_id=W2, instance=1, model="claude-opus-5-5", share=0.5,
                          cost_usd=3.8, turns=40, wall_clock_min=12.0,
                          ended_at="2026-12-17T00:40:10Z")
    db = _db(tmp_path, {"d.a": _extras(wakes=[real], actual_cost_usd=1.9, actual_wakes=1)})
    res = bf.write_backfill(db, [_rec("d.a", _wake(W2, reports=(R2,)))])
    assert res["written"] == ["d.a"]
    after = _row(db, "d.a")
    assert after["wakes"] == [{**real, "reports": [R2]}]
    assert "derived" not in after["wakes"][0]
    assert after["actual_cost_usd"] == 1.9 and after["actual_wakes"] == 1


def test_entry_that_already_has_reports_is_left_alone(tmp_path):
    real = {"wake_id": W2, "instance": 1, "share": 1.0, "cost_usd": 2.0, "reports": []}
    db = _db(tmp_path, {"d.a": _extras(wakes=[real])})
    before = _raw(db, "d.a")
    res = bf.write_backfill(db, [_rec("d.a", _wake(W2, reports=(R2,)))])
    assert res["unchanged"] == ["d.a"]
    assert _raw(db, "d.a") == before


def test_wake_that_wrote_no_report_gets_an_empty_list(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    bf.write_backfill(db, [_rec("d.a", _wake(reports=()))])
    assert _row(db, "d.a")["wakes"][0]["reports"] == []


def test_wake_with_no_transcript_gets_null_reports(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    bf.write_backfill(db, [_rec("d.a", _wake(reports=(), transcript=False))])
    assert _row(db, "d.a")["wakes"][0]["reports"] is None


def test_report_file_that_did_not_exist_is_left_out():
    w = _wake()
    w["reports"].append({"path": R2, "tool": "Write", "exists": False})
    assert bf.derived_entries(_rec("d.a", w))[0]["reports"] == [R1]


def test_entries_are_sorted_by_wake_id_and_one_per_wake(tmp_path):
    later = {"wake_id": "2026-12-17T03-00-00Z_worker_n002", "instance": 2, "share": 1.0,
             "cost_usd": 1.0, "reports": [R2]}
    db = _db(tmp_path, {"d.a": _extras(wakes=[later])})
    rec = _rec("d.a", _wake(W2, reports=(R2,)), _wake(W1), _wake(W1))
    bf.write_backfill(db, [rec])
    assert [w["wake_id"] for w in _row(db, "d.a")["wakes"]] == [W1, W2, later["wake_id"]]


def test_record_with_no_wakes_is_counted_and_not_written(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    before = _raw(db, "d.a")
    res = bf.write_backfill(db, [{"deliverable_id": "d.a", "wakes": []}])
    assert res["no_wakes"] == ["d.a"] and res["written"] == []
    assert _raw(db, "d.a") == before


def test_dry_run_counts_and_writes_nothing(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    before = _raw(db, "d.a")
    res = bf.write_backfill(db, [_rec()], dry_run=True)
    assert res["written"] == ["d.a"] and res["dry_run"] is True
    assert _raw(db, "d.a") == before


def test_attribution_can_add_an_entry_after_a_backfill(tmp_path):
    db = _db(tmp_path, {"d.a": _extras()})
    bf.write_backfill(db, [_rec()])
    real = att.make_entry(wake_id=W2, instance=1, model="claude-opus-5-5", share=1.0,
                          cost_usd=2.0, turns=10, wall_clock_min=5.0,
                          ended_at="2026-12-17T00:40:10Z")
    new = att.apply_entry(_row(db, "d.a"), real, partial=False)
    assert [w["wake_id"] for w in new["wakes"]] == [W1, W2]
    # The derived wake's cost is not known, so the sum is not known.
    assert new["actual_cost_usd"] is None
    assert new["actual_turns"] == 10 and new["actual_wakes"] == 2


def test_load_records_and_cli(tmp_path, capsys):
    db = _db(tmp_path, {"d.a": _extras()})
    f = tmp_path / "links.jsonl"
    f.write_text(json.dumps(_rec()) + "\n\n" + json.dumps(_rec("d.gone")) + "\n")
    assert [r["deliverable_id"] for r in bf.load_records(f)] == ["d.a", "d.gone"]
    assert bf.main([str(f), "--db", str(db), "--source", "t"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["written"] == 1 and out["no_row"] == ["d.gone"]
    assert _row(db, "d.a")["wakes"][0]["derived_from"] == "t"
    assert bf.main([str(f), "--db", str(tmp_path / "missing.db")]) == 2


# ------------------------------------------------------------------
# Create mode: a deliverable with no row is put back from a saved row
# ------------------------------------------------------------------

# scry__doc as scry creates it (NOT NULL columns and defaults included),
# so an insert that would fail on the live table fails here too.
_SCRY_DOC = """
CREATE TABLE scry__doc (
  id           TEXT PRIMARY KEY,
  kind         TEXT NOT NULL DEFAULT 'internal',
  summary      TEXT NOT NULL DEFAULT '',
  rationale    TEXT,
  applies      TEXT,
  status       TEXT NOT NULL DEFAULT 'active',
  weight       REAL NOT NULL DEFAULT 0.5,
  current_path TEXT,
  content_hash TEXT,
  ephemeral    INTEGER NOT NULL DEFAULT 0,
  missing_since TEXT,
  extras       TEXT,
  created_at   TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at   TEXT NOT NULL DEFAULT (datetime('now'))
)"""


def _real_db(tmp_path: Path, rows: dict[str, dict] | None = None) -> Path:
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(_SCRY_DOC)
        for i, e in (rows or {}).items():
            c.execute("INSERT INTO scry__doc (id, kind, summary, extras, created_at, updated_at) "
                      "VALUES (?, 'deliverable', 'kept summary', ?, '2026-12-01T00:00:00Z', "
                      "'2026-12-15T00:00:00Z')", (i, json.dumps(e)))
    seed_ledgers(db)
    return db


def _saved(did="d.lost", **kw) -> dict:
    """One line of a saved-rows file, as recover_rows.py writes it."""
    line = {"id": did, "kind": "deliverable", "summary": "The planner's summary",
            "status": "active", "weight": 0.7, "current_path": None,
            "created_at": "2026-12-16T10:00:00Z", "updated_at": "2026-12-17T00:19:18Z",
            "recovered_from": "project.db.copy",
            "extras": _extras(category="code-shipping", estimate_cost_usd=None,
                              planning_cost_usd=0.0, closed_at="2026-12-16T10:30:00Z",
                              inbox_messages=[_msg(did)])}
    line.update(kw)
    return line


def _msg(name: str, track: str = "worker", where: str = "inbox") -> dict:
    """One inbox_messages entry; each saved row links its own message."""
    return {"msg_path": f"/x/tracks/{track}/{where}/2026-12-16T10-00-00Z-{name}.md"}


def _task(tid="task.t1", did="d.lost", **kw) -> dict:
    """One task line of a saved-rows file."""
    line = {"id": tid, "kind": "task", "summary": "A step of the work",
            "status": "active", "weight": 0.7, "current_path": None,
            "created_at": "2026-12-16T10:00:00Z", "updated_at": "2026-12-16T23:00:00Z",
            "recovered_from": "project.db.copy",
            "extras": {"deliverable_id": did, "owning_track": "worker",
                       "task_lifecycle_status": "done", "close_kind": "with-deliverable",
                       "estimate_cost_usd": None, "verified_done": False}}
    line.update(kw)
    return line


def _kinds(db: Path) -> dict[str, int]:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return dict(c.execute("SELECT kind, count(*) FROM scry__doc GROUP BY kind"))


def _full(db: Path, doc_id: str) -> dict | None:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        c.row_factory = sqlite3.Row
        r = c.execute("SELECT * FROM scry__doc WHERE id=?", (doc_id,)).fetchone()
    return dict(r) if r else None


def _count(db: Path) -> int:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return c.execute("SELECT count(*) FROM scry__doc").fetchone()[0]


def test_create_puts_back_a_missing_row_from_its_saved_line(tmp_path):
    db = _real_db(tmp_path)
    saved = _saved()
    res = bf.write_backfill(db, [_rec("d.lost")], source="tb", create_rows={"d.lost": saved})
    assert res["created"] == ["d.lost"] and res["no_row"] == [] and res["written"] == []
    row = _full(db, "d.lost")
    assert (row["kind"], row["summary"], row["status"], row["weight"]) == (
        "deliverable", "The planner's summary", "active", 0.7)
    assert row["created_at"] == "2026-12-16T10:00:00Z"   # the saved row's, not now
    assert row["current_path"] is None and row["ephemeral"] == 0
    extras = json.loads(row["extras"])
    marks = {k: extras.pop(k) for k in list(extras) if k.startswith("recreated")}
    wakes = extras.pop("wakes")
    assert extras == saved["extras"]                     # every saved field, unchanged
    assert marks == {"recreated": True, "recreated_at": row["updated_at"],
                     "recreated_from": "tb", "recreated_kind": "recovered",
                     "recreated_row_as_of": "2026-12-17T00:19:18Z"}
    assert [w["wake_id"] for w in wakes] == [W1] and wakes[0]["derived"] is True


def test_second_run_with_create_creates_nothing_and_changes_nothing(tmp_path):
    db = _real_db(tmp_path, {"d.kept": _extras()})
    recs = [_rec("d.lost"), _rec("d.lost2", _wake(W2, reports=(R2,))), _rec("d.kept")]
    rows = {"d.lost": _saved(), "d.lost2": _saved("d.lost2")}
    first = bf.write_backfill(db, recs, create_rows=rows)
    assert sorted(first["created"]) == ["d.lost", "d.lost2"] and first["written"] == ["d.kept"]
    assert _count(db) == 3
    with sqlite3.connect(db) as c:
        c.execute("UPDATE scry__doc SET updated_at = 'after-first-run'")
    before = {i: _full(db, i) for i in ("d.lost", "d.lost2", "d.kept")}
    second = bf.write_backfill(db, recs, create_rows=rows)
    assert second["created"] == [] and second["written"] == []
    assert sorted(second["unchanged"]) == ["d.kept", "d.lost", "d.lost2"]
    assert _count(db) == 3
    assert {i: _full(db, i) for i in ("d.lost", "d.lost2", "d.kept")} == before


def test_create_never_changes_a_row_that_exists(tmp_path):
    start = _extras(category="ops")
    db = _real_db(tmp_path, {"d.a": start})
    res = bf.write_backfill(db, [_rec("d.a")], create_rows={"d.a": _saved("d.a")})
    assert res["created"] == [] and res["written"] == ["d.a"]
    row = _full(db, "d.a")
    assert row["summary"] == "kept summary" and row["created_at"] == "2026-12-01T00:00:00Z"
    extras = json.loads(row["extras"])
    assert {k: v for k, v in extras.items() if k != "wakes"} == start
    assert not any(k.startswith("recreated") for k in extras)


def test_no_row_and_no_saved_line_is_counted_and_nothing_is_made_up(tmp_path):
    db = _real_db(tmp_path)
    res = bf.write_backfill(db, [_rec("d.nowhere")], create_rows={})
    assert res["no_row_source"] == ["d.nowhere"] and res["created"] == []
    assert _count(db) == 0


def test_without_create_rows_a_missing_row_is_still_not_created(tmp_path):
    db = _real_db(tmp_path)
    res = bf.write_backfill(db, [_rec("d.lost")])
    assert res["no_row"] == ["d.lost"] and res["created"] == [] and _count(db) == 0


def test_created_row_holds_no_invented_cost_or_share(tmp_path):
    db = _real_db(tmp_path)
    bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": _saved()})
    extras = json.loads(_full(db, "d.lost")["extras"])
    w = extras["wakes"][0]
    assert [w[k] for k in ("model", "share", "cost_usd", "turns", "wall_clock_min")] == [None] * 5
    assert extras["estimate_cost_usd"] is None
    assert not any(k.startswith("actual_") for k in extras)


def test_saved_row_keeps_the_wake_entries_it_already_had(tmp_path):
    real = {"wake_id": W2, "instance": 1, "model": "m", "share": 1.0, "cost_usd": 2.5,
            "turns": 9, "wall_clock_min": 4.0, "ended_at": "2026-12-17T00:40:10Z", "reports": []}
    saved = _saved()
    saved["extras"]["wakes"] = [real]
    saved["extras"]["actual_cost_usd"] = 2.5
    db = _real_db(tmp_path)
    bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": saved})
    extras = json.loads(_full(db, "d.lost")["extras"])
    assert [w["wake_id"] for w in extras["wakes"]] == [W1, W2]
    assert extras["wakes"][1] == real and extras["actual_cost_usd"] == 2.5


def test_rebuilt_line_is_marked_rebuilt_and_a_missing_created_at_is_now(tmp_path):
    db = _real_db(tmp_path)
    saved = _saved(rebuilt=True, recovered_from=None, created_at=None, updated_at=None,
                   summary=None)
    bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": saved})
    row = _full(db, "d.lost")
    extras = json.loads(row["extras"])
    assert extras["recreated_kind"] == "rebuilt" and extras["recreated_row_as_of"] is None
    assert row["created_at"] == row["updated_at"] == extras["recreated_at"]
    assert row["summary"] == ""


def test_record_with_no_wakes_is_still_created(tmp_path):
    db = _real_db(tmp_path)
    rec = {"deliverable_id": "d.lost", "track": "worker", "wakes": []}
    res = bf.write_backfill(db, [rec], create_rows={"d.lost": _saved()})
    assert res["created"] == ["d.lost"]
    assert "wakes" not in json.loads(_full(db, "d.lost")["extras"])


def test_dry_run_with_create_counts_and_inserts_nothing(tmp_path):
    db = _real_db(tmp_path)
    res = bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": _saved()}, dry_run=True)
    assert res["created"] == ["d.lost"] and _count(db) == 0


def test_load_rows_and_cli_create_from(tmp_path, capsys):
    db = _real_db(tmp_path)
    links = tmp_path / "links.jsonl"
    links.write_text(json.dumps(_rec("d.lost")) + "\n" + json.dumps(_rec("d.nowhere")) + "\n")
    rows = tmp_path / "rows.jsonl"
    task = {"id": "task.x", "kind": "task", "extras": {"deliverable_id": "d.lost"}}
    rows.write_text(json.dumps(_saved()) + "\n\n" + json.dumps(task) + "\n")
    assert list(bf.load_rows(rows)) == ["d.lost"]        # task lines are left out
    assert list(bf.load_task_rows(rows)) == ["task.x"]   # and deliverable lines here
    args = [str(links), "--db", str(db), "--source", "t", "--create-from", str(rows)]
    assert bf.main(args) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["created"] == ["d.lost"] and out["no_row_source"] == ["d.nowhere"]
    assert out["tasks_created"] == ["task.x"]
    assert bf.main(args) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["summary"]["created"] == 0 and out["unchanged"] == ["d.lost"]
    assert out["summary"]["tasks_created"] == 0 and out["summary"]["tasks_existing"] == 1
    assert _kinds(db) == {"deliverable": 1, "task": 1}


# ── create mode: saved rows the links file does not name, and task rows ───────────────


def test_saved_deliverable_the_links_file_does_not_name_is_put_back(tmp_path):
    db = _real_db(tmp_path)
    saved = _saved("d.other")
    res = bf.write_backfill(db, [], source="tb", create_rows={"d.other": saved})
    assert res["created_saved"] == ["d.other"] and res["created"] == []
    row = _full(db, "d.other")
    assert (row["kind"], row["summary"], row["created_at"]) == (
        "deliverable", "The planner's summary", "2026-12-16T10:00:00Z")
    extras = json.loads(row["extras"])
    marks = {k: extras.pop(k) for k in list(extras) if k.startswith("recreated")}
    assert extras == saved["extras"] and "wakes" not in extras
    assert marks["recreated"] is True and marks["recreated_kind"] == "recovered"
    assert marks["recreated_from"] == "tb"


def test_saved_deliverable_whose_message_a_row_already_links_is_left_out(tmp_path):
    # The planner linked the same message to a newer deliverable: the file
    # is now in .consumed/ of another instance, the track and name are the same.
    newer = _extras(inbox_messages=[
        {"msg_path": "/x/tracks/worker/.instances/2/inbox/.consumed/2026-12-16T10-00-00Z-m2.md"}])
    db = _real_db(tmp_path, {"d.newer": newer})
    old = _saved("d.old")
    old["extras"]["inbox_messages"] = [_msg("m1"), _msg("m2")]
    res = bf.write_backfill(db, [], create_rows={"d.old": old},
                            create_tasks={"task.a": _task("task.a", "d.old")})
    assert res["created_saved"] == [] and _full(db, "d.old") is None
    assert res["replaced"] == [{"id": "d.old", "by": ["d.newer"],
                                "messages": ["worker/2026-12-16T10-00-00Z-m2.md"]}]
    assert res["tasks_of_replaced"] == [{"id": "task.a", "deliverable_id": "d.old"}]
    assert res["tasks_created"] == [] and _kinds(db) == {"deliverable": 1}


def test_replaced_applies_to_a_deliverable_the_links_file_names(tmp_path):
    db = _real_db(tmp_path, {"d.newer": _extras(inbox_messages=[_msg("d.lost")])})
    res = bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": _saved()})
    assert res["created"] == [] and [r["id"] for r in res["replaced"]] == ["d.lost"]
    assert _full(db, "d.lost") is None


def test_same_file_name_in_another_track_is_not_the_same_message(tmp_path):
    db = _real_db(tmp_path, {"d.theirs": _extras(inbox_messages=[_msg("m", track="other")])})
    mine = _saved("d.mine")
    mine["extras"]["inbox_messages"] = [_msg("m", track="worker")]
    res = bf.write_backfill(db, [], create_rows={"d.mine": mine})
    assert res["created_saved"] == ["d.mine"] and res["replaced"] == []


def test_two_saved_rows_with_one_message_only_the_older_goes_back(tmp_path):
    db = _real_db(tmp_path)
    a = _saved("d.a", created_at="2026-12-16T09:00:00Z")
    b = _saved("d.b", created_at="2026-12-16T11:00:00Z")
    b["extras"]["inbox_messages"] = a["extras"]["inbox_messages"]
    res = bf.write_backfill(db, [], create_rows={"d.b": b, "d.a": a})
    assert res["created_saved"] == ["d.a"]
    assert [(r["id"], r["by"]) for r in res["replaced"]] == [("d.b", ["d.a"])]


def test_message_keys_reads_track_and_file_name():
    ex = {"inbox_messages": [
        {"msg_path": "/r/agent/runtime/tracks/t/.instances/3/inbox/.consumed/a.md"},
        {"msg_path": "/r/agent/runtime/tracks/t/inbox/a.md"},
        {"msg_path": "b.md"}, {"msg_path": None}, "not a dict"]}
    assert bf.message_keys(ex) == ["t/a.md", "/b.md"]
    assert bf.message_keys({}) == []


def test_task_rows_go_back_when_their_deliverable_has_a_row(tmp_path):
    db = _real_db(tmp_path, {"d.kept": _extras()})
    tasks = {t["id"]: t for t in (
        _task("task.of-kept", "d.kept"),            # deliverable was never lost
        _task("task.of-lost", "d.lost"),            # deliverable goes back, named in the file
        _task("task.of-other", "d.other"),          # deliverable goes back, not named
        _task("task.orphan", "d.nowhere"),          # no row and no saved row
    )}
    res = bf.write_backfill(db, [_rec("d.lost")], source="tb",
                            create_rows={"d.lost": _saved(), "d.other": _saved("d.other")},
                            create_tasks=tasks)
    assert sorted(res["tasks_created"]) == ["task.of-kept", "task.of-lost", "task.of-other"]
    assert res["tasks_no_deliverable"] == [{"id": "task.orphan", "deliverable_id": "d.nowhere"}]
    assert _kinds(db) == {"deliverable": 3, "task": 3}
    row = _full(db, "task.of-lost")
    assert (row["kind"], row["summary"], row["status"], row["weight"], row["created_at"]) == (
        "task", "A step of the work", "active", 0.7, "2026-12-16T10:00:00Z")
    extras = json.loads(row["extras"])
    marks = {k: extras.pop(k) for k in list(extras) if k.startswith("recreated")}
    assert extras == tasks["task.of-lost"]["extras"]    # every saved field, unchanged
    assert marks == {"recreated": True, "recreated_at": row["updated_at"],
                     "recreated_from": "tb", "recreated_kind": "recovered",
                     "recreated_row_as_of": "2026-12-16T23:00:00Z"}


def test_task_row_that_exists_is_never_changed(tmp_path):
    db = _real_db(tmp_path, {"d.kept": _extras()})
    with sqlite3.connect(db) as c:
        c.execute("INSERT INTO scry__doc (id, kind, summary, extras, created_at, updated_at) "
                  "VALUES ('task.live', 'task', 'live summary', '{\"a\": 1}', 'c', 'u')")
    seed_ledgers(db)
    before = _full(db, "task.live")
    res = bf.write_backfill(db, [], create_rows={},
                            create_tasks={"task.live": _task("task.live", "d.kept")})
    assert res["tasks_existing"] == 1 and res["tasks_created"] == []
    assert _full(db, "task.live") == before


def test_second_run_puts_back_no_saved_row_and_no_task(tmp_path):
    db = _real_db(tmp_path, {"d.newer": _extras(inbox_messages=[_msg("d.old")])})
    rows = {"d.lost": _saved(), "d.other": _saved("d.other"), "d.old": _saved("d.old")}
    tasks = {t["id"]: t for t in (_task("task.1", "d.lost"), _task("task.2", "d.other"),
                                  _task("task.3", "d.old"), _task("task.4", "d.nowhere"))}
    first = bf.write_backfill(db, [_rec("d.lost")], create_rows=rows, create_tasks=tasks)
    assert (first["created"], first["created_saved"]) == (["d.lost"], ["d.other"])
    assert sorted(first["tasks_created"]) == ["task.1", "task.2"]
    with sqlite3.connect(db) as c:
        c.execute("UPDATE scry__doc SET updated_at = 'after-first-run'")
        before = c.execute("SELECT * FROM scry__doc ORDER BY id").fetchall()
    second = bf.write_backfill(db, [_rec("d.lost")], create_rows=rows, create_tasks=tasks)
    assert second["created"] == second["created_saved"] == second["tasks_created"] == []
    assert second["written"] == [] and second["tasks_existing"] == 2
    # What stays out is reported the same on every run.
    for key in ("replaced", "tasks_of_replaced", "tasks_no_deliverable"):
        assert second[key] == first[key] and len(first[key]) == 1
    with sqlite3.connect(db) as c:
        assert c.execute("SELECT * FROM scry__doc ORDER BY id").fetchall() == before


def test_dry_run_counts_saved_rows_and_tasks_and_inserts_nothing(tmp_path):
    db = _real_db(tmp_path)
    res = bf.write_backfill(db, [], dry_run=True, create_rows={"d.other": _saved("d.other")},
                            create_tasks={"task.1": _task("task.1", "d.other")})
    assert res["created_saved"] == ["d.other"] and res["tasks_created"] == ["task.1"]
    assert _count(db) == 0


def test_without_create_tasks_no_task_is_put_back(tmp_path):
    db = _real_db(tmp_path)
    res = bf.write_backfill(db, [_rec("d.lost")], create_rows={"d.lost": _saved()})
    assert res["created"] == ["d.lost"] and res["tasks_created"] == []
    assert _kinds(db) == {"deliverable": 1}


def test_load_task_rows_refuses_a_task_line_without_extras(tmp_path):
    rows = tmp_path / "rows.jsonl"
    rows.write_text(json.dumps({"id": "task.x", "kind": "task", "extras": None}) + "\n")
    try:
        bf.load_task_rows(rows)
    except ValueError as exc:
        assert "task row without id or extras object" in str(exc)
    else:
        raise AssertionError("no error")
