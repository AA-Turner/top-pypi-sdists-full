# <!-- @scry.entry
# id: code.test-benchmark-held-followup-attribution~5a42de1a
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:cost-attribution"
#   - "cost-attribution"
#   - "scope:tests"
#   - "tests"
# summary: >
#   Tests for benchmark cost attribution from held followups (unit B,
#   rules A1 to A7): share split, which followups a wake held, one entry
#   and one ledger line per wake id, null-cost models, partial actuals,
#   L9 against the reconciler and the planner attach, never-raising run
#   point, and the rollup guard. Rule A8: the report files a wake wrote,
#   read from its own transcript (one, two, none, by Edit, a sibling's
#   report in the same minute). Also: test_bmk5_attribution, attribution
#   tests, held followup tests, benchmark-ledger tests, reports field
#   tests, reports_from_transcript tests.
# rationale: >
#   Pins acceptance items 1 to 8 of unit B so a later change to the
#   reconciler, planner attach or wake end cannot silently drop costs.
# applies: >
#   changing bmk5_attribution, checking attribution acceptance items 1 to 8
# seeded_questions:
#   - "Where are the cost attribution tests?"
#   - "test held followups A1 A7"
# @scry.entry.end -->
# @scry.bind attribution-tests~5a42de1a design.benchmark-lifecycle-loop~4ff27575#Attribution, as sent
"""Tests for bmk5_attribution (rules A1 to A7 of
design.benchmark-lifecycle-loop~4ff27575 section 12).

Run:
    uv run pytest agent/runtime/benchmark/test_bmk5_attribution.py -q
"""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path

import pytest

from agent.runtime.benchmark import bmk5_attribution as att
from agent.runtime.benchmark.bmk5_attribution import (
    HeldFollowup,
    attribute_wake,
    attribute_wake_safely,
    compute_shares,
    held_followups,
    snapshot_open,
)
from tests.records_seed import seed_ledgers, mirror_rows

TRACK = "worker"
M1 = "2026-12-17T00-08-51Z-do-the-thing"
M2 = "2026-12-17T01-00-00Z-also-fix-this"
M3 = "2026-12-17T01-30-00Z-third-thing"
# Wake window used by the file and run-point tests.
START_EPOCH = 1797472800.0      # 2026-12-17T02:00:00Z
END_EPOCH = START_EPOCH + 600   # 2026-12-17T02:10:00Z
START_ISO = "2026-12-17T02:00:00Z"
END_ISO = "2026-12-17T02:10:00Z"


def _link(stem: str, *, foreign: bool = False, consumed_at: str | None = None) -> dict:
    m = {"msg_path": f"/x/tracks/{TRACK}/inbox/{stem}.md", "linked_at": "2026-12-17T00:09:00Z"}
    if foreign:
        m["foreign"] = True
    if consumed_at:
        m["consumed_at"] = consumed_at
    return m


def _extras(*links: dict, **kw) -> dict:
    d = {"owning_track": TRACK, "lifecycle_status": "in-progress",
         "reopen_count": 0, "rework_count": 0, "inbox_messages": list(links)}
    d.update(kw)
    return d


def _boot(stem: str) -> HeldFollowup:
    return HeldFollowup(name=f"2026-12-17T02-00-00Z-{stem}.md", source_stem=stem)


# ---- Item 1: the pure function --------------------------------------------


def test_one_held_followup_naming_one_deliverable_gives_share_1():
    s = compute_shares([_boot(M1)], {"d.a": _extras(_link(M1))})
    assert s.deliverables == {"d.a": pytest.approx(1.0)}
    assert s.ambient == 0


def test_two_held_followups_naming_two_deliverables_give_half_each():
    s = compute_shares([_boot(M1), _boot(M2)],
                       {"d.a": _extras(_link(M1)), "d.b": _extras(_link(M2))})
    assert s.deliverables == {"d.a": pytest.approx(0.5), "d.b": pytest.approx(0.5)}
    assert s.ambient == 0


def test_one_naming_a_deliverable_and_one_naming_nothing_give_half_and_ambient_half():
    stray = HeldFollowup(name="2026-12-17T02-00-00Z-self-note.md", source_stem=None,
                         text="no message stem here")
    s = compute_shares([_boot(M1), stray], {"d.a": _extras(_link(M1))})
    assert s.deliverables == {"d.a": pytest.approx(0.5)}
    assert s.ambient == pytest.approx(0.5)
    assert {"followup": stray.name, "deliverable_id": None, "share": 0.5} in s.held


def test_nothing_held_gives_ambient_1():
    s = compute_shares([], {"d.a": _extras(_link(M1))})
    assert s.deliverables == {} and s.held == [] and s.ambient == 1.0


