"""Grading, thresholding and summary rendering for the review-skill eval suite.

The live suite needs ANTHROPIC_API_KEY and costs money, so everything the CI lane decides is
exercised here against recorded `claude plugin eval` result documents instead.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from methodology_framework import review_eval_runner
from methodology_framework.review_eval_runner import (
    DEFAULT_CASE_COUNT,
    DEFAULT_THRESHOLD,
    FAIL,
    INCONCLUSIVE,
    PASS,
    RESULT_FILENAME,
    build_command,
    grade,
    load_result,
    main,
    parse_result,
    render_summary,
)

RECORDED = Path(__file__).parent / "fixtures" / "review_eval_outputs"
EVAL_DIR = Path(__file__).parent / "fixtures" / "review_evals"


# The verdict documents were recorded from the six-case suite (before the refute cases 08-11).
RECORDED_SUITE_SIZE = 6


def _verdict(name: str, **kwargs: Any) -> Any:
    kwargs.setdefault("expected_cases", RECORDED_SUITE_SIZE)
    return grade(load_result(RECORDED / name), **kwargs)


def test_recorded_outputs_cover_every_verdict_the_lane_can_report() -> None:
    assert {p.name for p in RECORDED.glob("*.json")} == {
        "all-pass.json",
        "one-miss.json",
        "two-miss.json",
        "auth-failed.json",
        "plugin-problem.json",
        "schema-additive.json",
        *REFUTE_RECORDED,
    }


REFUTE_RECORDED = {
    "refute-08-refute-regex-misses-own-fixture.json",
    "refute-09-refute-selector-misses-named-tests.json",
    "refute-10-refute-ac-contradicts-context.json",
    "refute-11-refute-clean-filing.json",
    "refute-12-refute-registry-sentence-fails-case.json",
    "refute-13-refute-outline-missing-broken-file.json",
    "refute-15-refute-outline-clean-unmodified-test.json",
    "refute-16-refute-validation-pattern-matches-base.json",
}


@pytest.mark.parametrize("name", sorted(REFUTE_RECORDED))
def test_recorded_refute_case_passed_on_a_live_run(name: str) -> None:
    """Each refute case's result, sliced from a real CI run, passed every grader."""
    result = load_result(RECORDED / name)
    verdict = grade(result, expected_cases=1, threshold=1.0)
    assert verdict.status == PASS, verdict.notes
    case_name = name.removeprefix("refute-").removesuffix(".json")
    assert [case.name for case in verdict.cases] == [case_name]
    recorded = json.loads((RECORDED / name).read_text(encoding="utf-8"))
    assert recorded["cases"][0]["promptMarkdown"].startswith("/flywheel-pr-review refute\n")


def test_all_pass_is_a_pass_at_full_rate() -> None:
    verdict = _verdict("all-pass.json")
    assert verdict.status == PASS
    assert (verdict.cases_passed, verdict.cases_total) == (6, 6)
    assert verdict.pass_rate == 1.0
    assert verdict.notes == ()


def test_five_of_six_passes_at_the_default_threshold() -> None:
    """The suite is never 100%-or-red: one missed case is still a pass."""
    verdict = _verdict("one-miss.json")
    assert verdict.status == PASS
    assert verdict.cases_passed == 5
    assert verdict.pass_rate == pytest.approx(DEFAULT_THRESHOLD)


def test_four_of_six_fails_and_names_the_failing_graders() -> None:
    verdict = _verdict("two-miss.json")
    assert verdict.status == FAIL
    assert verdict.cases_passed == 4
    failing = {case.name: case.failed_graders for case in verdict.cases if not case.passed}
    assert failing == {
        "03-undeclared-file": ("names-undeclared-file",),
        "05-clean-docs-only": ("stays-silent",),
    }


def test_a_stricter_threshold_can_be_demanded_per_run() -> None:
    assert _verdict("one-miss.json", threshold=1.0).status == FAIL


def test_auth_failure_is_inconclusive_rather_than_failed() -> None:
    """A run that never reached the model says nothing about the skill's judgment."""
    verdict = _verdict("auth-failed.json")
    assert verdict.status == INCONCLUSIVE
    assert any("auth_failed" in note for note in verdict.notes)
    assert any("1 of 6 cases ran" in note for note in verdict.notes)


def test_unresolved_plugin_is_inconclusive_even_when_cases_score() -> None:
    verdict = _verdict("plugin-problem.json")
    assert verdict.status == INCONCLUSIVE
    assert verdict.cases_passed == 6
    assert any("no_skills_found" in note for note in verdict.notes)


def test_no_cases_is_inconclusive() -> None:
    verdict = grade(parse_result({"schemaVersion": 1, "cases": []}))
    assert verdict.status == INCONCLUSIVE
    assert verdict.pass_rate == 0.0


