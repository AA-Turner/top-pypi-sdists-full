# <!-- @scry.entry
# id: code.test-benchmark-report-relink~e8f608c9
# kind: code
# status: active
# weight: 0.6
# tags:
#   - "topic:benchmarks"
#   - "benchmarks"
#   - "topic:benchmark-ledger"
#   - "benchmark-ledger"
#   - "topic:threads"
#   - "threads"
#   - "scope:tests"
#   - "tests"
#   - "report-link"
# summary: >
#   Tests for report_relink, the repair that adds report links to wake
#   entries already on deliverable rows (`reflect benchmark
#   relink-reports`). An entry with an empty list gains the report its
#   transcript names; a path already held stays first; one ledger line
#   per changed row (event relink-reports, rule A8, relinked); no other
#   field of the row changes; a second run writes nothing; a dry run
#   writes nothing; a derived entry is not read; an entry with no list
#   gains one only when a report is found; a sibling's report is not
#   added; a path whose file is gone is not taken out; --since leaves
#   earlier wakes alone; a rebuild from the ledgers gives the relinked
#   row. Also: test_report_relink, relink-reports tests, report link
#   repair tests, Threads gate unlinked rows.
# rationale: >
#   Pins that the repair only adds what a wake's own transcript names
#   and writes through the ledger, so a later change cannot make it
#   rewrite or remove links.
# applies: >
#   changing report_relink or reports_from_transcript, checking the
#   relink-reports command
# seeded_questions:
#   - "Where are the tests for reflect benchmark relink-reports?"
#   - "test relink-reports ledger line"
# @scry.entry.end -->
# @scry.bind report-relink-tests~72ca5300 design.benchmark-lifecycle-loop~4ff27575#A8 relink of entries already written
"""Tests for the report relink.

Run:
    .venv/bin/python -m pytest agent/runtime/benchmark/test_report_relink.py -q
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from tests.records_seed import seed_ledgers
from tests.records_seed import mirror_rows
from agent.runtime.benchmark import bmk5_attribution as att
from agent.runtime.benchmark import report_relink as rr
from agent.runtime.benchmark.record_ledger import verify_ledgers
from agent.runtime.benchmark.test_record_ledger import (  # noqa: F401
    D1,
    M1,
    TRACK,
    all_rows,
    d_extras,
    declare,
    link,
    proj,
)

T0 = 1797472800.0  # 2026-12-17T02:00:00Z
FUP = f"2026-12-17T02-00-00Z-{M1}.md"
REPORTS_REL = f"agent/runtime/tracks/{TRACK}/reports"
R1 = "2026-12-17T02-09-00Z-wake-n0-first.md"
R2 = "2026-12-17T02-19-00Z-wake-n0-second.md"


def wid(minute: int) -> str:
    return f"2026-12-17T02-{minute:02d}-00Z_{TRACK}_n000"


def report(proj, name: str, *, track: str = TRACK) -> Path:
    d = proj.root / "agent" / "runtime" / "tracks" / track / "reports"
    d.mkdir(parents=True, exist_ok=True)
    p = d / name
    p.write_text("# report\n")
    return p


def transcript(proj, wake_id: str, *names: str) -> Path:
    """A transcript whose wake wrote each named report with a Write call."""
    d = proj.root / "wakes" / TRACK / wake_id
    d.mkdir(parents=True, exist_ok=True)
    lines = [{"type": "SystemMessage", "data": {"subtype": "init"}}]
    for n in names:
        call = {"id": f"toolu_{n}", "name": "Write",
                "input": {"file_path": f"{REPORTS_REL}/{n}", "content": "# report"}}
        lines.append({"type": "AssistantMessage",
                      "data": {"content": [{"text": "working"}, call], "model": "m"}})
    p = d / "transcript.jsonl"
    p.write_text("".join(json.dumps(x) + "\n" for x in lines))
    return p


def wake(proj, minute: int, *names: str, with_transcript: bool = True) -> None:
    """Attribute one wake. Its reports do not exist yet unless made before."""
    tx = transcript(proj, wid(minute), *names) if with_transcript else None
    start = T0 + 60 * minute
    att.attribute_wake(
        track=TRACK, instance=0, wake_id=wid(minute), model="m", cost_usd=1.0,
        turns=10, started_epoch=start, ended_epoch=start + 60,
        reflect_commit="abc", start_snapshot=None, own_boot_stems=set(),
        instance_dir=proj.tracks / TRACK, track_dir=proj.tracks / TRACK,
        db_path=proj.db, transcript_path=tx, project_root=proj.root,
        reflect_version="0.10.200", answered=True,
    )


def setup(proj) -> None:
    declare(proj, d=d_extras(link(M1)))
    fdir = proj.tracks / TRACK / "followup"
    fdir.mkdir(exist_ok=True)
    (fdir / FUP).write_text(f"---\nmsg_id: {M1}\n---\nwork\n")


def run(proj, **kw) -> dict:
    return rr.relink(proj.tracks, proj.db, proj.root / "wakes", proj.root, **kw)


def reports_of(proj, minute: int):
    return next(w for w in proj.row(D1)["wakes"] if w["wake_id"] == wid(minute))["reports"]


def test_entry_with_an_empty_list_gains_the_report_its_transcript_names(proj):
    setup(proj)
    wake(proj, 0, R1)                      # the file is not there at wake end
    assert reports_of(proj, 0) == []
    before, n = proj.row(D1), len(proj.lines())
    report(proj, R1)
    res = run(proj)
    path = f"{REPORTS_REL}/{R1}"
    assert res["rows"] == [{"id": D1, "relinked": {wid(0): [path]}}]
    assert res["paths_added"] == 1 and res["dry_run"] is False
    assert reports_of(proj, 0) == [path]
    new = proj.lines()[n:]
    assert len(new) == 1                                   # one ledger line
    line = new[0]
    assert line["event"] == "relink-reports" and line["op"] == "patch"
    assert line["doc"] == D1 and line["rule"] == "A8"
    assert line["relinked"] == {wid(0): [path]}
    after = proj.row(D1)
    assert {k: v for k, v in after.items() if k != "wakes"} == \
           {k: v for k, v in before.items() if k != "wakes"}
    for b, a in zip(before["wakes"], after["wakes"]):
        assert {k: v for k, v in a.items() if k != "reports"} == \
               {k: v for k, v in b.items() if k != "reports"}


def test_a_path_already_held_stays_first_and_the_new_one_follows(proj):
    setup(proj)
    report(proj, R2)
    wake(proj, 0, R1, R2)                  # R2 exists at wake end, R1 does not
    assert reports_of(proj, 0) == [f"{REPORTS_REL}/{R2}"]
    report(proj, R1)
    res = run(proj)
    assert res["rows"][0]["relinked"] == {wid(0): [f"{REPORTS_REL}/{R1}"]}
    assert reports_of(proj, 0) == [f"{REPORTS_REL}/{R2}", f"{REPORTS_REL}/{R1}"]


def test_second_run_writes_no_line_and_changes_no_row(proj):
    setup(proj)
    wake(proj, 0, R1)
    report(proj, R1)
    run(proj)
    rows, n = all_rows(proj.db), len(proj.lines())
    res = run(proj)
    assert res["rows"] == [] and res["paths_added"] == 0
    assert all_rows(proj.db) == rows and len(proj.lines()) == n


def test_dry_run_writes_nothing_and_says_what_it_would_do(proj):
    setup(proj)
    wake(proj, 0, R1)
    report(proj, R1)
    rows, n = all_rows(proj.db), len(proj.lines())
    res = run(proj, dry_run=True)
    assert res["dry_run"] is True and res["paths_added"] == 1
    assert res["rows"] == [{"id": D1, "relinked": {wid(0): [f"{REPORTS_REL}/{R1}"]}}]
    assert all_rows(proj.db) == rows and len(proj.lines()) == n


def test_a_derived_entry_is_not_read(proj):
    setup(proj)
    wake(proj, 0)
    with sqlite3.connect(proj.db) as c:                    # a Threads backfill entry
        ex = proj.row(D1)
        ex["wakes"].append({"wake_id": wid(50), "derived": True, "reports": []})
        c.execute("UPDATE scry__doc SET extras = ? WHERE id = ?", (json.dumps(ex), D1))
    seed_ledgers(proj.db, proj.tracks)
    transcript(proj, wid(50), R1)
    report(proj, R1)
    assert run(proj)["rows"] == []
    assert reports_of(proj, 50) == []


def test_an_entry_with_no_list_gains_one_only_when_a_report_is_found(proj):
    setup(proj)
    wake(proj, 0, with_transcript=False)   # not known at wake end
    wake(proj, 1, with_transcript=False)
    wake(proj, 2, with_transcript=False)
    assert reports_of(proj, 0) is None
    transcript(proj, wid(1))               # readable now, wrote no report
    transcript(proj, wid(2), R1)           # readable now, wrote one
    report(proj, R1)
    res = run(proj)
    assert res["rows"][0]["relinked"] == {wid(2): [f"{REPORTS_REL}/{R1}"]}
    assert reports_of(proj, 0) is None     # still no transcript
    assert reports_of(proj, 1) is None     # "not known" is not turned into "none"
    assert reports_of(proj, 2) == [f"{REPORTS_REL}/{R1}"]


def test_a_siblings_report_in_the_folder_is_not_added(proj):
    setup(proj)
    wake(proj, 0)                          # this wake wrote no report
    report(proj, R1)                       # a sibling's file in the same folder
    assert run(proj)["rows"] == []
    assert reports_of(proj, 0) == []


def test_a_path_whose_file_is_gone_is_not_taken_out(proj):
    setup(proj)
    gone = report(proj, R1)
    wake(proj, 0, R1)
    assert reports_of(proj, 0) == [f"{REPORTS_REL}/{R1}"]
    gone.unlink()
    assert run(proj)["rows"] == []
    assert reports_of(proj, 0) == [f"{REPORTS_REL}/{R1}"]


def test_since_leaves_the_entries_of_earlier_wakes_alone(proj):
    setup(proj)
    wake(proj, 0, R1)
    wake(proj, 30, R2)
    report(proj, R1)
    report(proj, R2)
    res = run(proj, since="2026-12-17T02-15-00Z")
    assert res["rows"][0]["relinked"] == {wid(30): [f"{REPORTS_REL}/{R2}"]}
    assert reports_of(proj, 0) == []


def test_rebuild_from_the_ledgers_gives_the_relinked_row(proj):
    setup(proj)
    wake(proj, 0, R1)
    report(proj, R1)
    run(proj)
    assert verify_ledgers(proj.tracks)["gaps"] == []


def test_no_database_changes_nothing(proj, tmp_path):
    res = rr.relink(proj.tracks, tmp_path / "none.db", proj.root / "wakes", proj.root)
    assert res["rows"] == [] and res["paths_added"] == 0
