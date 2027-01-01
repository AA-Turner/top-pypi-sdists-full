# @scry.bind impl.bmk2-reconcile-tests~c39a1517 design.benchmark-lifecycle-loop~4ff27575#Rules
"""Tests for the benchmark lifecycle reconciler (bmk2_reconcile).

Rules L1 to L9 of design.benchmark-lifecycle-loop~4ff27575.

Run:
    uv run pytest agent/runtime/benchmark/test_bmk2_reconcile.py -q
"""
from __future__ import annotations

import calendar
import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

from agent.runtime.benchmark import bmk2_reconcile as rec
from agent.runtime.benchmark.bmk2_reconcile import (
    FollowupFact,
    TrackFacts,
    derive_lifecycle,
    reconcile_track,
)

M1 = "2026-12-17T00-08-51Z-do-the-thing"
M2 = "2026-12-17T01-00-00Z-also-fix-this"
TRACK = "worker"
CHECKED = "## Acceptance\n- [x] one\n- [x] two\n"
UNCHECKED = "## Acceptance\n- [x] one\n- [ ] two\n"


def _extras(*stems: str, **kw) -> dict:
    d = {
        "owning_track": TRACK,
        "lifecycle_status": "declared",
        "verified_done": False,
        "reopen_count": 0,
        "rework_count": 0,
        "inbox_messages": [
            {"msg_path": f"/x/tracks/{TRACK}/inbox/{s}.md", "linked_at": "2026-12-17T00:09:00Z",
             "msg_at": s[:20], "is_correction": i > 0}
            for i, s in enumerate(stems)
        ],
    }
    d.update(kw)
    return d


def _boot(stem: str, state: str, *, closed_at=None, accept: tuple[int, int] = (0, 0)) -> FollowupFact:
    return FollowupFact(
        name=f"2026-12-17T00-10-12Z-{stem}.md", state=state, source_stem=stem,
        consumed_at="2026-12-17T00-10-12Z", closed_at=closed_at,
        mtime="2026-12-17T02:00:00Z",
        acceptance_items=accept[0], acceptance_unchecked=accept[1],
    )


# ---- Item 1: the pure function, one test per case --------------------------


def test_waiting_message_gives_declared():
    d = derive_lifecycle(_extras(M1), TrackFacts(waiting={M1}))
    assert d.lifecycle_status == "declared"
    assert d.started_at is None


def test_consumed_with_open_followup_gives_in_progress():
    facts = TrackFacts(consumed={M1: None}, followups=[_boot(M1, "open")])
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "in-progress"
    assert d.started_at == "2026-12-17T00:10:12Z"
    assert d.message_consumed_at == {M1: "2026-12-17T00:10:12Z"}


def test_consumed_with_blocked_followup_gives_in_progress():
    facts = TrackFacts(consumed={M1: None}, followups=[_boot(M1, "blocked")])
    assert derive_lifecycle(_extras(M1), facts).lifecycle_status == "in-progress"


def test_completed_followup_fully_checked_gives_accepted_verified():
    facts = TrackFacts(consumed={M1: None}, followups=[
        _boot(M1, "completed", closed_at="2026-12-17T01:30:00Z", accept=(2, 0))])
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "accepted"
    assert d.verified_done is True
    assert d.closed_at == "2026-12-17T01:30:00Z"
    assert d.closed_at_source == "stamp"


def test_completed_followup_no_acceptance_gives_accepted_unverified():
    facts = TrackFacts(consumed={M1: None}, followups=[_boot(M1, "completed")])
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "accepted"
    assert d.verified_done is False
    # No stamp: the file's mtime, recorded as such (L5).
    assert d.closed_at == "2026-12-17T02:00:00Z"
    assert d.closed_at_source == "mtime"


def test_completed_followup_unchecked_item_gives_accepted_unverified():
    facts = TrackFacts(consumed={M1: None}, followups=[
        _boot(M1, "completed", closed_at="2026-12-17T01:30:00Z", accept=(2, 1))])
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "accepted"
    assert d.verified_done is False


def test_accepted_with_new_waiting_message_gives_in_progress():
    facts = TrackFacts(
        waiting={M2}, consumed={M1: None},
        followups=[_boot(M1, "completed", closed_at="2026-12-17T01:30:00Z", accept=(1, 0))],
    )
    extras = _extras(M1, M2, lifecycle_status="in-progress", rework_count=1)
    d = derive_lifecycle(extras, facts)
    assert d.lifecycle_status == "in-progress"
    assert d.closed_at is None and d.verified_done is False


def test_self_filed_followup_naming_stem_keeps_in_progress():
    self_filed = FollowupFact(
        name="2026-12-17T03-00-00Z-continue-work.md", state="open", source_stem=None,
        text=f"Continues {M1}; worktree still open.",
    )
    facts = TrackFacts(consumed={M1: "2026-12-17T00:10:30Z"}, followups=[
        _boot(M1, "completed", accept=(1, 0)), self_filed])
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "in-progress"


