# <!-- @scry.entry
# id: code.test-benchmark-record-ledger~f4c7c9b0
# kind: code
# status: active
# weight: 0.7
# tags:
#   - "scope:substrate"
#   - "substrate"
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:tests"
#   - "tests"
#   - "unit-c"
# summary: >
#   Tests of the ledger writes (unit C of the lifecycle design, unit U4
#   of design.event-log-in-scry): every writer of a deliverable or task
#   record (planner declare, planner link and correction, reconciler start
#   and close with its task rows, attribution, backfill, re-estimate)
#   appends a ledger line and writes no row into scry; a writer whose line
#   cannot be appended changes nothing; a second writer waits for the
#   records lock and gives up; verify_ledgers finds a patch that does not
#   give its recorded hash. Also the patch format: diff_extras and
#   apply_patch round trips, a list that grows becomes an append, 1 and
#   true are different values. Also: test_record_ledger, every writer
#   listed, WRITERS, LockBusy, ledger-check.
# rationale: >
#   The list of writers here is the list the audit found; a new writer
#   that does not go through Records.write is not caught by these tests
#   and must be added to them.
# applies: >
#   adding a writer of deliverable or task records, changing the ledger
#   line format, changing which event name a writer uses
# seeded_questions:
#   - "Which tests show a writer writes no scry row?"
#   - "Which writers of deliverable records are covered by ledger tests?"
#   - "test ledger failure changes nothing"
# @scry.entry.end -->
"""Each writer records its change as a ledger line and writes no row.

Run:
    uv run pytest agent/runtime/benchmark/test_record_ledger.py -q
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from types import SimpleNamespace

import pytest

from agent.runtime.benchmark import records as records_module
from agent.runtime.benchmark.records import LockBusy, Records
from tests.records_seed import mirror_rows
from agent.runtime import dispatch
from agent.runtime.benchmark import bmk5_attribution as att
from agent.runtime.benchmark import bmk5_backfill, bmk8_reestimate, msg_at_repair
from agent.runtime.benchmark import record_ledger as rl
from agent.runtime.benchmark.bmk2_reconcile import FollowupFact, TrackFacts, reconcile_track

TRACK = "worker"
M1 = "2026-12-17T00-08-51Z-do-the-thing"
M2 = "2026-12-17T01-00-00Z-also-fix-this"
D1 = "deliverable.do-the-thing~aaaa1111"
T1 = "task.first-step~bbbb2222"
SCHEMA = (
    "CREATE TABLE scry__doc (id TEXT PRIMARY KEY, kind TEXT NOT NULL DEFAULT 'internal', "
    "summary TEXT NOT NULL DEFAULT '', rationale TEXT, applies TEXT, "
    "status TEXT NOT NULL DEFAULT 'active', weight REAL NOT NULL DEFAULT 0.5, "
    "current_path TEXT, content_hash TEXT, ephemeral INTEGER NOT NULL DEFAULT 0, "
    "missing_since TEXT, extras TEXT, "
    "created_at TEXT NOT NULL DEFAULT (datetime('now')), "
    "updated_at TEXT NOT NULL DEFAULT (datetime('now')))"
)


def link(stem: str, **kw) -> dict:
    return {"msg_path": f"/x/tracks/{TRACK}/inbox/{stem}.md",
            "linked_at": "2026-12-17T00:09:00Z", "is_correction": False, **kw}


def d_extras(*links: dict, **kw) -> dict:
    return {"owning_track": TRACK, "lifecycle_status": "declared", "verified_done": False,
            "reopen_count": 0, "rework_count": 0, "planning_cost_usd": 0.0,
            "inbox_messages": list(links), **kw}


def t_extras(**kw) -> dict:
    return {"deliverable_id": D1, "owning_track": TRACK,
            "task_lifecycle_status": "declared", **kw}


@pytest.fixture()
def proj(tmp_path: Path) -> SimpleNamespace:
    """A database, a tracks directory with one track, and readers."""
    tracks = tmp_path / "tracks"
    (tracks / TRACK).mkdir(parents=True)
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(SCHEMA)

    def lines() -> list[dict]:
        p = tracks / TRACK / "state" / rl.LEDGER_NAME
        return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []

    def row(doc: str) -> dict | None:
        mirror_rows(db, tracks)
        with sqlite3.connect(db) as c:
            r = c.execute("SELECT extras FROM scry__doc WHERE id = ?", (doc,)).fetchone()
        return None if r is None else json.loads(r[0])

    return SimpleNamespace(root=tmp_path, tracks=tracks, db=db, lines=lines, row=row)


def declare(proj, d=None, t=None) -> None:
    dispatch._insert_planning_records(
        proj.db,
        [SimpleNamespace(scry_id=D1, summary="Do the thing", extras=d or d_extras(link(M1)))],
        [SimpleNamespace(scry_id=T1, summary="First step", extras=t or t_extras())],
        tracks_root=proj.tracks,
    )


def attach(proj, *, correction: bool) -> None:
    new = d_extras(link(M1), link(M2, is_correction=correction))
    dispatch._update_attached_records(
        proj.db,
        [SimpleNamespace(deliverable_id=D1, updated_extras=new, planning_cost_delta=0.25)],
        tracks_root=proj.tracks,
    )


def boot(stem: str, state: str, **kw) -> FollowupFact:
    return FollowupFact(
        name=f"2026-12-17T00-10-12Z-{stem}.md", state=state, source_stem=stem,
        consumed_at="2026-12-17T00-10-12Z", closed_at=kw.get("closed_at"),
        mtime="2026-12-17T02:00:00Z", acceptance_items=1, acceptance_unchecked=0,
    )


def reconcile(proj, state: str) -> None:
    facts = TrackFacts(consumed={M1: None}, followups=[
        boot(M1, state, closed_at="2026-12-17T01:30:00Z" if state == "completed" else None)])
    reconcile_track(TRACK, tracks_root=proj.tracks, db_path=proj.db, facts=facts)


def attribute(proj, wake_id: str = "w1") -> dict:
    fdir = proj.tracks / TRACK / "followup"
    fdir.mkdir(exist_ok=True)
    (fdir / f"2026-12-17T01-59-00Z-{M1}.md").write_text(f"---\nmsg_id: {M1}\n---\nwork\n")
    return att.attribute_wake(
        track=TRACK, instance=0, wake_id=wake_id, model="claude-opus-5-5", cost_usd=1.2,
        turns=30, started_epoch=1797472800.0, ended_epoch=1797473400.0, reflect_commit="abc",
        start_snapshot=None, own_boot_stems=set(), instance_dir=proj.tracks / TRACK,
        track_dir=proj.tracks / TRACK, db_path=proj.db,
    )


def backfill(proj) -> None:
    saved = {"id": "deliverable.saved~cccc3333", "summary": "Saved", "status": "active",
             "weight": 0.7, "created_at": "2026-12-16T00:00:00Z",
             "updated_at": "2026-12-16T01:00:00Z",
             "extras": d_extras(link("2026-12-16T00-00-00Z-old"))}
    bmk5_backfill.write_backfill(proj.db, [], create_rows={saved["id"]: saved},
                                 tracks_root=proj.tracks)


def reestimate(proj) -> None:
    bmk8_reestimate._update_rows(
        proj.db, lambda _row: True, lambda _did, ex: {**ex, "estimate_cost_usd": 3.5}, False)


# ---- C1: every writer appends a line for the same change ---------------------


def test_planner_declare_writes_a_line_per_record_and_the_row_matches(proj):
    declare(proj)
    got = proj.lines()
    assert [(x["event"], x["op"], x["doc"], x["by"]) for x in got] == [
        ("declare", "insert", D1, "planner"), ("declare", "insert", T1, "planner")]
    assert got[0]["row"]["extras"] == proj.row(D1)
    assert got[1]["row"]["extras"] == proj.row(T1)
    declare(proj)  # a second pass on the same records: no line, no row change
    assert len(proj.lines()) == 2


@pytest.mark.parametrize("correction, event", [(False, "link"), (True, "correction")])
def test_planner_attach_writes_link_or_correction(proj, correction, event):
    declare(proj)
    attach(proj, correction=correction)
    last = proj.lines()[-1]
    assert (last["event"], last["op"], last["doc"]) == (event, "patch", D1)
    assert last["append"]["inbox_messages"][0]["msg_path"].endswith(f"{M2}.md")
    assert last["set"]["planning_cost_usd"] == 0.25
    assert last["after"] == rl.extras_hash(proj.row(D1))


def test_reconciler_writes_start_then_close_and_closes_the_task(proj):
    declare(proj)
    reconcile(proj, "open")
    assert proj.lines()[-1]["event"] == "start"
    assert proj.lines()[-1]["set"]["lifecycle_status"] == "in-progress"
    reconcile(proj, "completed")
    tail = [(x["event"], x["doc"], x["kind"]) for x in proj.lines()[-2:]]
    assert tail == [("close", D1, "deliverable"), ("close", T1, "task")]
    assert proj.row(T1)["task_lifecycle_status"] == "done"
    before = len(proj.lines())
    reconcile(proj, "completed")  # nothing changes: no line
    assert len(proj.lines()) == before


def test_attribution_line_carries_the_row_patch(proj):
    declare(proj)
    attribute(proj)
    wake = [x for x in proj.lines() if x.get("event") == "attribute"]
    assert len(wake) == 1 and wake[0]["wake_id"] == "w1"
    patch = wake[0]["rows"][D1]
    assert patch["set"]["wakes"][0]["wake_id"] == "w1"  # the row's first entry
    assert patch["set"]["actual_wakes"] == 1
    assert patch["after"] == rl.extras_hash(proj.row(D1))
    assert wake[0]["held"][0]["deliverable_id"] == D1  # unit B's fields are as before
    attribute(proj, wake_id="w2")  # a second wake: its entry is appended
    second = [x for x in proj.lines() if x.get("wake_id") == "w2"][0]["rows"][D1]
    assert [w["wake_id"] for w in second["append"]["wakes"]] == ["w2"]
    assert second["after"] == rl.extras_hash(proj.row(D1))


def test_attribution_row_change_after_the_wake_line_exists_gets_a_row_line(proj):
    declare(proj)
    att.append_ledger_line(proj.tracks / TRACK / "state" / rl.LEDGER_NAME,
                           {"event": "attribute", "wake_id": "w1", "track": TRACK})
    attribute(proj)
    last = proj.lines()[-1]
    assert (last["event"], last["op"], last["doc"]) == ("attribute-row", "patch", D1)
    assert proj.row(D1)["actual_wakes"] == 1
    assert sum(1 for x in proj.lines() if x.get("event") == "attribute") == 1


def test_backfill_and_reestimate_write_lines(proj):
    declare(proj)
    backfill(proj)
    assert (proj.lines()[-1]["event"], proj.lines()[-1]["op"]) == ("recreate", "insert")
    reestimate(proj)
    tail = proj.lines()[-2:]
    assert {x["event"] for x in tail} == {"reestimate"}
    assert {x["doc"] for x in tail} == {D1, "deliverable.saved~cccc3333"}


def test_a_row_of_a_track_with_no_directory_goes_to_the_unowned_ledger(proj):
    declare(proj, d=d_extras(link(M1), owning_track="gone"), t=t_extras(owning_track="gone"))
    assert proj.lines() == []
    assert not (proj.tracks / "gone").exists()
    lines, _bad = rl.read_lines(rl.unowned_ledger(proj.tracks))
    assert [x["doc"] for x in lines] == [D1, T1]


# ---- C2: a writer writes a ledger line and no scry row (question 1165) ------

WRITERS = {
    "planner declare": lambda p: declare(p),
    "planner link": lambda p: attach(p, correction=False),
    "reconciler": lambda p: reconcile(p, "open"),
    "attribution": lambda p: attribute(p),
    "backfill": lambda p: backfill(p),
    "re-estimate": lambda p: reestimate(p),
    "msg_at repair": lambda p: msg_at_repair.repair(p.tracks, p.db, by="test"),
}


def raw_rows(db: Path) -> list[tuple]:
    """The rows as they are, with nothing rebuilt first."""
    with sqlite3.connect(db) as c:
        return c.execute("SELECT * FROM scry__doc ORDER BY id").fetchall()


def all_rows(db: Path) -> list[tuple]:
    mirror_rows(db)
    return raw_rows(db)


def records_of(proj) -> list:
    r = Records.at(proj.tracks)
    return [r.deliverables(), r.tasks()]


@pytest.mark.parametrize("name", sorted(WRITERS))
def test_a_writer_changes_the_records_and_writes_no_row(proj, name):
    if name != "planner declare":
        declare(proj)
    before = records_of(proj)
    WRITERS[name](proj)
    assert records_of(proj) != before, "the writer appended no line"
    assert raw_rows(proj.db) == []


@pytest.mark.parametrize("name", sorted(WRITERS))
def test_a_writer_whose_line_cannot_be_appended_changes_nothing(
        proj, name, monkeypatch):
    if name != "planner declare":
        declare(proj)
    before = records_of(proj)

    def boom(*_a, **_k):
        raise rl.LedgerError("disk full")

    monkeypatch.setattr(records_module, "append_lines", boom)
    monkeypatch.setattr(att, "append_ledger_line", boom)
    try:
        WRITERS[name](proj)
    except rl.LedgerError:
        pass  # attribution logs the failure instead of raising
    assert records_of(proj) == before
    assert raw_rows(proj.db) == []


def test_no_writer_holds_sql_that_writes_a_scry_table():
    here = Path(__file__).parent
    write = re.compile(r"\b(INSERT\s+(OR\s+\w+\s+)?INTO|UPDATE|DELETE\s+FROM)"
                       r"\s+scry__", re.I)
    for path in sorted(here.glob("*.py")):
        if path.name.startswith("test_"):
            continue
        assert not write.search(path.read_text()), path.name


def test_a_second_writer_waits_and_then_gives_up(proj):
    declare(proj)
    records = Records.at(proj.tracks)
    with records.write():
        with pytest.raises(LockBusy):
            with records.write(timeout=0.05):
                pass
    with records.write(timeout=0.05):
        pass  # released


def test_verify_finds_a_patch_that_does_not_give_its_hash(proj):
    declare(proj)
    reconcile(proj, "open")
    ledger = rl.ledger_file(proj.tracks, TRACK)
    clean = rl.verify_ledgers(proj.tracks)
    assert clean["gaps"] == [] and clean["ledgers"] == 1 and clean["records"] == 2
    lines, _bad = rl.read_lines(ledger)
    patch = [x for x in lines if x.get("doc") == D1 and x.get("op") == "patch"][-1]
    rl.append_lines(ledger, [{**patch, "set": {"reopen_count": 9}, "after": "0" * 12}])
    res = rl.verify_ledgers(proj.tracks)
    assert [(g["id"], g["gaps"]) for g in res["gaps"]] == [(D1, 1)]
    # A snapshot line makes the record whole again.
    row = Records.at(proj.tracks).get(D1)
    rl.append_lines(ledger, [{"event": "snapshot", "op": "snapshot", "doc": D1,
                              "kind": "deliverable", "track": TRACK, "row": row}])
    assert rl.verify_ledgers(proj.tracks, TRACK)["gaps"] == []


def test_verify_counts_a_line_it_cannot_read(proj):
    declare(proj)
    with open(rl.ledger_file(proj.tracks, TRACK), "a") as fh:
        fh.write("not json\n")
    assert rl.verify_ledgers(proj.tracks)["unreadable_lines"] == 1


# ---- The patch format ---------------------------------------------------------


@pytest.mark.parametrize("old, new", [
    ({"a": 1, "b": [1, 2]}, {"a": 1, "b": [1, 2, 3], "c": None}),
    ({"a": 1, "b": 2}, {"b": 2}),
    ({"a": [1, 2]}, {"a": [2, 1]}),
    ({"a": 1}, {"a": True}),
    ({"a": 1}, {"a": 1.0}),
    ({"a": {"x": 1}}, {"a": {"x": 2}}),
    ({}, {"a": []}),
])
def test_patch_round_trip(old, new):
    patch = rl.diff_extras(old, new)
    assert patch, "these differ as JSON"
    assert rl.strict(rl.apply_patch(old, patch)) == rl.strict(new)


def test_a_list_that_grows_is_an_append_and_equal_extras_give_no_patch():
    assert rl.diff_extras({"w": [1]}, {"w": [1, 2]}) == {"append": {"w": [2]}}
    assert rl.diff_extras({"a": 1, "b": [1]}, {"b": [1], "a": 1}) == {}