def test_foreign_link_is_not_a_match():
    s = compute_shares([_boot(M1)], {"d.a": _extras(_link(M1, foreign=True))})
    assert s.deliverables == {}
    assert s.ambient == pytest.approx(1.0)


def test_followup_naming_two_deliverables_splits_its_share():
    s = compute_shares([_boot(M1)], {"d.a": _extras(_link(M1)), "d.b": _extras(_link(M1))})
    assert s.deliverables == {"d.a": pytest.approx(0.5), "d.b": pytest.approx(0.5)}


def test_self_filed_followup_names_a_stem_in_its_text():
    own = HeldFollowup(name="2026-12-17T02-00-00Z-note.md", source_stem=None,
                       text=f"continues {M2}")
    s = compute_shares([own], {"d.b": _extras(_link(M2))})
    assert s.deliverables == {"d.b": pytest.approx(1.0)}


# ---- Item 2: A1, which followups a wake held ----------------------------------


def _fup(d: Path, stem: str, *, closed_at: str | None = None, mtime: float | None = None) -> Path:
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"2026-12-17T01-59-00Z-{stem}.md"
    head = f"---\nmsg_id: {stem}\n" + (f"closed_at: {closed_at}\n" if closed_at else "") + "---\n"
    p.write_text(head + "work\n")
    if mtime is not None:
        os.utime(p, (mtime, mtime))
    return p


def _move(p: Path, sub: str, *, closed_at: str | None = None, mtime: float | None = None) -> Path:
    dest = p.parent / sub
    dest.mkdir(parents=True, exist_ok=True)
    q = dest / p.name
    text = p.read_text()
    if closed_at:
        text = text.replace("---\nwork", f"closed_at: {closed_at}\n---\nwork", 1)
    q.write_text(text)
    p.unlink()
    if mtime is not None:
        os.utime(q, (mtime, mtime))
    return q


def _held_names(start, fdir) -> list[str]:
    return [h.name for h in held_followups(start, fdir, START_ISO, END_ISO)]


def test_open_at_start_and_completed_during_wake_is_held(tmp_path):
    fdir = tmp_path / "followup"
    p = _fup(fdir, M1)
    start = snapshot_open(fdir)
    _move(p, ".completed", closed_at="2026-12-17T02:05:00Z", mtime=START_EPOCH + 300)
    assert _held_names(start, fdir) == [p.name]


def test_open_at_start_and_blocked_during_wake_is_held(tmp_path):
    fdir = tmp_path / "followup"
    p = _fup(fdir, M1)
    start = snapshot_open(fdir)
    _move(p, "blocked-on-trigger")
    assert _held_names(start, fdir) == [p.name]


def test_blocked_at_start_and_at_end_is_not_held(tmp_path):
    fdir = tmp_path / "followup"
    _fup(fdir / "blocked-on-trigger", M1)
    start = snapshot_open(fdir)
    assert _held_names(start, fdir) == []


def test_filed_during_wake_and_open_at_end_is_held(tmp_path):
    fdir = tmp_path / "followup"
    fdir.mkdir()
    start = snapshot_open(fdir)
    p = _fup(fdir, M2)
    assert _held_names(start, fdir) == [p.name]


def test_completed_before_the_wake_began_is_not_held(tmp_path):
    fdir = tmp_path / "followup"
    _fup(fdir / ".completed", M1, closed_at="2026-12-17T01:00:00Z", mtime=START_EPOCH - 3600)
    start = snapshot_open(fdir)
    assert _held_names(start, fdir) == []


def test_completed_file_touched_in_wake_but_stamped_before_is_not_held(tmp_path):
    fdir = tmp_path / "followup"
    _fup(fdir / ".completed", M1, closed_at="2026-12-17T01:00:00Z", mtime=START_EPOCH + 60)
    assert _held_names({}, fdir) == []


# ---- Run-point helpers ----------------------------------------------------------


def _db(tmp_path: Path, rows: dict[str, dict]) -> Path:
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS scry__doc (id TEXT PRIMARY KEY, kind TEXT, summary TEXT, "
            "status TEXT, weight REAL, extras TEXT, created_at TEXT, updated_at TEXT)"
        )
        for i, e in rows.items():
            c.execute("INSERT INTO scry__doc (id, kind, extras) VALUES (?, 'deliverable', ?)",
                      (i, json.dumps(e)))
    seed_ledgers(db)
    return db


def _row(db: Path, doc_id: str) -> dict:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return json.loads(c.execute("SELECT extras FROM scry__doc WHERE id=?", (doc_id,)).fetchone()[0])


