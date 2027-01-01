# <!-- @scry.entry
# id: code.test-benchmark-unanswered-wakes~5d028156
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
#   - "unit-m"
# summary: >
#   Tests for benchmark unit M (rules A9 and A10 and the repair M1 to
#   M5 of design.benchmark-lifecycle-loop~4ff27575 section 14). A9: a
#   wake no model answered adds no entry and writes a wake line with
#   unanswered true, the reason, every share 0.0 and no rows; a wake
#   with one model response and then a rate-limit error, and a wake
#   with turns 1 and a cost, are attributed as before. A10: a first
#   entry is not partial when every earlier wake that held the message
#   was unanswered. Repair: entries of unanswered wakes are taken out
#   through one ledger line per row, a row with none left has its
#   actuals unset, a second run writes nothing, and a rebuild from the
#   ledgers gives the repaired row. Also: test_unanswered_wakes,
#   repair-unanswered tests, transcript_answered, only_unanswered_before,
#   synthetic assistant message, rate_limit transcript fixture.
# rationale: >
#   Pins acceptance items 1 to 8 of unit M, so a later change to the
#   wake-end attribution cannot count refused wakes again.
# applies: >
#   changing bmk5_attribution or unanswered_repair, checking unit M
#   acceptance items 1 to 8
# seeded_questions:
#   - "Where are the tests for unanswered wakes in benchmark attribution?"
#   - "test A9 A10 repair-unanswered"
# @scry.entry.end -->
# @scry.bind unanswered-tests~5d028156 design.benchmark-lifecycle-loop~4ff27575#A9 and A10, as sent (unit M)
"""Tests for benchmark unit M: rules A9 and A10 and the repair.

Run:
    uv run pytest agent/runtime/benchmark/test_unanswered_wakes.py -q
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from tests.records_seed import seed_ledgers
from agent.runtime.benchmark import bmk5_attribution as att
from agent.runtime.benchmark import record_ledger as rl
from agent.runtime.benchmark import unanswered_repair as rep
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
MODEL = "claude-opus-5-5"
FUP = f"2026-12-17T02-00-00Z-{M1}.md"


def wid(minute: int) -> str:
    """A wake id that started ``minute`` minutes after T0."""
    return f"2026-12-17T02-{minute:02d}-00Z_{TRACK}_n000"


def followup(proj) -> None:
    fdir = proj.tracks / TRACK / "followup"
    fdir.mkdir(exist_ok=True)
    (fdir / FUP).write_text(f"---\nmsg_id: {M1}\n---\nwork\n")


def wake(proj, minute: int, *, answered: bool | None = True, cost: float | None = 1.0,
         turns: int | None = 10, reason: str | None = None, minutes: float = 1.0,
         version: str | None = "0.10.200") -> dict:
    """One wake of ``minutes`` minutes that started ``minute`` minutes after T0."""
    start = T0 + 60 * minute
    return att.attribute_wake(
        track=TRACK, instance=0, wake_id=wid(minute), model=MODEL, cost_usd=cost,
        turns=turns, started_epoch=start, ended_epoch=start + 60 * minutes,
        reflect_commit="abc", start_snapshot=None, own_boot_stems=set(),
        instance_dir=proj.tracks / TRACK, track_dir=proj.tracks / TRACK,
        db_path=proj.db, reflect_version=version,
        answered=answered, unanswered_reason=reason,
    )


def refused(proj, minute: int) -> dict:
    """A wake the model API refused, as the wake process reports it under A9."""
    return wake(proj, minute, answered=False, cost=0.0, turns=1, reason="rate_limit",
                minutes=0.1)


def consumed(minute: int) -> str:
    return att.iso(T0 + 60 * minute)


def setup(proj, *, consumed_at: str | None = None) -> None:
    kw = {"consumed_at": consumed_at} if consumed_at else {}
    declare(proj, d=d_extras(link(M1, **kw)))
    followup(proj)


# ---- transcripts, in the shape wake.py records them ----------------------------

SDK_MADE = {"type": "AssistantMessage", "data": {
    "content": [{"text": "API Error: Request rejected (429)"}], "model": "<synthetic>",
    "parent_tool_use_id": None, "error": "rate_limit"}}
FROM_MODEL = {"type": "AssistantMessage", "data": {
    "content": [{"text": "Reading the inbox."}], "model": "claude-fable-5-2",
    "parent_tool_use_id": None, "error": None}}
RESULT = {"type": "ResultMessage", "data": {"is_error": True, "num_turns": 1,
                                            "total_cost_usd": 0}}
INIT = {"type": "SystemMessage", "data": {"subtype": "init"}}


def transcript(proj, wake_id: str, *messages: dict) -> Path:
    d = proj.root / "wakes" / TRACK / wake_id
    d.mkdir(parents=True, exist_ok=True)
    p = d / "transcript.jsonl"
    p.write_text("".join(json.dumps(m) + "\n" for m in messages))
    return p


def test_transcript_with_only_an_sdk_made_message_is_unanswered(proj):
    assert att.transcript_answered(transcript(proj, "w", INIT, SDK_MADE, RESULT)) is False


def test_transcript_with_no_assistant_message_is_unanswered(proj):
    assert att.transcript_answered(transcript(proj, "w", INIT, RESULT)) is False


def test_transcript_with_one_model_message_then_a_rate_limit_error_is_answered(proj):
    p = transcript(proj, "w", INIT, FROM_MODEL, SDK_MADE, RESULT)
    assert att.transcript_answered(p) is True


def test_missing_transcript_cannot_be_told(proj):
    assert att.transcript_answered(proj.root / "wakes" / "none.jsonl") is None


def test_wake_loop_and_attribution_name_the_same_sdk_model():
    from agent.runtime import wake as wake_mod

    assert wake_mod._SDK_MADE_MODEL == att.SYNTHETIC_MODEL == "<synthetic>"
    src = Path(wake_mod.__file__).read_text()
    assert "answered=_model_answered" in src
    assert "unanswered_reason=_sdk_message_error" in src


# ---- Acceptance 1: A9 ------------------------------------------------------------


def test_a9_unanswered_wake_adds_no_entry_and_writes_an_unanswered_line(proj):
    setup(proj)
    before, lines_before = all_rows(proj.db), len(proj.lines())
    line = refused(proj, 0)
    assert all_rows(proj.db) == before                       # no row changed
    assert "wakes" not in proj.row(D1)
    new = proj.lines()[lines_before:]
    assert len(new) == 1 and new[0] == line
    assert line["event"] == "attribute" and line["wake_id"] == wid(0)
    assert line["unanswered"] is True and line["unanswered_reason"] == "rate_limit"
    assert line["held"] == [{"followup": FUP, "deliverable_id": D1, "share": 0.0}]
    assert line["ambient_share"] == 0.0
    assert "rows" not in line


def test_a9_unanswered_wake_with_no_error_name_has_a_null_reason(proj):
    setup(proj)
    line = wake(proj, 0, answered=False, cost=0.0, turns=0)
    assert line["unanswered"] is True and line["unanswered_reason"] is None


def test_a9_unanswered_wake_that_held_nothing_writes_its_line(proj):
    declare(proj)
    line = wake(proj, 0, answered=False, cost=0.0, turns=1, reason="rate_limit")
    assert line["unanswered"] is True and line["held"] == []
    assert line["ambient_share"] == 0.0 and "rows" not in line


# ---- Acceptance 2 and 3: answered wakes are attributed as before ---------------


def test_a9_one_model_response_then_a_rate_limit_error_is_attributed_as_today(proj):
    """The wake process saw a model's message, so it passes answered=True."""
    setup(proj)
    line = wake(proj, 0, answered=True, cost=0.4, turns=2, reason="rate_limit")
    assert "unanswered" not in line and "unanswered_reason" not in line
    assert line["held"] == [{"followup": FUP, "deliverable_id": D1, "share": 1.0}]
    row = proj.row(D1)
    assert row["actual_wakes"] == 1 and row["actual_cost_usd"] == pytest.approx(0.4)
    assert D1 in proj.lines()[-1]["rows"]


