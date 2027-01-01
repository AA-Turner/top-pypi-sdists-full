"""A scanner that finds something and also cannot finish: both facts are kept.

Ported from the third review's independent cases (review round 4, finding 4), with the
controls it asks for. Nothing here imports code from later PRs.
"""

import json
from typing import Any, cast

import pytest

from lazaret_ml.bench import harness
from lazaret_ml.hub.source import parse_model_ref
from lazaret_ml.runs import Check, Mode, Reason, RunState, Status, new_run
from lazaret_ml.steps.scan import _scanner_outcome
from lazaret_ml.steps.scanners import Finding, Level, ScanReport

ATTACK = {"id": "sample", "class": "pickle code execution", "defence": "block"}


def report(name: str, findings: list[tuple[str, str]], errors: list[str]) -> ScanReport:
    made = ScanReport(
        name,
        "1",
        [Finding(name, cast(Level, level), path, "example") for level, path in findings],
    )
    made.errors = list(errors)
    return made


def scanned(*reports: ScanReport, quiet: set[str] | None = None) -> RunState:
    run = new_run(parse_model_ref("bench/x"), Mode.NORMAL)
    run.step("scan").checks = [_scanner_outcome(r, quiet).check(r.scanner) for r in reports]
    return run


def facts(run: RunState) -> dict[str, Any]:
    verdict, _, _, found = harness.assess(run, ("scan",))
    return harness.outcomes(verdict, found, None)


# The review's two cases, on this PR's own API.
@pytest.mark.parametrize("level", ["warn", "fail"])
def test_finding_and_partial_scan_are_independent(level: str) -> None:
    run = scanned(report("modelaudit", [(level, "file")], ["partial scan"]))
    found = facts(run)
    assert found["scanner_error"] and found["detected"], found
    assert found["blocked_by_finding"] == (level == "fail")


@pytest.mark.parametrize(
    ("findings", "errors", "expected"),
    [
        # (detected, scanner_error, refused, blocked_by_finding)
        ([("warn", "a.bin")], [], (True, False, False, False)),
        ([("fail", "a.bin")], [], (True, False, True, True)),
        ([], ["partial scan"], (False, True, True, False)),
        ([("warn", "a.bin")], ["partial scan"], (True, True, True, False)),
        ([("fail", "a.bin")], ["partial scan"], (True, True, True, True)),
        ([("fail", "a.bin"), ("warn", "b.bin")], ["partial scan"], (True, True, True, True)),
    ],
    ids=["warning", "failure", "error", "warning+error", "failure+error", "both+error"],
)
def test_each_fact_scores_on_its_own(
    findings: list[tuple[str, str]], errors: list[str], expected: tuple[bool, ...]
) -> None:
    found = facts(scanned(report("modelaudit", findings, errors)))
    got = (found["detected"], found["scanner_error"], found["refused"])
    assert (*got, found["blocked_by_finding"]) == expected, found


def test_a_warning_beside_an_error_is_not_made_blocking() -> None:
    check = scanned(report("modelaudit", [("warn", "a.bin")], ["partial"])).step("scan").checks[0]
    assert check.status is Status.FAILED  # the error still fails the gate
    assert check.why() is Reason.SCANNER_ERROR
    assert check.reasons() == [
        (Reason.SCANNER_ERROR, Status.FAILED),
        (Reason.FINDING, Status.WARNING),
    ]
    assert "a.bin: example" in check.detail  # the warning is still reported


def test_a_failure_beside_an_error_keeps_the_error() -> None:
    check = scanned(report("modelaudit", [("fail", "a.bin")], ["partial"])).step("scan").checks[0]
    assert check.reasons() == [
        (Reason.FINDING, Status.FAILED),
        (Reason.SCANNER_ERROR, Status.FAILED),
    ]
    assert "also scanner error: partial" in check.detail


def test_a_note_on_a_file_never_promoted_stays_a_note_beside_an_error() -> None:
    run = scanned(report("modelaudit", [("warn", "args.bin")], ["partial"]), quiet={"args.bin"})
    check = run.step("scan").checks[0]
    assert check.reasons() == [(Reason.SCANNER_ERROR, Status.FAILED)]
    assert facts(run)["detected"] is False


def test_several_findings_in_one_scan_are_one_check() -> None:
    run = scanned(report("modelaudit", [("fail", "a.bin"), ("fail", "b.bin")], ["partial"]))
    check = run.step("scan").checks[0]
    assert "2 failing finding(s)" in check.detail
    sample = harness.score(run, ATTACK, None)
    assert sample["failed"] == [f"scan/modelaudit: {check.detail[: harness.DETAIL_CHARS]}"]
    summary = harness.summarise([sample])
    assert summary["attacks"] == 1 and summary["detected"] == 1  # counted once


def test_outcomes_from_different_scanners_combine() -> None:
    run = scanned(
        report("modelaudit", [("warn", "a.bin")], []),
        report("fickling", [], ["could not parse"]),
    )
    found = facts(run)
    assert found["detected"] and found["scanner_error"] and found["refused"]
    assert not found["blocked_by_finding"]
    assert harness.scanner_verdicts(run)["modelaudit"] == "flagged"
    assert harness.scanner_verdicts(run)["fickling"] == "error"


@pytest.mark.parametrize(
    ("findings", "verdict"),
    [([("warn", "a.bin")], "flagged+error"), ([("fail", "a.bin")], "blocked+error"), ([], "error")],
)
def test_per_scanner_columns_count_both_facts(
    findings: list[tuple[str, str]], verdict: str
) -> None:
    run = scanned(report("modelaudit", findings, ["partial"]))
    assert harness.scanner_verdicts(run)["modelaudit"] == verdict
    row = harness.summarise([harness.score(run, ATTACK, None)])["classes"][ATTACK["class"]]
    assert row["modelaudit"] == {"caught": int(bool(findings)), "read": 1, "errors": 1}


def test_facts_survive_storage() -> None:
    run = scanned(report("modelaudit", [("warn", "a.bin")], ["partial"]))
    again = RunState.model_validate_json(run.model_dump_json())
    assert again.step("scan").checks[0].reasons() == run.step("scan").checks[0].reasons()
    assert facts(again) == facts(run)
    # A stored sample, written and read back, still adds up.
    sample = json.loads(json.dumps(harness.score(run, ATTACK, None)))
    results = {"samples": [sample], "summary": harness.summarise([sample])}
    assert harness.check_summary(results) == []
    kinds = [(r["kind"], r["status"]) for r in sample["reasons"]]
    assert kinds == [("scanner-error", "failed"), ("finding", "warned")]


def test_a_check_stored_without_facts_reads_as_before() -> None:
    old = Check.model_validate(
        {"name": "modelaudit", "status": "failed", "detail": "scanner error: x"}
    )
    assert old.facts == []
    assert old.reasons() == [(Reason.SCANNER_ERROR, Status.FAILED)]