def _run(tmp_path: Path, db: Path, *, wake_id="w1", cost=1.2, turns=30,
         start=None, boot=None, model="claude-opus-5-5") -> dict:
    inst = tmp_path / "tracks" / TRACK
    return attribute_wake(
        track=TRACK, instance=0, wake_id=wake_id, model=model, cost_usd=cost, turns=turns,
        started_epoch=START_EPOCH, ended_epoch=END_EPOCH, reflect_commit="abc123",
        start_snapshot=start, own_boot_stems=boot or set(),
        instance_dir=inst, track_dir=inst, db_path=db,
    )


def _ledger(tmp_path: Path) -> list[dict]:
    p = tmp_path / "tracks" / TRACK / "state" / "benchmark-ledger.jsonl"
    lines = [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []
    return [x for x in lines if x.get("by") != "test"]  # not the seeded rows


# ---- Item 3: one entry and one ledger line per wake id ---------------------------


def test_wake_end_step_twice_for_one_wake_adds_one_entry_and_one_ledger_line(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    _run(tmp_path, db)
    _run(tmp_path, db)
    row = _row(db, "d.a")
    assert len(row["wakes"]) == 1 and row["actual_wakes"] == 1
    assert row["actual_cost_usd"] == pytest.approx(1.2)
    assert row["actual_turns"] == 30 and row["actual_wall_clock_min"] == 10
    lines = _ledger(tmp_path)
    assert len(lines) == 1
    assert lines[0]["held"][0]["deliverable_id"] == "d.a"
    assert lines[0]["ambient_share"] == 0
    assert lines[0]["started_at"] == START_ISO and lines[0]["ended_at"] == END_ISO


def test_wake_that_held_nothing_writes_ambient_ledger_line(tmp_path):
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    line = _run(tmp_path, db)
    assert line["held"] == [] and line["ambient_share"] == 1
    assert "wakes" not in _row(db, "d.a")
    assert len(_ledger(tmp_path)) == 1


def test_second_wake_sums_onto_the_first(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    _run(tmp_path, db, wake_id="w1", cost=1.0, turns=10)
    _run(tmp_path, db, wake_id="w2", cost=0.5, turns=4)
    row = _row(db, "d.a")
    assert row["actual_wakes"] == 2
    assert row["actual_cost_usd"] == pytest.approx(1.5)
    assert row["actual_turns"] == 14 and row["actual_wall_clock_min"] == 20


# ---- Item 4: A5, unknown price -------------------------------------------------


def test_null_cost_wake_gives_null_entry_and_null_deliverable_cost(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    _run(tmp_path, db, wake_id="w1", cost=1.0, turns=10)
    _run(tmp_path, db, wake_id="w2", cost=None, turns=6, model="mystery-model")
    row = _row(db, "d.a")
    assert row["wakes"][1]["cost_usd"] is None
    assert row["actual_cost_usd"] is None
    assert row["actual_turns"] == 16 and row["actual_wall_clock_min"] == 20
    assert _ledger(tmp_path)[1]["cost_usd"] is None


# ---- Item 5: A7, partial actuals --------------------------------------------------


def test_a7_message_consumed_by_an_earlier_wake_marks_partial(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1, consumed_at="2026-12-17T01:00:00Z"))})
    _run(tmp_path, db)
    assert _row(db, "d.a")["actuals_partial"] is True


def test_a7_message_consumed_by_this_wakes_own_boot_is_not_partial(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1, consumed_at="2026-12-17T01:59:59Z"))})
    _run(tmp_path, db, boot={f"{M1}.md"})
    assert "actuals_partial" not in _row(db, "d.a")


def test_a7_partial_is_never_cleared(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1, consumed_at="2026-12-17T01:00:00Z"))})
    _run(tmp_path, db, wake_id="w1")
    _run(tmp_path, db, wake_id="w2", boot={M1})
    assert _row(db, "d.a")["actuals_partial"] is True


# ---- Item 6: L9 against the reconciler and the planner attach ------------------


def _reconcile_setup(tmp_path: Path) -> Path:
    t = tmp_path / "tracks" / TRACK
    (t / "inbox" / ".consumed").mkdir(parents=True)
    (t / "inbox" / ".consumed" / f"{M1}.md").write_text("msg\n")
    _fup(t / "followup", M1)
    return tmp_path / "tracks"


def _check_both(row: dict) -> None:
    assert row["actual_wakes"] == 1 and len(row["wakes"]) == 1
    assert row["actual_cost_usd"] == pytest.approx(1.2)
    assert row["lifecycle_status"] == "in-progress"
    assert row["started_at"] is not None


def test_l9_attribution_then_reconciler_loses_nothing(tmp_path):
    from agent.runtime.benchmark.bmk2_reconcile import reconcile_track

    tracks = _reconcile_setup(tmp_path)
    db = _db(tmp_path, {"d.a": _extras(_link(M1), lifecycle_status="declared")})
    _run(tmp_path, db)
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    _check_both(_row(db, "d.a"))