def test_a9_turns_1_with_a_cost_is_attributed_as_today(proj):
    """The first entry of deliverable.build-benchmark-unit~db5a5525: 71
    minutes, 19.31 US dollars, turns 1."""
    setup(proj)
    line = wake(proj, 0, answered=True, cost=19.31, turns=1, minutes=71)
    assert "unanswered" not in line
    row = proj.row(D1)
    assert row["actual_wakes"] == 1 and row["actual_turns"] == 1
    assert row["actual_cost_usd"] == pytest.approx(19.31)
    assert row["actual_wall_clock_min"] == 71


def test_a9_a_wake_that_cannot_be_told_is_attributed_as_answered(proj):
    setup(proj)
    line = wake(proj, 0, answered=None, cost=0.0, turns=1)
    assert "unanswered" not in line and proj.row(D1)["actual_wakes"] == 1


# ---- Acceptance 4: A10 -------------------------------------------------------------


def test_a10_message_held_only_by_unanswered_wakes_is_not_partial(proj):
    setup(proj, consumed_at=consumed(0))
    refused(proj, 0)      # its BOOT consumed the message
    refused(proj, 1)
    refused(proj, 2)
    wake(proj, 3)
    row = proj.row(D1)
    assert row["actual_wakes"] == 1 and row["wakes"][0]["wake_id"] == wid(3)
    assert "actuals_partial" not in row