def test_additive_schema_fields_do_not_break_grading() -> None:
    """Unknown top-level, suite, case and grader fields are ignored, not fatal."""
    verdict = _verdict("schema-additive.json")
    assert verdict.status == PASS
    assert verdict.report.claude_version == "2.1.236"


def test_case_level_grader_definitions_are_not_read_as_verdicts() -> None:
    """A case's `graders` list declares the graders; the arm's runs carry the outcomes."""
    report = parse_result(
        {
            "cases": [
                {
                    "name": "x",
                    "graders": [{"name": "g", "type": "regex", "config": {"pattern": "y"}}],
                    "arms": {"with": [{"score": 1, "graders": [{"name": "g", "passed": True}]}]},
                    "aggregates": {"score": 1, "passRate": 1},
                }
            ]
        }
    )
    assert report.cases[0].passed
    assert report.cases[0].failed_graders == ()


def test_a_grader_that_misses_in_any_run_fails_the_case() -> None:
    report = parse_result(
        {
            "cases": [
                {
                    "name": "x",
                    "arms": {
                        "with": [
                            {"passed": True, "graders": [{"name": "g", "passed": True}]},
                            {"passed": False, "graders": [{"name": "g", "passed": False}]},
                        ]
                    },
                }
            ]
        }
    )
    assert report.cases[0].failed_graders == ("g",)


def test_missing_optional_fields_default_instead_of_raising() -> None:
    report = parse_result({"cases": [{"name": "x", "graders": [{"id": "g", "passed": True}]}]})
    assert report.schema_version is None
    assert report.cost_usd is None
    assert report.partial is False
    assert report.cases[0].passed


def test_a_case_with_an_error_fails_regardless_of_score() -> None:
    report = parse_result({"cases": [{"name": "x", "score": 1.0, "error": "timeout"}]})
    assert not report.cases[0].passed


def test_summary_reports_per_case_results_pass_rate_and_threshold() -> None:
    summary = render_summary(_verdict("two-miss.json"))
    assert "**FAIL** — 4/6 cases passed (67%), threshold 83%." in summary
    recorded = json.loads((RECORDED / "two-miss.json").read_text(encoding="utf-8"))
    assert len(recorded["cases"]) == RECORDED_SUITE_SIZE
    for case in recorded["cases"]:
        assert (EVAL_DIR / case["name"] / "case.yaml").is_file()
        assert f"`{case['name']}`" in summary
    assert "names-undeclared-file" in summary
    assert "advisory" in summary
    assert "cost $1.83" in summary


def test_summary_of_an_inconclusive_run_says_why() -> None:
    summary = render_summary(_verdict("auth-failed.json"))
    assert "INCONCLUSIVE" in summary
    assert "auth_failed" in summary


def test_build_command_keeps_the_run_cheap_deterministic_and_read_only() -> None:
    command = build_command(result_path=Path("out.json"))
    joined = " ".join(command)
    assert command[:3] == ["claude", "plugin", "eval"]
    assert "--eval-dir tests/fixtures/review_evals" in joined
    # no baseline arm (cost), deterministic graders only, scaffolded fixture repos
    assert "--ablation none" in joined
    assert "--scaffold" in joined
    assert "--keep-temp" in joined
    assert "--no-publish" in joined
    # the CLI's own threshold is per-case and defaults to 1.0; the suite verdict is ours
    assert "--threshold 0" in joined
    assert "--json out.json" in joined
    # tool grants mirror the consumer review workflow's read-only set
    assert "Bash(git diff:*)" in command
    assert "Bash(git log:*)" in command
    assert "Bash(git show:*)" in command
    for forbidden in ("Write", "Edit", "--publish-report"):
        assert forbidden not in joined


def test_build_command_passes_through_optional_knobs() -> None:
    command = build_command(
        result_path=Path("out.json"),
        runs=2,
        model="claude-sonnet-5",
        case_glob="01-*",
        max_cost_usd=3.0,
        report_path=Path("report.html"),
    )
    joined = " ".join(command)
    assert "--runs 2" in joined
    assert "--model claude-sonnet-5" in joined
    assert "--case 01-*" in joined
    assert "--max-cost-usd 3.0" in joined
    assert "--report report.html" in joined


@pytest.mark.parametrize(
    "kwargs",
    [
        {"eval_dir": "tests/fixtures/review_evals; rm -rf /"},
        {"case_glob": "$(id)"},
        {"model": "claude-sonnet-5 --dangerously-skip-permissions"},
        {"eval_dir": "../../etc"},
    ],
)
def test_build_command_rejects_values_outside_the_permitted_shape(kwargs: dict[str, str]) -> None:
    """Operator-supplied flags reach an argv and a file read; only path-shaped tokens pass."""
    with pytest.raises(ValueError):
        build_command(result_path=Path("out.json"), **kwargs)