def test_consumed_with_no_followup_gives_in_progress_and_counts_no_followup(tmp_path):
    facts = TrackFacts(consumed={M1: "2026-12-17T00:10:30Z"})
    d = derive_lifecycle(_extras(M1), facts)
    assert d.lifecycle_status == "in-progress"
    assert d.no_followup is True
    assert d.started_at == "2026-12-17T00:10:30Z" and d.started_at_source == "mtime"
    db = _db(tmp_path, {"deliverable.a~1": _extras(M1)})
    r = reconcile_track(TRACK, tracks_root=tmp_path, db_path=db, facts=facts)
    assert r.no_followup == 1
    assert r.by_status == {"in-progress": 1}


# ---- Helpers for DB-backed tests --------------------------------------------


def _seed(db: Path) -> None:
    """Into the tracks directory the test hands the reconciler."""
    nested = db.parent / "tracks"
    seed_ledgers(db, nested if nested.is_dir() else db.parent)


def _db(tmp_path: Path, rows: dict[str, dict], tasks: dict[str, dict] | None = None) -> Path:
    db = tmp_path / "project.db"
    with sqlite3.connect(db) as c:
        c.execute(
            "CREATE TABLE IF NOT EXISTS scry__doc (id TEXT PRIMARY KEY, kind TEXT, summary TEXT, "
            "status TEXT, weight REAL, extras TEXT, created_at TEXT, updated_at TEXT)"
        )
        for i, e in rows.items():
            c.execute("INSERT INTO scry__doc (id, kind, extras) VALUES (?, 'deliverable', ?)",
                      (i, json.dumps(e)))
        for i, e in (tasks or {}).items():
            c.execute("INSERT INTO scry__doc (id, kind, extras) VALUES (?, 'task', ?)",
                      (i, json.dumps(e)))
    _seed(db)
    return db


def _row(db: Path, doc_id: str) -> dict:
    mirror_rows(db)
    with sqlite3.connect(db) as c:
        return json.loads(c.execute("SELECT extras FROM scry__doc WHERE id=?", (doc_id,)).fetchone()[0])


def _track_files(tmp_path: Path, *, consumed=(), waiting=(), followups=()) -> Path:
    """Lay out tracks/<TRACK>/ with consumed and waiting messages and followups."""
    t = tmp_path / "tracks" / TRACK
    (t / "inbox" / ".consumed").mkdir(parents=True)
    for s in consumed:
        (t / "inbox" / ".consumed" / f"{s}.md").write_text("msg\n")
    for s in waiting:
        (t / "inbox" / f"{s}.md").write_text("msg\n")
    for sub, stem, body in followups:
        d = t / "followup" / sub if sub else t / "followup"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"2026-12-17T00-10-12Z-{stem}.md").write_text(
            f"---\nconsumed_at: 2026-12-17T00-10-12Z\nmsg_id: {stem}\n---\n\n{body}"
        )
    return tmp_path / "tracks"


# ---- Item 2: idempotence ------------------------------------------------------


def test_reconcile_twice_changes_nothing_the_second_time(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1, M2], followups=[
        (".completed", M1, CHECKED), ("", M2, "work\n")])
    db = _db(tmp_path, {"deliverable.a~1": _extras(M1), "deliverable.b~2": _extras(M2)},
             tasks={"task.t~1": {"deliverable_id": "deliverable.a~1",
                                 "task_lifecycle_status": "declared"}})
    first = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert first.changed == 2 and first.tasks_closed == 1
    snapshot = (_row(db, "deliverable.a~1"), _row(db, "deliverable.b~2"), _row(db, "task.t~1"))
    second = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert second.changed == 0 and second.tasks_closed == 0
    assert snapshot == (_row(db, "deliverable.a~1"), _row(db, "deliverable.b~2"), _row(db, "task.t~1"))


# ---- Item 3: L9, planner attach and reconciler write in both orders ----------


def _planner_attach(stale: dict):
    """What the planning pass computes from a row it read earlier."""
    from agent.runtime.benchmark.bmk2_lifecycle import apply_correction, record_inbox_linkage
    from agent.runtime.benchmark.bmk9_planning_pass import AttachedDeliverable

    updated = record_inbox_linkage(
        apply_correction(dict(stale)), msg_path=f"/x/tracks/{TRACK}/inbox/{M2}.md",
        linked_at="2026-12-17T01:00:05Z", msg_at="2026-12-17T01-00-00Z", is_correction=True,
    )
    return AttachedDeliverable("deliverable.a~1", updated, planning_cost_delta=0.25)