def test_a10_an_answered_wake_that_left_no_entry_in_between_makes_it_partial(proj):
    """The answered wake held the followup before the message was linked
    to the deliverable, so its share went to ambient and left no entry."""
    declare(proj, d=d_extras(link("2026-12-16T00-00-00Z-other")))
    followup(proj)
    refused(proj, 0)
    assert wake(proj, 1)["held"][0]["deliverable_id"] is None
    assert "wakes" not in proj.row(D1)
    with sqlite3.connect(proj.db) as c:   # the planner links the message now
        c.execute("UPDATE scry__doc SET extras = ? WHERE id = ?",
                  (json.dumps(d_extras(link(M1, consumed_at=consumed(0)))), D1))
    seed_ledgers(proj.db, proj.tracks)
    refused(proj, 2)
    wake(proj, 3)
    row = proj.row(D1)
    assert row["actual_wakes"] == 1 and row["actuals_partial"] is True


def test_a10_no_wake_line_for_the_consuming_wake_is_partial(proj):
    setup(proj, consumed_at=consumed(0))
    refused(proj, 1)      # a later wake; the one that consumed it left no line
    wake(proj, 3)
    assert proj.row(D1)["actuals_partial"] is True


def test_a10_a_line_written_before_a9_counts_when_a_repair_line_names_it(proj):
    def held_line(minute: int, **kw) -> dict:
        return {"event": "attribute", "wake_id": wid(minute),
                "started_at": consumed(minute), "ended_at": consumed(minute),
                "held": [{"followup": FUP, "deliverable_id": D1, "share": 1.0}], **kw}

    ask = dict(deliverable_id=D1, stem=M1, consumed_at=consumed(0),
               wake_started_at=consumed(3), wake_id=wid(3))
    old = [held_line(0), held_line(1)]
    assert att.only_unanswered_before(old, **ask) is False
    repair_line = {"event": att.REPAIR_EVENT, "doc": D1, "op": "patch",
                   att.REPAIR_WAKES_KEY: [wid(0), wid(1)]}
    assert att.only_unanswered_before(old + [repair_line], **ask) is True
    mixed = [held_line(0), held_line(1, unanswered=True),
             {**repair_line, att.REPAIR_WAKES_KEY: [wid(0)]}]
    assert att.only_unanswered_before(mixed, **ask) is True
    assert att.only_unanswered_before(mixed + [held_line(2)], **ask) is False


# ---- Acceptance 5 to 8: the repair --------------------------------------------------


def legacy_refused(proj, minute: int) -> None:
    """A refused wake as the code before A9 recorded it, with its transcript."""
    wake(proj, minute, answered=None, cost=0.0, turns=1, minutes=0.1)
    transcript(proj, wid(minute), INIT, SDK_MADE, RESULT)


def answered_wake(proj, minute: int, cost: float = 2.5) -> None:
    wake(proj, minute, answered=None, cost=cost, turns=40, minutes=30)
    transcript(proj, wid(minute), INIT, FROM_MODEL)


def run_repair(proj, **kw) -> dict:
    return rep.repair(proj.tracks, proj.db, proj.root / "wakes", **kw)