def test_l9_reconciler_then_attribution_loses_nothing(tmp_path):
    from agent.runtime.benchmark.bmk2_reconcile import reconcile_track

    tracks = _reconcile_setup(tmp_path)
    db = _db(tmp_path, {"d.a": _extras(_link(M1), lifecycle_status="declared")})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    _run(tmp_path, db)
    _check_both(_row(db, "d.a"))


def _attach(stale: dict):
    from agent.runtime.benchmark.bmk2_lifecycle import apply_correction, record_inbox_linkage
    from agent.runtime.benchmark.bmk9_planning_pass import AttachedDeliverable

    updated = record_inbox_linkage(
        apply_correction(dict(stale)), msg_path=f"/x/tracks/{TRACK}/inbox/{M3}.md",
        linked_at="2026-12-17T02:05:00Z", msg_at="2026-12-17T01-30-00Z", is_correction=True,
    )
    return AttachedDeliverable("d.a", updated, planning_cost_delta=0.25)


def _check_attach(row: dict) -> None:
    assert row["actual_wakes"] == 1 and row["actual_cost_usd"] == pytest.approx(1.2)
    assert [m["msg_path"].rsplit("/", 1)[1] for m in row["inbox_messages"]] == [f"{M1}.md", f"{M3}.md"]
    assert row["planning_cost_usd"] == pytest.approx(1.25)
    assert row["lifecycle_status"] == "in-progress"


def test_l9_attach_computed_then_attribution_then_attach_written_loses_nothing(tmp_path):
    from agent.runtime.dispatch import _update_attached_records

    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    stale = _extras(_link(M1), planning_cost_usd=1.0)
    db = _db(tmp_path, {"d.a": stale})
    attach = _attach(stale)
    _run(tmp_path, db)
    _update_attached_records(db, [attach])
    _check_attach(_row(db, "d.a"))


def test_l9_attach_written_then_attribution_loses_nothing(tmp_path):
    from agent.runtime.dispatch import _update_attached_records

    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    stale = _extras(_link(M1), planning_cost_usd=1.0)
    db = _db(tmp_path, {"d.a": stale})
    _update_attached_records(db, [_attach(stale)])
    _run(tmp_path, db)
    _check_attach(_row(db, "d.a"))


# ---- Item 7: never raises --------------------------------------------------------


def test_exception_inside_wake_end_step_does_not_propagate(tmp_path, monkeypatch):
    def boom(**kw):
        raise RuntimeError("boom")

    monkeypatch.setattr(att, "attribute_wake", boom)
    assert attribute_wake_safely(track=TRACK, wake_id="w1") is None


def test_deliverable_write_failure_still_writes_the_ledger_line(tmp_path, monkeypatch):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})

    def boom(*a, **kw):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(att, "write_deliverable_entries", boom)
    line = _run(tmp_path, db)
    assert line["error"] == "deliverable-write-failed"
    assert len(_ledger(tmp_path)) == 1


def test_ledger_failure_writes_no_row(tmp_path, monkeypatch):
    """Unit C, C2: the ledger line comes before the row, so a wake whose
    line cannot be appended changes no deliverable row."""
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    before = _row(db, "d.a")

    def boom(*a, **kw):
        raise OSError("disk full")

    monkeypatch.setattr(att, "append_ledger_line", boom)
    line = _run(tmp_path, db)
    assert _row(db, "d.a") == before
    assert line["error"] == "deliverable-write-failed"


# ---- Item 8: rollup leaves attributed deliverables alone ------------------------


def test_rollup_returns_deliverable_with_wakes_list_unchanged():
    from agent.runtime.benchmark.bmk5_aggregator import rollup_deliverable_from_tasks

    extras = {"wakes": [{"wake_id": "w1", "cost_usd": 2.0}], "actual_cost_usd": 2.0,
              "actual_turns": 7, "actual_wall_clock_min": 3.0, "actual_wakes": 1}
    tasks = [{"verified_done": True, "actual_cost_usd": 9.0, "actual_turns": 99}]
    assert rollup_deliverable_from_tasks(extras, tasks) == extras


# ---- A8: the report files a wake wrote ------------------------------------------

REPORTS_REL = f"agent/runtime/tracks/{TRACK}/reports"


def _report(root: Path, name: str, *, track: str = TRACK, mtime: float | None = None) -> Path:
    d = root / "agent" / "runtime" / "tracks" / track / "reports"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text("# report\n")
    if mtime is not None:
        os.utime(p, (mtime, mtime))
    return p


def _call(name: str, **inp) -> dict:
    """A tool call as the SDK transcript stores it: name and input, no type."""
    return {"id": f"toolu_{name}_{len(json.dumps(inp))}", "name": name, "input": inp}