def test_l9_attach_computed_then_reconcile_then_attach_written_loses_nothing(tmp_path):
    from agent.runtime.dispatch import _update_attached_records

    tracks = _track_files(tmp_path, consumed=[M1], waiting=[M2],
                          followups=[(".completed", M1, CHECKED)])
    stale = _extras(M1, lifecycle_status="in-progress", planning_cost_usd=1.0)
    db = _db(tmp_path, {"deliverable.a~1": stale})
    attach = _planner_attach(stale)                    # planner reads (in-progress)
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)   # reconciler: accepted
    assert _row(db, "deliverable.a~1")["lifecycle_status"] == "accepted"
    _update_attached_records(db, [attach])             # planner writes
    row = _row(db, "deliverable.a~1")
    assert [m["msg_path"].rsplit("/", 1)[1] for m in row["inbox_messages"]] == [f"{M1}.md", f"{M2}.md"]
    assert row["inbox_messages"][0]["consumed_at"] == "2026-12-17T00:10:12Z"
    assert row["started_at"] == "2026-12-17T00:10:12Z"
    # The correction is judged against the state at write time: rework.
    assert row["rework_count"] == 1 and row["reopen_count"] == 0
    assert row["lifecycle_status"] == "in-progress"
    assert row["planning_cost_usd"] == pytest.approx(1.25)
    # Re-running either writer changes nothing further.
    _update_attached_records(db, [attach])
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    after = _row(db, "deliverable.a~1")
    assert after["rework_count"] == 1 and len(after["inbox_messages"]) == 2
    assert after["lifecycle_status"] == "in-progress"   # M2 is waiting (L2)


def test_l9_attach_written_then_reconcile_loses_nothing(tmp_path):
    from agent.runtime.dispatch import _update_attached_records

    tracks = _track_files(tmp_path, consumed=[M1], waiting=[M2],
                          followups=[("", M1, "work\n")])
    stale = _extras(M1, lifecycle_status="in-progress")
    db = _db(tmp_path, {"deliverable.a~1": stale})
    _update_attached_records(db, [_planner_attach(stale)])
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert len(row["inbox_messages"]) == 2
    assert row["reopen_count"] == 1 and row["rework_count"] == 0
    assert row["lifecycle_status"] == "in-progress"
    assert row["started_at"] == "2026-12-17T00:10:12Z"


# ---- Item 4: a failing reconciler never propagates from a run point ----------


def _boom(*a, **k):
    raise RuntimeError("reconciler exploded")


def test_reconciler_error_does_not_propagate_from_planning_pass(tmp_path, monkeypatch, capsys):
    from agent.runtime import dispatch

    monkeypatch.setattr(rec, "reconcile_track", _boom)
    track_dir = tmp_path / "agent" / "runtime" / "tracks" / TRACK
    (track_dir / "inbox").mkdir(parents=True)
    (track_dir / "inbox" / f"{M1}.md").write_text("---\nat: 2026-12-17T00-08-51Z\n---\nhi\n")
    db = tmp_path / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    _db(db.parent, {})
    calls = []
    monkeypatch.setattr(dispatch, "_is_planner_disabled", lambda root: False)
    monkeypatch.setattr(dispatch, "resolve_project_db", lambda root: db)
    monkeypatch.setattr("agent.lib.credentials.bootstrap_reflect_credentials", lambda: None)
    class _Nothing:
        was_skipped = True

    monkeypatch.setattr(
        dispatch, "_plan_one_holder",
        lambda *a, **k: calls.append("plan") or _Nothing(),
    )
    dispatch._planning_pass_hook(track_dir, TRACK, tmp_path, max_instances=1)
    assert calls == ["plan"]
    assert "reconciler exploded" in capsys.readouterr().err


@pytest.mark.parametrize("where", ["wake-start", "wake-end"])
def test_reconciler_error_does_not_propagate_from_wake(where, monkeypatch, capsys):
    from agent.runtime import wake

    monkeypatch.setattr(rec, "reconcile_track", _boom)
    wake._reconcile_lifecycle(where)
    assert "reconciler exploded" in capsys.readouterr().err
    monkeypatch.setattr(rec, "reconcile_track_safely", _boom)
    wake._reconcile_lifecycle(where)  # the outer guard holds too


def test_wake_calls_reconciler_at_start_and_end():
    import inspect

    from agent.runtime import wake

    src = inspect.getsource(wake._run_wake)
    sweep = src.index("_sweep_inbox_to_followup(wake_id=wake_id)")
    start = src.index('_reconcile_lifecycle("wake-start")')
    assert sweep < start < src.index("build_briefing_content(")
    assert src.index("S-BMK5 FR2") < src.index('_reconcile_lifecycle("wake-end")')


# ---- Item 5: L8, tasks close with their deliverable ---------------------------