def test_repair_on_a_row_with_answered_and_unanswered_entries(proj):
    setup(proj)
    legacy_refused(proj, 0)
    answered_wake(proj, 1)
    legacy_refused(proj, 40)
    before = proj.row(D1)
    assert before["actual_wakes"] == 3 and before["actual_turns"] == 42
    n = len(proj.lines())
    res = run_repair(proj)
    assert [r["id"] for r in res["rows"]] == [D1] and res["entries_removed"] == 2
    new = proj.lines()[n:]
    assert len(new) == 1                                   # one ledger line
    line = new[0]
    assert line["event"] == "repair-unanswered" and line["doc"] == D1
    assert line["rule"] == "A9" and line["op"] == "patch"
    assert line["unanswered_wake_ids"] == [wid(0), wid(40)]
    row = proj.row(D1)
    kept = [w for w in before["wakes"] if w["wake_id"] == wid(1)]
    assert row["wakes"] == kept
    base = {k: v for k, v in before.items() if k not in ("wakes", *att.DERIVED_FIELDS)}
    want = att.apply_entry(base, kept[0], partial=False)
    for key in ("wakes", *att.DERIVED_FIELDS):
        assert row[key] == want[key], key
    assert row["actual_wakes"] == 1 and row["actual_turns"] == 40
    assert row["actual_wall_clock_min"] == 30
    assert row["actual_cost_usd"] == before["actual_cost_usd"]     # unchanged
    assert row.get("actuals_partial") == before.get("actuals_partial")
    assert proj.lines()[:n] == proj.lines()[:n] and len(proj.lines()) == n + 1


def test_repair_on_a_row_with_only_unanswered_entries_unsets_the_actuals(proj):
    setup(proj, consumed_at="2026-12-17T01:00:00Z")
    legacy_refused(proj, 0)
    legacy_refused(proj, 1)
    before = proj.row(D1)
    assert before["actual_wakes"] == 2 and before["actuals_partial"] is True
    run_repair(proj)
    row = proj.row(D1)
    for key in ("wakes", *att.DERIVED_FIELDS):
        assert key not in row, key
    assert row["actuals_partial"] is True                  # M3: not changed
    assert proj.lines()[-1]["unset"] and "wakes" in proj.lines()[-1]["unset"]


def test_second_repair_run_writes_no_line_and_changes_no_row(proj):
    setup(proj)
    legacy_refused(proj, 0)
    answered_wake(proj, 1)
    run_repair(proj)
    rows, n = all_rows(proj.db), len(proj.lines())
    res = run_repair(proj)
    assert res["rows"] == [] and res["entries_removed"] == 0
    assert all_rows(proj.db) == rows and len(proj.lines()) == n


def test_repair_dry_run_writes_nothing_and_says_what_it_would_do(proj):
    setup(proj)
    legacy_refused(proj, 0)
    answered_wake(proj, 1)
    rows, n = all_rows(proj.db), len(proj.lines())
    res = run_repair(proj, dry_run=True)
    assert res["dry_run"] is True and res["entries_removed"] == 1
    assert res["rows"] == [{"id": D1, "removed": [wid(0)], "entries_left": 1, "unset": False}]
    assert all_rows(proj.db) == rows and len(proj.lines()) == n


def test_repair_leaves_an_entry_with_no_transcript_and_a_derived_entry(proj):
    setup(proj)
    wake(proj, 0, answered=None, cost=0.0, turns=1)        # no transcript written
    legacy_refused(proj, 1)
    with sqlite3.connect(proj.db) as c:                    # a Threads backfill entry
        ex = proj.row(D1)
        ex["wakes"].append({"wake_id": wid(50), "derived": True, "cost_usd": 0.0,
                            "turns": 0, "wall_clock_min": 0})
        c.execute("UPDATE scry__doc SET extras = ? WHERE id = ?", (json.dumps(ex), D1))
    seed_ledgers(proj.db, proj.tracks)
    transcript(proj, wid(50), INIT, SDK_MADE, RESULT)
    res = run_repair(proj)
    assert res["no_transcript"] == [{"id": D1, "wake_id": wid(0)}]
    assert res["rows"][0]["removed"] == [wid(1)]
    assert [w["wake_id"] for w in proj.row(D1)["wakes"]] == [wid(0), wid(50)]


def test_repair_edits_no_earlier_line_and_deletes_no_wake_directory(proj):
    setup(proj)
    legacy_refused(proj, 0)
    answered_wake(proj, 1)
    path = proj.tracks / TRACK / "state" / rl.LEDGER_NAME
    before = path.read_text()
    run_repair(proj)
    assert path.read_text().startswith(before)
    assert (proj.root / "wakes" / TRACK / wid(0) / "transcript.jsonl").is_file()


def test_rebuild_from_the_ledgers_alone_gives_the_repaired_row(proj):
    setup(proj)
    legacy_refused(proj, 0)
    answered_wake(proj, 1)
    legacy_refused(proj, 40)
    run_repair(proj)
    assert rl.verify_ledgers(proj.tracks)["gaps"] == []
    assert proj.row(D1)["actual_wakes"] == 1