def _transcript(root: Path, *blocks: dict, wake: str = "w1") -> Path:
    d = root / "wakes" / wake
    d.mkdir(parents=True, exist_ok=True)
    p = d / "transcript.jsonl"
    lines = [{"type": "SystemMessage", "data": {"subtype": "init", "data": {"cwd": str(root)}}}]
    for b in blocks:
        lines.append({"type": "AssistantMessage",
                      "data": {"content": [{"text": "working"}, b], "model": "m"}})
        lines.append({"type": "UserMessage",
                      "data": {"content": [{"tool_use_id": b.get("id"), "content": "ok"}]}})
    p.write_text("".join(json.dumps(x) + "\n" for x in lines))
    return p


def _reports(root: Path, tx: Path | None) -> list[str] | None:
    return att.reports_from_transcript(tx, TRACK, root)


def test_a8_one_report(tmp_path):
    r = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a.md")
    tx = _transcript(tmp_path, _call("Write", file_path=str(r), content="# report"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{r.name}"]


def test_a8_two_reports_in_first_write_order_each_once(tmp_path):
    a = _report(tmp_path, "2026-12-17T02-05-00Z-wake-n1-b-first.md")
    b = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a-second.md")
    tx = _transcript(
        tmp_path,
        _call("Write", file_path=str(a), content="x"),
        _call("Write", file_path=str(b), content="y"),
        _call("Edit", file_path=str(a), old_string="x", new_string="z"),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{a.name}", f"{REPORTS_REL}/{b.name}"]


def test_a8_no_report_gives_an_empty_list(tmp_path):
    other = tmp_path / "agent" / "lib" / "x.py"
    tx = _transcript(tmp_path, _call("Write", file_path=str(other), content="x"),
                     _call("Bash", command="ls"))
    assert _reports(tmp_path, tx) == []


def test_a8_report_written_by_an_edit(tmp_path):
    r = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a.md")
    tx = _transcript(tmp_path, _call("Edit", file_path=str(r), old_string="a", new_string="b"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{r.name}"]


def test_a8_siblings_report_in_the_same_minute_is_not_attributed(tmp_path):
    mine = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-mine.md", mtime=START_EPOCH + 540)
    sib = _report(tmp_path, "2026-12-17T02-09-10Z-wake-n2-sibling.md", mtime=START_EPOCH + 550)
    # This wake wrote its own report, and read and listed the sibling's.
    tx = _transcript(
        tmp_path,
        _call("Read", file_path=str(sib)),
        _call("Bash", command=f"cat {sib}"),
        _call("Write", file_path=str(mine), content=f"see {sib}"),
    )
    # The sibling's wake wrote the other one, in its own transcript.
    sib_tx = _transcript(tmp_path, _call("Write", file_path=str(sib), content="x"), wake="w2")
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{mine.name}"]
    assert _reports(tmp_path, sib_tx) == [f"{REPORTS_REL}/{sib.name}"]


def test_a8_relative_path_is_read_against_the_root(tmp_path):
    r = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a.md")
    tx = _transcript(tmp_path, _call("Write", file_path=f"{REPORTS_REL}/{r.name}", content="x"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{r.name}"]


def test_a8_only_md_files_directly_in_the_tracks_own_reports_dir_count(tmp_path):
    name = "2026-12-17T02-09-00Z-wake-n1-a.md"
    other_track = _report(tmp_path, name, track="other")
    sub = _report(tmp_path, name).parent / "evidence" / name
    sub.parent.mkdir()
    sub.write_text("x")
    not_md = _report(tmp_path, "notes.txt")
    # The same relative path in a worktree is not the project's report.
    worktree = _report(tmp_path / "worktrees" / "wt", name)
    tx = _transcript(tmp_path, *[_call("Write", file_path=str(p), content="x")
                                 for p in (other_track, sub, not_md, worktree)])
    (tmp_path / "agent" / "runtime" / "tracks" / TRACK / "reports" / name).unlink()
    assert _reports(tmp_path, tx) == []


def test_a8_refused_write_leaves_no_link(tmp_path):
    missing = tmp_path / "agent" / "runtime" / "tracks" / TRACK / "reports" / "never-written.md"
    tx = _transcript(tmp_path, _call("Write", file_path=str(missing), content="x"))
    assert _reports(tmp_path, tx) == []


def test_a8_missing_transcript_is_not_known(tmp_path):
    assert _reports(tmp_path, tmp_path / "wakes" / "gone" / "transcript.jsonl") is None
    assert _reports(tmp_path, None) is None


def test_a8_line_that_is_not_json_is_skipped(tmp_path):
    r = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a.md")
    tx = _transcript(tmp_path, _call("Write", file_path=str(r), content="x"))
    tx.write_text('{"type": "AssistantMessage", "data": "reports/ cut off\n' + tx.read_text())
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{r.name}"]


# --- A8: reports written through a shell command -------------------------
# The command shapes are the ones found in real transcripts on 2026-12-17
# (quietwake-worker, postcards, arena-ui-worker, reflect-worker).

NAME = "2026-12-17T12-36-00Z-wake-deploy-postcard-19.md"
HEREDOC = "<<'EOF'\n# Wake report\n\nDone.\nEOF"


def test_a8_report_written_by_a_heredoc_redirect_from_the_track_folder(tmp_path):
    _report(tmp_path, NAME)
    tx = _transcript(tmp_path, _call(
        "Bash", command=f"mv followup/x.md followup/.completed/ && cat > reports/{NAME} {HEREDOC}"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{NAME}"]


def test_a8_report_written_by_a_redirect_with_a_path_that_climbs(tmp_path):
    _report(tmp_path, NAME)
    tx = _transcript(tmp_path, _call("Bash", command=f"cat > ../../../reports/{NAME} {HEREDOC}"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{NAME}"]


def test_a8_report_written_by_a_redirect_with_the_project_path_or_an_absolute_one(tmp_path):
    a = _report(tmp_path, NAME)
    b = _report(tmp_path, "2026-12-17T12-40-00Z-wake-second.md")
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"cat > {REPORTS_REL}/{a.name} {HEREDOC}"),
        _call("Bash", command=f"printf 'x' >> '{b}'"),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{a.name}", f"{REPORTS_REL}/{b.name}"]


def test_a8_report_written_through_a_shell_variable(tmp_path):
    _report(tmp_path, NAME)
    cmd = (f"cd {tmp_path}; r={REPORTS_REL}/{NAME}\ncat > \"$r\" {HEREDOC}\n"
           "printf '%s\\n' \"$r\" >> .scry/runtime/heartbeat.log; tail -1 .scry/runtime/heartbeat.log")
    tx = _transcript(tmp_path, _call("Bash", command=cmd))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{NAME}"]


def test_a8_report_written_by_tee_or_copied_in(tmp_path):
    a = _report(tmp_path, NAME)
    b = _report(tmp_path, "2026-12-17T12-40-00Z-wake-second.md")
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"echo '# r' | tee -a reports/{a.name} >/dev/null"),
        _call("Bash", command=f"cp /tmp/draft.md {REPORTS_REL}/{b.name}"),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{a.name}", f"{REPORTS_REL}/{b.name}"]


def test_a8_report_renamed_after_it_was_written_is_linked_under_its_new_name(tmp_path):
    old = "2026-12-17T11-20-00Z-wake-n2-opinion.md"
    new = "2026-12-17T11-14-00Z-wake-n2-opinion.md"
    _report(tmp_path, new)  # only the new name exists at wake end
    tx = _transcript(
        tmp_path,
        _call("Write", file_path=f"{REPORTS_REL}/{old}", content="x"),
        _call("Bash", command=f"cd agent/runtime/tracks/{TRACK} && git mv -k reports/{old} "
                              f"reports/{new} 2>/dev/null || mv reports/{old} reports/{new}"),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{new}"]


def test_a8_report_renamed_with_the_folder_in_a_shell_variable(tmp_path):
    # The form wake 2026-12-17T18-27-10Z_reflect-worker_n000 used: its
    # report was on three deliverables and linked to none.
    old = "2026-12-17T19-40-00Z-wake-n0-rule-tests.md"
    new = "2026-12-17T19-37-00Z-wake-n0-rule-tests.md"
    _report(tmp_path, new)
    cmd = (f"cd {tmp_path}; R={REPORTS_REL}; mv \"$R/{old}\" \"$R/{new}\"; "
           "python3 - <<'EOF'\nprint('x')\nEOF")
    tx = _transcript(
        tmp_path,
        _call("Write", file_path=f"{REPORTS_REL}/{old}", content="x"),
        _call("Bash", command=cmd),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{new}"]


def test_a8_report_renamed_to_a_name_that_holds_a_command_result(tmp_path):
    # The form wake 2026-12-17T13-38-14Z_reflect-worker_n009 used: the
    # new name starts with the clock time the command read.
    old = "2026-12-17T14-00-00Z-wake-n9-record-commit-gone-path-v0-10-173.md"
    new = "2026-12-17T14-00-06Z-wake-n9-record-commit-gone-path-v0-10-173.md"
    _report(tmp_path, new)
    _report(tmp_path, "2026-12-17T13-25-00Z-wake-n3-track-card.md")  # a sibling's
    cmd = ("NOW=$(date -u +%Y-%m-%dT%H-%M-%SZ) && "
           f"R={REPORTS_REL} && mv \"$R/{old}\" "
           "\"$R/${NOW}-wake-n9-record-commit-gone-path-v0-10-173.md\" && echo $NOW")
    tx = _transcript(
        tmp_path,
        _call("Write", file_path=f"{REPORTS_REL}/{old}", content="x"),
        _call("Bash", command=cmd),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{new}"]


def test_a8_report_written_by_a_redirect_with_a_variable_inside_the_path(tmp_path):
    _report(tmp_path, NAME)
    cmd = f"d={REPORTS_REL}\nts=`date -u +%FT%H-%M-%SZ`\ncat > $d/$ts-wake-deploy-postcard-19.md {HEREDOC}"
    tx = _transcript(tmp_path, _call("Bash", command=cmd))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{NAME}"]


def test_a8_a_name_with_an_unknown_part_links_only_when_one_file_fits(tmp_path):
    _report(tmp_path, "2026-12-17T14-00-06Z-wake-n9-two-of-a-kind.md")
    _report(tmp_path, "2026-12-17T15-10-00Z-wake-n9-two-of-a-kind.md")
    _report(tmp_path, NAME)
    tx = _transcript(
        tmp_path,
        # Two files fit: which one the command wrote is not known.
        _call("Bash", command=f"N=$(date -u +%FT%TZ); R={REPORTS_REL}; "
                              "mv /tmp/r.md \"$R/$N-wake-n9-two-of-a-kind.md\""),
        # Too little of the name is spelled: every report would fit.
        _call("Bash", command=f"R={REPORTS_REL}; F=$(ls $R | tail -1); cp /tmp/r.md \"$R/$F.md\""),
        # A variable the command never set is as unknown as a command's
        # result, and here too little is spelled beside it.
        _call("Bash", command=f"mv /tmp/r.md \"{REPORTS_REL}/$UNSET-19.md\""),
    )
    assert _reports(tmp_path, tx) == []


def test_a8_a_folder_that_is_not_spelled_is_not_linked(tmp_path):
    _report(tmp_path, NAME)
    _report(tmp_path, NAME, track="architect")
    tx = _transcript(
        tmp_path,
        # The folder comes from a command, so it is not known.
        _call("Bash", command=f"D=$(pwd); mv /tmp/r.md \"$D/{NAME}\""),
        # The variable names another track's reports folder.
        _call("Bash", command="R=agent/runtime/tracks/architect/reports; "
                              f"mv /tmp/r.md \"$R/{NAME}\""),
    )
    assert _reports(tmp_path, tx) == []


def test_a8_report_written_by_a_bare_name_inside_the_reports_folder(tmp_path):
    _report(tmp_path, NAME)
    _report(tmp_path, "notes.md")
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"cd reports && cat > {NAME} {HEREDOC}"),
        _call("Bash", command="echo x > notes.md"),  # a bare name with no timestamp is not matched
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{NAME}"]


def test_a8_shell_commands_that_only_read_a_report_do_not_link_it(tmp_path):
    sib = _report(tmp_path, "2026-12-17T12-36-10Z-wake-n2-sibling.md")
    rel = f"{REPORTS_REL}/{sib.name}"
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"cat {rel}; sed -n 1,5p reports/{sib.name}"),
        _call("Bash", command=f"grep -n open {rel} > /tmp/out.txt 2>/dev/null"),
        _call("Bash", command=f"git add {rel} && git commit -m report -- {rel}"),
        _call("Bash", command=f"ls {rel} 2>/dev/null | wc -l; F={rel}; wc -l \"$F\""),
        _call("Bash", command=f"cp {rel} /tmp/copy.md; mv /tmp/a.txt /tmp/b.txt"),
    )
    assert _reports(tmp_path, tx) == []


def test_a8_a_report_quoted_in_a_heredoc_body_is_not_linked(tmp_path):
    mine = _report(tmp_path, NAME)
    sib = _report(tmp_path, "2026-12-17T12-36-10Z-wake-n2-sibling.md")
    body = f"<<EOF\n# Mine\n\n> reports/{sib.name}\n\nsee > {REPORTS_REL}/{sib.name}\nEOF"
    tx = _transcript(tmp_path, _call("Bash", command=f"cat > reports/{mine.name} {body}"))
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{mine.name}"]


def test_a8_a_redirect_into_another_tracks_reports_folder_is_not_linked(tmp_path):
    _report(tmp_path, NAME)  # the same name exists in this track's folder
    _report(tmp_path, NAME, track="other")
    worktree = tmp_path / "worktrees" / "wt"
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"cat > agent/runtime/tracks/other/reports/{NAME} {HEREDOC}"),
        _call("Bash", command=f"cat > {tmp_path}/agent/runtime/tracks/other/reports/{NAME} {HEREDOC}"),
        _call("Bash", command=f"cat > {worktree}/{REPORTS_REL}/{NAME} {HEREDOC}"),
        _call("Bash", command=f"cat > docs/{NAME} {HEREDOC}"),
    )
    assert _reports(tmp_path, tx) == []


def test_a8_a_redirect_that_left_no_file_gives_no_link(tmp_path):
    tx = _transcript(tmp_path, _call("Bash", command=f"cat > reports/{NAME} {HEREDOC}"))
    assert _reports(tmp_path, tx) == []


def test_a8_shell_and_write_reports_keep_first_write_order(tmp_path):
    a = _report(tmp_path, NAME)
    b = _report(tmp_path, "2026-12-17T12-40-00Z-wake-second.md")
    tx = _transcript(
        tmp_path,
        _call("Bash", command=f"cat > reports/{a.name} {HEREDOC}"),
        _call("Write", file_path=str(b), content="x"),
        _call("Bash", command=f"printf 'more' >> reports/{a.name}"),
    )
    assert _reports(tmp_path, tx) == [f"{REPORTS_REL}/{a.name}", f"{REPORTS_REL}/{b.name}"]


def _run_a8(tmp_path: Path, db: Path, tx: Path | None, **kw) -> dict:
    inst = tmp_path / "tracks" / TRACK
    return attribute_wake(
        track=TRACK, instance=0, wake_id=kw.get("wake_id", "w1"), model="m", cost_usd=1.2,
        turns=30, started_epoch=START_EPOCH, ended_epoch=END_EPOCH, reflect_commit="abc123",
        start_snapshot=None, own_boot_stems=set(), instance_dir=inst, track_dir=inst,
        db_path=db, transcript_path=tx, project_root=tmp_path if tx is not None else None,
    )


def test_a8_wake_end_writes_reports_on_every_entry_and_on_the_ledger_line(tmp_path):
    fdir = tmp_path / "tracks" / TRACK / "followup"
    _fup(fdir, M1)
    _fup(fdir, M2)
    db = _db(tmp_path, {"d.a": _extras(_link(M1)), "d.b": _extras(_link(M2))})
    r = _report(tmp_path, "2026-12-17T02-09-00Z-wake-n1-a.md")
    tx = _transcript(tmp_path, _call("Write", file_path=str(r), content="x"))
    line = _run_a8(tmp_path, db, tx)
    want = [f"{REPORTS_REL}/{r.name}"]
    assert line["reports"] == want and _ledger(tmp_path)[0]["reports"] == want
    # The list is the wake's, not split by share: both deliverables get all of it.
    assert _row(db, "d.a")["wakes"][0]["reports"] == want
    assert _row(db, "d.b")["wakes"][0]["reports"] == want
    assert _row(db, "d.a")["wakes"][0]["share"] == pytest.approx(0.5)


def test_a8_wake_that_wrote_no_report_records_an_empty_list(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    line = _run_a8(tmp_path, db, _transcript(tmp_path, _call("Bash", command="ls")))
    assert line["reports"] == [] and _row(db, "d.a")["wakes"][0]["reports"] == []


def test_a8_without_a_transcript_reports_is_null_and_costs_are_still_written(tmp_path):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})
    line = _run_a8(tmp_path, db, None)
    row = _row(db, "d.a")
    assert line["reports"] is None and row["wakes"][0]["reports"] is None
    assert row["actual_cost_usd"] == pytest.approx(1.2)


def test_a8_reader_failure_does_not_stop_attribution(tmp_path, monkeypatch):
    _fup(tmp_path / "tracks" / TRACK / "followup", M1)
    db = _db(tmp_path, {"d.a": _extras(_link(M1))})

    def boom(*a, **kw):
        raise RuntimeError("boom")

    monkeypatch.setattr(att, "reports_from_transcript", boom)
    line = _run_a8(tmp_path, db, _transcript(tmp_path))
    assert line["reports"] is None and "error" not in line
    assert _row(db, "d.a")["actual_wakes"] == 1 and len(_ledger(tmp_path)) == 1


def test_a8_wake_end_passes_the_transcript_and_the_project_root(monkeypatch):
    import inspect

    from agent.runtime import wake

    got: dict = {}
    monkeypatch.setattr(att, "attribute_wake_safely", lambda **kw: got.update(kw))
    wake._attribute_wake_cost(wake_id="w1", transcript_path=Path("/x/transcript.jsonl"))
    assert got["transcript_path"] == Path("/x/transcript.jsonl")
    assert got["project_root"] == Path(wake.PROJECT_ROOT)
    # The one caller hands over the path of the transcript it wrote.
    assert "transcript_path=transcript_path," in inspect.getsource(wake._run_wake)