def test_tasks_close_with_accepted_deliverable(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1], followups=[(".completed", M1, CHECKED)])
    stamped = tracks / TRACK / "followup" / ".completed" / f"2026-12-17T00-10-12Z-{M1}.md"
    stamped.write_text(stamped.read_text().replace("---\n\n", "closed_at: 2026-12-17T01:30:00Z\n---\n\n", 1))
    db = _db(tmp_path, {"deliverable.a~1": _extras(M1)}, tasks={
        "task.t~1": {"deliverable_id": "deliverable.a~1", "task_lifecycle_status": "declared",
                     "actual_cost_usd": 0.5},
        "task.t~2": {"deliverable_id": "deliverable.a~1", "task_lifecycle_status": "done",
                     "closed_at": "2026-12-17T00:50:00Z"},
        "task.other~3": {"deliverable_id": "deliverable.z~9", "task_lifecycle_status": "declared"},
    })
    r = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert r.tasks_closed == 1
    t1 = _row(db, "task.t~1")
    assert t1["task_lifecycle_status"] == "done"
    assert t1["closed_at"] == "2026-12-17T01:30:00Z" == _row(db, "deliverable.a~1")["closed_at"]
    assert t1["close_kind"] == "with-deliverable" and t1["actual_cost_usd"] == 0.5
    assert _row(db, "task.t~2")["closed_at"] == "2026-12-17T00:50:00Z"  # already closed: untouched
    assert _row(db, "task.other~3")["task_lifecycle_status"] == "declared"


# ---- Supporting: stamp, acceptance parsing, backfill flag ---------------------


def test_close_followup_stamps_closed_at(tmp_path):
    from agent.cli.ops.followup import close_followup

    fdir = tmp_path / TRACK / "followup"
    fdir.mkdir(parents=True)
    (fdir / "f.md").write_text("---\nmsg_id: x\n---\n\n## Acceptance\n- [x] done\n")
    out = close_followup("f.md", track=TRACK, instance=0, tracks_dir=tmp_path)
    assert out["ok"] and out["moved"]
    text = (fdir / ".completed" / "f.md").read_text()
    assert text.startswith("---\nmsg_id: x\nclosed_at: ")
    assert rec.normalize_ts(rec._first_frontmatter(text)["closed_at"])


def test_parse_acceptance_ignores_directive_numbered_list():
    text = ("## Acceptance\n1. tests pass\n2. released\n\n## Progress\nx\n\n"
            "## Acceptance\n- [x] tests\n- [ ] released\n")
    assert rec.parse_acceptance(text) == (2, 1)
    assert rec.parse_acceptance("## Acceptance\n1. only prose\n") == (0, 0)


def test_backfill_marks_changed_records(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1], followups=[("", M1, "w\n")])
    db = _db(tmp_path, {"deliverable.a~1": _extras(M1),
                        "deliverable.seed~2": {"owning_track": TRACK,
                                               "inbox_messages": [{"path": "old"}]}})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db, backfill=True)
    assert _row(db, "deliverable.a~1")["backfilled"] is True
    assert "lifecycle_status" not in _row(db, "deliverable.seed~2")  # no msg_path link: untouched