def test_first_entry_after_a_repair_is_not_partial(proj):
    """A10.2 end to end: lines written before A9, then the repair, then
    the first answered wake."""
    setup(proj, consumed_at=consumed(0))
    legacy_refused(proj, 0)
    legacy_refused(proj, 1)
    run_repair(proj)
    assert "actuals_partial" not in proj.row(D1)
    wake(proj, 3)
    row = proj.row(D1)
    assert row["actual_wakes"] == 1 and "actuals_partial" not in row


# ---- M6: the entry of a wake that ran rule A9 at its end is left ----------------
# A wake's transcript.jsonl holds its last attempt only. A wake that got
# model responses, started its session again and was refused in the last
# attempt has an entry (A9 at its end saw every attempt) and a transcript
# that holds only the SDK's message.


def restarted_then_refused(proj, minute: int, version: str | None) -> None:
    wake(proj, minute, answered=True, cost=2.5, turns=40, minutes=30, version=version)
    transcript(proj, wid(minute), INIT, SDK_MADE, RESULT)


@pytest.mark.parametrize("version", ["0.10.212", "0.10.213", "0.11.0", "1.0.0", "v0.10.300"])
def test_m6_repair_leaves_the_entry_of_a_wake_that_ran_a9_at_its_end(proj, version):
    setup(proj)
    restarted_then_refused(proj, 1, version)
    before, n = proj.row(D1), len(proj.lines())
    assert before["actual_wakes"] == 1 and before["actual_turns"] == 40.0
    assert before["actual_wall_clock_min"] == 30.0 and before["actual_cost_usd"] == 2.5
    for dry in (True, False):
        res = run_repair(proj, dry_run=dry)
        assert res["rows"] == [] and res["entries_removed"] == 0 and res["no_transcript"] == []
    assert proj.row(D1) == before
    assert len(proj.lines()) == n                     # no line was written


def test_m6_an_a9_entry_with_no_transcript_is_left_and_not_listed(proj):
    setup(proj)
    wake(proj, 1, answered=True, cost=2.5, turns=40, minutes=30, version="0.10.212")
    before = proj.row(D1)
    res = run_repair(proj)
    assert res["rows"] == [] and res["no_transcript"] == []
    assert proj.row(D1) == before


@pytest.mark.parametrize("version", ["0.10.211", "0.10.200", "0.9.999"])
def test_m6_an_entry_from_before_a9_with_the_same_transcript_is_taken_out_as_today(proj, version):
    setup(proj)
    restarted_then_refused(proj, 1, version)
    res = run_repair(proj)
    assert res["entries_removed"] == 1
    assert [r["id"] for r in res["rows"]] == [D1]
    row = proj.row(D1)
    assert not row.get("wakes") and "actual_wakes" not in row and "actual_cost_usd" not in row


@pytest.mark.parametrize("version", [None, "", "unknown", "abc1234", "0.10", "0.10.212.dev1"])
def test_m6_an_entry_the_repair_cannot_tell_is_judged_by_its_transcript(proj, version):
    setup(proj)
    # Two wakes with the same unreadable version: one transcript holds only
    # the SDK's message, the other a response from a model.
    wake(proj, 1, answered=True, cost=2.5, turns=40, minutes=30, version=version)
    transcript(proj, wid(1), INIT, SDK_MADE, RESULT)
    wake(proj, 40, answered=True, cost=1.5, turns=7, minutes=5, version=version)
    transcript(proj, wid(40), INIT, FROM_MODEL, RESULT)
    res = run_repair(proj)
    assert res["entries_removed"] == 1
    assert res["rows"][0]["id"] == D1
    row = proj.row(D1)
    assert [w["wake_id"] for w in row["wakes"]] == [wid(40)]
    assert row["actual_wakes"] == 1 and row["actual_cost_usd"] == 1.5


def test_m6_ran_a9_reads_three_numbers_and_nothing_else():
    assert rep.ran_a9({"reflect_version": "0.10.212"}) is True
    assert rep.ran_a9({"reflect_version": " v0.10.212 "}) is True
    assert rep.ran_a9({"reflect_version": "0.10.211"}) is False
    assert rep.ran_a9({"reflect_version": "0.2.999"}) is False
    assert rep.ran_a9({"reflect_version": 10}) is False
    assert rep.ran_a9({}) is False