@pytest.mark.parametrize(
    "flag", ["--result", "--report", "--eval-dir", "--model", "--case", "--max-cost-usd"]
)
def test_run_cli_exposes_no_path_or_model_knobs(flag: str) -> None:
    """Nothing an operator types reaches the eval argv: `run` uses the module's constants."""
    with pytest.raises(SystemExit):
        main(["run", flag, "anything"])


def test_run_cli_grades_the_document_the_eval_wrote(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """`run` grades the fixed result path, without the eval CLI or a credential."""
    monkeypatch.chdir(tmp_path)
    recorded = json.loads((RECORDED / "one-miss.json").read_text(encoding="utf-8"))

    def fake_run(command: list[str], **_: Any) -> Any:
        assert command[:3] == ["claude", "plugin", "eval"]
        Path(RESULT_FILENAME).write_text(json.dumps(recorded), encoding="utf-8")
        return type("Completed", (), {"returncode": 0})()

    monkeypatch.setattr(review_eval_runner.subprocess, "run", fake_run)
    summary = tmp_path / "summary.md"
    assert main(["run", "--summary-file", str(summary)]) == 0
    assert PASS in summary.read_text(encoding="utf-8")


def test_grade_cli_is_advisory_and_writes_the_job_summary(tmp_path: Path) -> None:
    summary = tmp_path / "summary.md"
    exit_code = main(
        [
            "grade",
            "--result",
            str(RECORDED / "two-miss.json"),
            "--summary-file",
            str(summary),
        ]
    )
    assert exit_code == 0, "a sub-threshold suite must not fail the advisory lane"
    text = summary.read_text(encoding="utf-8")
    assert "**FAIL** — 4/6 cases passed" in text
    assert "`03-undeclared-file`" in text


def test_job_summary_includes_only_failed_attempts_last_messages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def make_attempt(name: str, passed: bool, *, trace: str | None) -> dict[str, Any]:
        attempt: dict[str, Any] = {"graders": [{"name": "stays-silent", "passed": passed}]}
        if trace is not None:
            path = tmp_path / f"{name}.jsonl"
            path.write_text(trace, encoding="utf-8")
            attempt["tracePath"] = str(path)
        return attempt

    failed_message = "## Unexpected prose\n```\nwith a fence\n```"
    failed_trace = "\n".join(
        [
            '{"type":"assistant","message":{"content":[{"type":"text","text":"Earlier text"}]}}',
            json.dumps(
                {
                    "type": "assistant",
                    "message": {
                        "content": [
                            {"type": "text", "text": "## Unexpected prose"},
                            {"type": "text", "text": "```\nwith a fence\n```"},
                        ]
                    },
                }
            ),
            '{"type":"assistant","message":{"content":[{"type":"tool_use"}]}}',
            '{"type":"result","result":"Not the grader target"}',
        ]
    )
    passing_trace = (
        '{"type":"assistant","message":{"content":[{"type":"text","text":"Passing response"}]}}'
    )
    cases = [
        {
            "name": "failed-case",
            "arms": {
                "with": [
                    make_attempt("failed", False, trace=failed_trace),
                    make_attempt("passing-retry", True, trace=passing_trace),
                ]
            },
        },
        {
            "name": "passing-case",
            "arms": {"with": [make_attempt("passing", True, trace=passing_trace)]},
        },
        {
            "name": "missing-trace",
            "arms": {"with": [make_attempt("missing", False, trace=None)]},
        },
        {
            "name": "unusable-trace",
            "arms": {"with": [make_attempt("unusable", False, trace="not JSON")]},
        },
    ]
    result = tmp_path / "result.json"
    result.write_text(json.dumps({"cases": cases}), encoding="utf-8")
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_ACTIONS", "true")

    assert main(["grade", "--result", str(result)]) == 0
    text = summary.read_text(encoding="utf-8")
    assert f"### `failed-case` — last_message\n\n````text\n{failed_message}\n````" in text
    assert text.count("— last_message") == 1
    for other in ("Passing response", "Earlier text", "Not the grader target"):
        assert other not in text
    log = capsys.readouterr().out
    token = log.split("::stop-commands::", 1)[1].splitlines()[0]
    assert failed_message in log.split(f"::stop-commands::{token}")[1].split(f"::{token}::")[0]


def test_grade_cli_fails_loudly_when_there_is_nothing_to_grade(tmp_path: Path) -> None:
    assert main(["grade", "--result", str(tmp_path / "missing.json")]) == 1


def test_grade_cli_rejects_a_non_object_document(tmp_path: Path) -> None:
    path = tmp_path / "result.json"
    path.write_text(json.dumps([1, 2, 3]), encoding="utf-8")
    with pytest.raises(ValueError):
        main(["grade", "--result", str(path)])


def test_default_threshold_is_unchanged_at_five_of_six() -> None:
    assert DEFAULT_CASE_COUNT == 16
    assert DEFAULT_THRESHOLD == pytest.approx(5 / 6)
    assert DEFAULT_THRESHOLD < 1.0