def test_cli_reconcile_runs(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from agent.cli.main import app

    seen = {}
    monkeypatch.setattr(rec, "reconcile_many",
                        lambda root, track=None, backfill=False: seen.update(
                            root=root, track=track, backfill=backfill) or [])
    out = CliRunner().invoke(app, ["benchmark", "reconcile", "--all", "--backfill"])
    assert out.exit_code == 0, out.output
    assert seen["track"] is None and seen["backfill"] is True and seen["root"]
    assert CliRunner().invoke(app, ["benchmark", "reconcile"]).exit_code == 2


# ---- L11 foreign links and L13 counter take-back ------------------------------

from agent.runtime.benchmark.bmk2_lifecycle import compute_correction_count  # noqa: E402
from tests.records_seed import seed_ledgers, mirror_rows

FOREIGN = "2026-12-17T00-20-00Z-readback-to-architect"


def _with_foreign(extras: dict, *, linked_at: str, is_correction: bool = True) -> dict:
    extras["inbox_messages"].append({
        "msg_path": f"/x/tracks/architect/.instances/2/inbox/{FOREIGN}.md",
        "linked_at": linked_at, "msg_at": FOREIGN[:20], "is_correction": is_correction,
    })
    return extras


def test_l11_foreign_waiting_link_is_ignored_and_marked(tmp_path):
    # Item 10: consumed message with completed followup, plus a linked
    # message still waiting under another track -> accepted, foreign.
    tracks = _track_files(tmp_path, consumed=[M1], followups=[(".completed", M1, CHECKED)])
    (tmp_path / "tracks" / "architect" / "inbox").mkdir(parents=True)
    (tmp_path / "tracks" / "architect" / "inbox" / f"{FOREIGN}.md").write_text("msg\n")
    ex = _with_foreign(_extras(M1), linked_at="2026-12-17T00:12:00Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["lifecycle_status"] == "accepted"
    assert row["inbox_messages"][1]["foreign"] is True
    assert row["inbox_messages"][1]["is_correction"] is True
    assert len(row["inbox_messages"]) == 2
    assert res.foreign_links == 1 and res.foreign_ids == ["deliverable.a~1"]


def test_l11_correction_count_leaves_out_foreign_entries(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1], followups=[(".completed", M1, CHECKED)])
    db = _db(tmp_path, {"deliverable.a~1": _with_foreign(
        _extras(M1), linked_at="2026-12-17T00:12:00Z")})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert compute_correction_count(_row(db, "deliverable.a~1")["inbox_messages"]) == 0


def test_l11_link_under_own_track_found_nowhere_is_not_foreign():
    ex = _extras(M1)  # msg_path under tracks/worker/, neither waiting nor consumed
    d = derive_lifecycle(ex, TrackFacts())
    assert d.foreign_stems == set()
    assert d.lifecycle_status == "declared"


def test_l13_in_progress_reopen_taken_back_once(tmp_path):
    # Item 11a: in-progress, reopen_count 1, foreign correction after started_at.
    tracks = _track_files(tmp_path, consumed=[M1], followups=[("", M1, "work\n")])
    ex = _with_foreign(_extras(M1, lifecycle_status="in-progress", reopen_count=1),
                       linked_at="2026-12-17T00:20:02Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    first = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["lifecycle_status"] == "in-progress"
    assert row["inbox_messages"][1]["foreign"] is True
    assert row["inbox_messages"][1]["undone"] == "reopen_count"
    assert row["reopen_count"] == 0 and row["rework_count"] == 0
    assert first.undone == 1
    second = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert second.changed == 0 and second.undone == 0
    assert _row(db, "deliverable.a~1") == row


def _close_by_mtime(tmp_path: Path, stem: str, iso: str) -> None:
    """Set the completed followup's mtime, the L5 close time when it has
    no closed_at stamp. Without this the close time is the moment the
    test runs, and the L13 result depends on the wall clock."""
    f = (tmp_path / "tracks" / TRACK / "followup" / ".completed"
         / f"2026-12-17T00-10-12Z-{stem}.md")
    epoch = calendar.timegm(time.strptime(iso, "%Y-%m-%dT%H:%M:%SZ"))
    os.utime(f, (epoch, epoch))


def test_l13_accepted_rework_taken_back_and_stays_accepted(tmp_path):
    # Item 11b: accepted (closed 02:00Z by mtime), foreign correction linked
    # after the close raised rework_count.
    tracks = _track_files(tmp_path, consumed=[M1], followups=[(".completed", M1, CHECKED)])
    _close_by_mtime(tmp_path, M1, "2026-12-17T02:00:00Z")
    ex = _with_foreign(_extras(M1, lifecycle_status="in-progress", rework_count=1),
                       linked_at="2026-12-17T03:00:00Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["lifecycle_status"] == "accepted"
    assert row["closed_at"] == "2026-12-17T02:00:00Z"
    assert row["closed_at_source"] == "mtime"
    assert row["inbox_messages"][1]["undone"] == "rework_count"
    assert row["rework_count"] == 0 and row["reopen_count"] == 0


def test_l13_accepted_link_before_close_takes_back_reopen(tmp_path):
    # The other side of the same rule: the correction was linked at 03:00Z
    # while the deliverable was in progress, and the close came at 04:00Z.
    # closed_at is after linked_at, so the attach raised reopen_count.
    tracks = _track_files(tmp_path, consumed=[M1], followups=[(".completed", M1, CHECKED)])
    _close_by_mtime(tmp_path, M1, "2026-12-17T04:00:00Z")
    ex = _with_foreign(_extras(M1, lifecycle_status="in-progress", reopen_count=1),
                       linked_at="2026-12-17T03:00:00Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["lifecycle_status"] == "accepted"
    assert row["inbox_messages"][1]["undone"] == "reopen_count"
    assert row["rework_count"] == 0 and row["reopen_count"] == 0


def test_l13_link_before_reconciler_live_leaves_counters(tmp_path):
    # Item 11c: linked before 2026-12-17T00:18:36Z -> undone none.
    tracks = _track_files(tmp_path, consumed=[M1], followups=[("", M1, "work\n")])
    ex = _with_foreign(_extras(M1, reopen_count=1), linked_at="2026-12-17T00:12:00Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["inbox_messages"][1]["undone"] == "none"
    assert row["reopen_count"] == 1
    assert res.undone == 0


def test_l13_non_correction_foreign_entry_gets_undone_none(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1], followups=[("", M1, "work\n")])
    ex = _with_foreign(_extras(M1, reopen_count=1), linked_at="2026-12-17T00:30:00Z",
                       is_correction=False)
    db = _db(tmp_path, {"deliverable.a~1": ex})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["inbox_messages"][1]["undone"] == "none" and row["reopen_count"] == 1


def test_l13_counter_never_below_zero(tmp_path):
    tracks = _track_files(tmp_path, consumed=[M1], followups=[("", M1, "work\n")])
    ex = _with_foreign(_extras(M1), linked_at="2026-12-17T00:30:00Z")
    db = _db(tmp_path, {"deliverable.a~1": ex})
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.a~1")
    assert row["reopen_count"] == 0 and row["inbox_messages"][1]["undone"] == "reopen_count"


# ---- L17: only links that can still create work hold a deliverable open ----
# Originator bug d9b13e64 (2026-12-18): the Gemini Live setup guide was done
# and its followup closed at 22:34Z, but rtai-worker's "guide is live,
# nothing for you to do" report sat unread in instance 5's inbox, was linked
# to the deliverable, and held it in-progress and then overdue.

GUIDE = "2026-12-18T22-14-59Z-write-a-gemini-live-setup-guide"
NOTICE = "2026-12-18T22-37-34Z-done-gemini-live-guide-live-at-reflecttech"


def _msg(path: Path, *, sender: str, kind: str | None, body: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kind_line = f"kind: {kind}\n" if kind else ""
    path.write_text(
        f"---\nschema_version: 1\nfrom: {sender}\nto: {TRACK}\n"
        f"at: {path.stem[:20]}\n{kind_line}subject: s\n---\n\n{body}\n"
    )


def _boot_file(base: Path, stem: str, where: str, *, closed_at: str | None = None,
               accept: str = CHECKED) -> Path:
    d = base / "followup" / where if where else base / "followup"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"2026-12-18T22-15-18Z-{stem}.md"
    stamp = f"closed_at: {closed_at}\n" if closed_at else ""
    p.write_text(
        f"---\nconsumed_from: x\nconsumed_at: 2026-12-18T22-15-18Z\n"
        f"msg_id: {stem}\nstatus: open\n{stamp}---\n\n# Followup\n\n{accept}"
    )
    return p


def _guide_case(tmp_path: Path, *, notice_sender="rtai-worker", notice_kind="report",
                notice_where="inbox") -> tuple[Path, dict]:
    """The setup-guide case on disk: directive consumed, its followup
    completed with a checked acceptance list, a second linked message
    (the notice) waiting in the same instance's inbox."""
    track_dir = tmp_path / TRACK
    inst = track_dir / ".instances" / "5"
    _msg(inst / "inbox" / ".consumed" / f"{GUIDE}.md", sender="originator", kind="request")
    _boot_file(inst, GUIDE, ".completed", closed_at="2026-12-18T22:34:19Z")
    if notice_where == "inbox":
        _msg(inst / "inbox" / f"{NOTICE}.md", sender=notice_sender, kind=notice_kind)
    else:
        _msg(inst / "inbox" / ".consumed" / f"{NOTICE}.md", sender=notice_sender,
             kind=notice_kind)
    extras = _extras(GUIDE, NOTICE)
    return track_dir, extras


def test_unread_notice_does_not_reopen_deliverable(tmp_path):
    track_dir, extras = _guide_case(tmp_path)
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "accepted"
    assert d.closed_at == "2026-12-18T22:34:19Z"
    assert d.verified_done is True


@pytest.mark.parametrize("kind", ["report", "btw", "broadcast", "readback"])
def test_waiting_notice_kinds_from_a_track_do_not_hold(tmp_path, kind):
    track_dir, extras = _guide_case(tmp_path, notice_kind=kind)
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "accepted"
    assert d.notice_stems == {NOTICE}


@pytest.mark.parametrize(
    "kind", ["request", "directive", "decision", "deploy-request", "amendment", "followup"]
)
def test_waiting_work_kinds_from_a_track_still_hold(tmp_path, kind):
    track_dir, extras = _guide_case(tmp_path, notice_kind=kind)
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "in-progress"
    assert d.notice_stems == set()


def test_waiting_originator_report_still_holds(tmp_path):
    # The originator's corrections mostly arrive as kind report.
    track_dir, extras = _guide_case(tmp_path, notice_sender="originator")
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "in-progress"


def test_waiting_message_with_no_kind_still_holds(tmp_path):
    track_dir, extras = _guide_case(tmp_path, notice_kind=None)
    assert derive_lifecycle(extras, rec.gather_track_facts(track_dir)).lifecycle_status == "in-progress"


def test_unreadable_linked_message_still_holds():
    # No file to read (facts built by hand): the pre-L17 rule applies.
    facts = TrackFacts(consumed={M1: None}, waiting={M2},
                       followups=[_boot(M1, "completed", accept=(1, 0))])
    assert derive_lifecycle(_extras(M1, M2), facts).lifecycle_status == "in-progress"


def test_relation_correction_holds_even_as_a_track_report(tmp_path):
    track_dir, extras = _guide_case(tmp_path)
    extras["inbox_messages"][1]["relation"] = "correction"
    assert derive_lifecycle(extras, rec.gather_track_facts(track_dir)).lifecycle_status == "in-progress"


def test_relation_continuation_track_report_does_not_hold(tmp_path):
    track_dir, extras = _guide_case(tmp_path)
    extras["inbox_messages"][1].update(relation="continuation", is_correction=False)
    assert derive_lifecycle(extras, rec.gather_track_facts(track_dir)).lifecycle_status == "accepted"


def test_first_message_holds_whatever_its_kind(tmp_path):
    # A deliverable opened by a track's report is held open by it.
    track_dir = tmp_path / TRACK
    _msg(track_dir / "inbox" / f"{GUIDE}.md", sender="rtai-worker", kind="report")
    d = derive_lifecycle(_extras(GUIDE), rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "declared"


def test_read_notice_with_open_followup_does_not_reopen(tmp_path):
    # BOOT mints an open followup when the notice is read; with no
    # acceptance list it is not work, so the record stays accepted and
    # its close time stays the guide's.
    track_dir, extras = _guide_case(tmp_path, notice_where="consumed")
    _boot_file(track_dir / ".instances" / "5", NOTICE, "", accept="")
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "accepted"
    assert d.closed_at == "2026-12-18T22:34:19Z"


def test_read_notice_that_asks_for_work_reopens(tmp_path):
    # The holder judged the notice asks for more work and wrote an
    # acceptance list into its followup: the deliverable is open again.
    track_dir, extras = _guide_case(tmp_path, notice_where="consumed")
    _boot_file(track_dir / ".instances" / "5", NOTICE, "", accept=UNCHECKED)
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "in-progress"


def test_notice_work_followup_completed_moves_close_time(tmp_path):
    track_dir, extras = _guide_case(tmp_path, notice_where="consumed")
    _boot_file(track_dir / ".instances" / "5", NOTICE, ".completed",
               closed_at="2026-12-18T23:00:00Z", accept=CHECKED)
    d = derive_lifecycle(extras, rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "accepted"
    assert d.closed_at == "2026-12-18T23:00:00Z"


def test_reconcile_track_accepts_guide_case_and_closes_tasks(tmp_path):
    track_dir, extras = _guide_case(tmp_path)
    extras["lifecycle_status"] = "in-progress"
    db = _db(tmp_path, {"deliverable.guide~1": extras},
             tasks={"task.t~1": {"deliverable_id": "deliverable.guide~1",
                                 "task_lifecycle_status": "open"}})
    r = reconcile_track(TRACK, tracks_root=tmp_path, db_path=db)
    assert r.by_status == {"accepted": 1}
    assert r.tasks_closed == 1
    again = reconcile_track(TRACK, tracks_root=tmp_path, db_path=db)
    assert again.changed == 0


def test_scheduler_recurring_task_still_holds(tmp_path):
    track_dir, extras = _guide_case(tmp_path, notice_sender="scheduler",
                                    notice_kind="recurring-task")
    assert derive_lifecycle(extras, rec.gather_track_facts(track_dir)).lifecycle_status == "in-progress"


def test_main_counts_as_the_originator(tmp_path):
    track_dir, extras = _guide_case(tmp_path, notice_sender="main")
    assert derive_lifecycle(extras, rec.gather_track_facts(track_dir)).lifecycle_status == "in-progress"


def test_btw_first_message_closed_by_notice_followup_stays_accepted(tmp_path):
    # architect deliverable 0ccace49: the first message was a btw (BOOT
    # mints it no followup); the only completed followup names a later
    # report. With no work followup completed, any completed one closes.
    track_dir = tmp_path / TRACK
    _msg(track_dir / "inbox" / ".consumed" / f"{GUIDE}.md", sender="reflect-worker", kind="btw")
    _msg(track_dir / "inbox" / ".consumed" / f"{NOTICE}.md", sender="reflect-worker", kind="report")
    _boot_file(track_dir, NOTICE, ".completed", closed_at="2026-12-17T14:05:00Z", accept="")
    d = derive_lifecycle(_extras(GUIDE, NOTICE), rec.gather_track_facts(track_dir))
    assert d.lifecycle_status == "accepted"
    assert d.closed_at == "2026-12-17T14:05:00Z"


# ---- L18: the write lock is taken only for rows that change ----------------


def _accepted_world(tmp_path: Path, count: int = 1):
    """``count`` deliverables that derive as accepted, each with an open task."""
    stems = [f"2026-12-17T00-08-51Z-job-{i}" for i in range(count)]
    tracks = _track_files(tmp_path, consumed=stems, followups=[
        (".completed", s, CHECKED) for s in stems])
    db = _db(
        tmp_path,
        {f"deliverable.d{i}~1": _extras(s) for i, s in enumerate(stems)},
        tasks={f"task.t{i}~1": {"deliverable_id": f"deliverable.d{i}~1",
                                "task_lifecycle_status": "declared"}
               for i in range(count)},
    )
    return tracks, db


def _before_the_lock(monkeypatch, other_writer) -> None:
    """Run ``other_writer`` between the read pass and the write lock."""
    take = rec._take_write_lock

    def take_after(records):
        other_writer()
        return take(records)

    monkeypatch.setattr(rec, "_take_write_lock", take_after)


def _link_correction(db: Path, doc_id: str, stem: str) -> None:
    extras = _row(db, doc_id)
    extras["inbox_messages"].append(
        {"msg_path": f"/x/tracks/{TRACK}/inbox/{stem}.md",
         "linked_at": "2026-12-18T00:00:00Z", "is_correction": True,
         "relation": "correction"})
    with sqlite3.connect(db) as c:
        c.execute("UPDATE scry__doc SET extras = ? WHERE id = ?",
                  (json.dumps(extras), doc_id))

    seed_ledgers(db)

def test_nothing_to_change_does_not_wait_for_a_held_write_lock(tmp_path):
    tracks, db = _accepted_world(tmp_path)
    reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    with rec.Records.at(tracks).write():
        t0 = time.monotonic()
        res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
        assert time.monotonic() - t0 < 5
    assert res.changed == 0 and res.tasks_closed == 0
    assert res.deliverables == 1 and res.by_status == {"accepted": 1}


def test_one_query_over_task_rows_for_fifty_accepted_deliverables(tmp_path, monkeypatch):
    tracks, db = _accepted_world(tmp_path, 50)
    reads = []
    real = rec.Records.tasks
    monkeypatch.setattr(rec.Records, "tasks",
                        lambda self, where=None: reads.append(1) or real(self, where))
    res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert res.changed == 50 and res.tasks_closed == 50
    assert len(reads) == 1


def test_link_added_before_the_lock_survives_the_write(tmp_path, monkeypatch):
    tracks, db = _accepted_world(tmp_path)
    _before_the_lock(monkeypatch, lambda: _link_correction(db, "deliverable.d0~1", M2))
    res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    row = _row(db, "deliverable.d0~1")
    assert len(row["inbox_messages"]) == 2
    assert row["inbox_messages"][1]["msg_path"].endswith(f"{M2}.md")
    assert row["inbox_messages"][0]["consumed_at"]
    assert row["started_at"] and res.changed == 1


def test_correction_linked_before_the_lock_keeps_tasks_open(tmp_path, monkeypatch):
    tracks, db = _accepted_world(tmp_path)

    def attach():
        (tracks / TRACK / "inbox" / f"{M2}.md").write_text("fix it\n")
        _link_correction(db, "deliverable.d0~1", M2)

    _before_the_lock(monkeypatch, attach)
    res = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert res.tasks_closed == 0
    assert _row(db, "task.t0~1")["task_lifecycle_status"] == "declared"
    assert _row(db, "deliverable.d0~1")["lifecycle_status"] == "in-progress"


def test_second_run_takes_no_lock(tmp_path, monkeypatch):
    tracks, db = _accepted_world(tmp_path)
    taken: list[int] = []
    real = rec._take_write_lock
    monkeypatch.setattr(rec, "_take_write_lock",
                        lambda records: taken.append(1) or real(records))
    first = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert first.locked and taken == [1]
    second = reconcile_track(TRACK, tracks_root=tracks, db_path=db)
    assert not second.locked and second.lock_hold_s == 0.0
    assert taken == [1]


def test_planning_line_carries_the_reconcile_times(tmp_path, monkeypatch, capsys):
    from agent.runtime import dispatch

    track_dir = tmp_path / "agent" / "runtime" / "tracks" / TRACK
    (track_dir / "inbox").mkdir(parents=True)
    (track_dir / "inbox" / f"{M1}.md").write_text("---\nat: 2026-12-17T00-08-51Z\n---\nhi\n")
    db = tmp_path / ".scry" / "data" / "project.db"
    db.parent.mkdir(parents=True)
    _db(db.parent, {})

    class _Nothing:
        was_skipped = True

    monkeypatch.setattr(dispatch, "_is_planner_disabled", lambda root: False)
    monkeypatch.setattr(dispatch, "resolve_project_db", lambda root: db)
    monkeypatch.setattr("agent.lib.credentials.bootstrap_reflect_credentials", lambda: None)
    monkeypatch.setattr(dispatch, "_plan_one_holder", lambda *a, **k: _Nothing())
    dispatch._planning_pass_hook(track_dir, TRACK, tmp_path, max_instances=1)
    line = [l for l in capsys.readouterr().out.splitlines() if "dispatch-planning" in l][0]
    assert "read=" in line and "lock_wait=0.00s lock_hold=0.00s" in line


def test_wake_prints_one_line_when_the_lock_was_taken(monkeypatch, capsys):
    from agent.runtime import wake

    done = rec.ReconcileResult(track=TRACK, locked=True, changed=2, lock_hold_s=0.5)
    monkeypatch.setattr(rec, "reconcile_track_safely", lambda *a, **k: done)
    wake._reconcile_lifecycle("wake-end")
    assert "lock_hold=0.50s changed=2 tasks_closed=0" in capsys.readouterr().err
    done.locked, done.elapsed_s = False, 0.2
    wake._reconcile_lifecycle("wake-end")
    assert capsys.readouterr().err == ""
