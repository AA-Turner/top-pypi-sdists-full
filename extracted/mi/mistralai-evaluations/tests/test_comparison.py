import warnings
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mistralai.evaluations import (
    ComparisonGateFailedError,
    ComparisonGateInconclusiveError,
    ComparisonReport,
    ComparisonWorkLimitExceededError,
    EvaluationRunNotInEvaluationError,
    EvaluationRunResponse,
    ObservabilityAPIError,
)
from mistralai.evaluations._managers import _EvaluationManager
from mistralai.evaluations.models import EvaluationRun


def _make_manager(console_base_url: str | None = "https://console.mistral.ai") -> tuple[_EvaluationManager, MagicMock]:
    with patch("mistralai.evaluations._managers._ObservabilityAPI") as mock_obs:
        mock_api = MagicMock()
        mock_api.console_base_url = console_base_url
        mock_obs.from_client.return_value = mock_api
        manager = _EvaluationManager(MagicMock())
    return manager, mock_api


def _run(run_id: str, name: str, *, failed: int | None = 0) -> dict[str, Any]:
    return {
        "id": run_id,
        "name": name,
        "status": "completed",
        "tags": ["nightly"],
        "created_at": "2026-11-30T10:00:00Z",
        "record_count": 57,
        "failed_record_count": failed,
        "num_generations": 1,
    }


def _metric(
    evaluator: str,
    statistic: str,
    *,
    counts_in_gate: bool = True,
    verdict: str = "no_detected_difference",
    baseline: float | None = 0.5,
    candidate: float | None = 0.5,
    delta: float | None = 0.0,
    pairs: int = 57,
    **extra: Any,
) -> dict[str, Any]:
    return {
        "id": {"evaluator": evaluator, "statistic": statistic},
        "counts_in_gate": counts_in_gate,
        "direction": "maximize",
        "baseline": baseline,
        "candidate": candidate,
        "delta": delta,
        "verdict": verdict,
        "evidence": {"method": "mcnemar_exact", "pairs": pairs, "p_value": 0.03, "adjusted_p_value": 0.03},
        "excluded": {"errors": 0, "new_errors": 0, "unscored": 0},
        "message": f"{evaluator} {statistic}",
        **extra,
    }


def _candidate(run_id: str, name: str, decision: str, *, reasons: list[dict[str, Any]] | None = None) -> dict:
    return {
        "run": _run(run_id, name, failed=4),
        "summary": f"{name} summary.",
        "gate": {"decision": decision, "reasons": reasons or []},
        "comparability": [],
        "records": {
            "matched": 57,
            "content_changed": 1,
            "content_unknown": 0,
            "ambiguous": 0,
            "only_in_baseline": 0,
            "only_in_candidate": 2,
        },
        "metrics": [_metric("correctness", "avg")],
    }


_WORSE_REASON = {
    "code": "metric_worse",
    "metric_id": {"evaluator": "actionability", "statistic": "pass"},
    "message": "actionability: 6 records go from pass to fail.",
}


def _response(*candidates: dict[str, Any], **extra: Any) -> dict[str, Any]:
    return {"baseline": _run("run-41", "Run #41"), "candidates": list(candidates), **extra}


def _report(*candidates: dict[str, Any]) -> ComparisonReport:
    return ComparisonReport.model_validate(_response(*candidates))


def _search_response(evaluation_slug: str = "support-tickets", project_slug: str = "support") -> dict[str, Any]:
    return {
        "runs": {
            "count": 1,
            "results": [
                {
                    "id": "run-41",
                    "evaluation": {"id": "e", "name": "Support", "slug": evaluation_slug},
                    "project": {"id": "p", "name": "Support", "slug": project_slug},
                }
            ],
        }
    }


def _wire(mock_api: MagicMock, *, compare: dict[str, Any] | Exception) -> None:
    async def post(path: str, payload: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        if path.startswith("/evaluation-runs_v2/search"):
            return _search_response()
        if isinstance(compare, Exception):
            raise compare
        return compare

    mock_api.post = AsyncMock(side_effect=post)


class TestCompare:
    @pytest.mark.asyncio
    async def test_reads_the_report_of_the_baseline_evaluation(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, compare=_response(_candidate("run-43", "Run #43", "pass")))

        report = await manager.compare(baseline="run-41", candidates=["run-43"])

        compare_call = mock_api.post.await_args_list[1]
        assert compare_call.args == (
            "/evaluations_v2/support-tickets/runs/compare",
            {"baseline_run_id": "run-41", "candidate_run_ids": ["run-43"]},
        )
        search_call = mock_api.post.await_args_list[0]
        assert search_call.args[1] == {"run_ids": ["run-41"]}
        assert report.baseline.name == "Run #41"
        assert report.candidate("run-43").gate.decision == "pass"
        assert report.url == (
            "https://console.mistral.ai/observability/projects/support/evaluations/support-tickets"
            "?compare=run-41,run-43"
        )

    @pytest.mark.asyncio
    async def test_accepts_runs_and_run_responses(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, compare=_response(_candidate("run-42", "Run #42", "pass"), _candidate("run-43", "", "pass")))
        uploaded = EvaluationRun(dataset=[], task=lambda record: None, evaluators=[])
        uploaded.run_id = "run-42"
        response = EvaluationRunResponse(id="run-43", name="Run #43", evaluators=[])

        await manager.compare(baseline="run-41", candidates=[uploaded, response])

        assert mock_api.post.await_args_list[1].args[1]["candidate_run_ids"] == ["run-42", "run-43"]

    @pytest.mark.asyncio
    async def test_share_context_when_the_api_returns_the_ids(self) -> None:
        manager, mock_api = _make_manager()
        _wire(
            mock_api,
            compare=_response(_candidate("run-43", "Run #43", "pass"), organization_id="org", workspace_id="ws"),
        )

        report = await manager.compare(baseline="run-41", candidates=["run-43"])

        assert report.url is not None
        assert report.url.endswith(
            "?compare=run-41,run-43&shareContext=%7B%22organizationId%22%3A%22org%22%2C%22workspaceId%22%3A%22ws%22%7D"
        )

    @pytest.mark.asyncio
    async def test_no_url_without_console(self) -> None:
        manager, mock_api = _make_manager(console_base_url=None)
        _wire(mock_api, compare=_response(_candidate("run-43", "Run #43", "pass")))

        report = await manager.compare(baseline="run-41", candidates=["run-43"])

        assert report.url is None

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("baseline", "candidates", "match"),
        [
            ("run-41", [], "at least one candidate"),
            ("run-41", [f"run-{i}" for i in range(11)], "at most 10 candidates"),
            ("run-41", ["run-43", "run-43"], "same run twice"),
            ("run-41", ["run-41"], "both the baseline and a candidate"),
        ],
    )
    async def test_rejects_invalid_runs_before_calling(self, baseline: str, candidates: list[str], match: str) -> None:
        manager, mock_api = _make_manager()
        mock_api.post = AsyncMock()

        with pytest.raises(ValueError, match=match):
            await manager.compare(baseline=baseline, candidates=candidates)
        mock_api.post.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_rejects_a_single_run_id_as_candidates(self) -> None:
        manager, mock_api = _make_manager()
        mock_api.post = AsyncMock()

        with pytest.raises(TypeError, match="not a single run id"):
            await manager.compare(baseline="run-41", candidates="run-43")
        mock_api.post.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_rejects_a_run_that_was_not_uploaded(self) -> None:
        manager, _ = _make_manager()
        local_run = EvaluationRun(dataset=[], task=lambda record: None, evaluators=[])

        with pytest.raises(ValueError, match="not uploaded"):
            await manager.compare(baseline="run-41", candidates=[local_run])

    @pytest.mark.asyncio
    async def test_unknown_baseline(self) -> None:
        manager, mock_api = _make_manager()
        mock_api.post = AsyncMock(return_value={"runs": {"count": 0, "results": []}})

        with pytest.raises(ObservabilityAPIError, match="Baseline run 'run-41' was not found") as error:
            await manager.compare(baseline="run-41", candidates=["run-43"])
        assert error.value.status_code == 404

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        ("error_code", "error_cls", "match"),
        [
            (
                "EVALUATION_RUN_NOT_IN_EVALUATION",
                EvaluationRunNotInEvaluationError,
                "Runs not in evaluation: run-43. Compare runs of the baseline's evaluation 'support-tickets'",
            ),
            ("COMPARISON_WORK_LIMIT_EXCEEDED", ComparisonWorkLimitExceededError, "fewer candidates"),
        ],
    )
    async def test_typed_errors(self, error_code: str, error_cls: type[ObservabilityAPIError], match: str) -> None:
        manager, mock_api = _make_manager()
        _wire(
            mock_api,
            compare=ObservabilityAPIError("Runs not in evaluation: run-43.", status_code=422, error_code=error_code),
        )

        with pytest.raises(error_cls, match=match) as error:
            await manager.compare(baseline="run-41", candidates=["run-43"])
        assert error.value.error_code == error_code
        assert isinstance(error.value, ObservabilityAPIError)

    @pytest.mark.asyncio
    async def test_other_errors_pass_through(self) -> None:
        manager, mock_api = _make_manager()
        original = ObservabilityAPIError("boom", status_code=500)
        _wire(mock_api, compare=original)

        with pytest.raises(ObservabilityAPIError) as error:
            await manager.compare(baseline="run-41", candidates=["run-43"])
        assert error.value is original


class TestReport:
    def test_tolerates_unknown_codes_and_fields(self) -> None:
        candidate = _candidate("run-43", "Run #43", "pass")
        candidate["metrics"] = [_metric("correctness", "avg", verdict="some_future_verdict", future_field=1)]
        candidate["comparability"] = [{"code": "some_future_check", "message": "Something new."}]

        report = _report(candidate)

        assert report.candidates[0].metrics[0].verdict == "some_future_verdict"

    def test_unknown_candidate(self) -> None:
        with pytest.raises(KeyError, match="run-99"):
            _report(_candidate("run-43", "Run #43", "pass")).candidate("run-99")


class TestDecision:
    @pytest.mark.parametrize(
        ("decisions", "expected"),
        [
            (["pass"], "pass"),
            (["pass", "pass"], "pass"),
            (["pass", "inconclusive"], "inconclusive"),
            (["inconclusive", "fail", "pass"], "fail"),
        ],
    )
    def test_is_the_worst_candidate_decision(self, decisions: list[str], expected: str) -> None:
        report = _report(*(_candidate(f"run-{i}", f"Run #{i}", d) for i, d in enumerate(decisions)))

        assert report.decision == expected

    def test_is_not_serialized(self) -> None:
        assert "decision" not in _report(_candidate("run-43", "Run #43", "fail")).model_dump()


class TestRaiseForGate:
    def test_pass_does_not_raise(self) -> None:
        _report(_candidate("run-43", "Run #43", "pass")).raise_for_gate()

    def test_fail_raises_with_reasons(self) -> None:
        report = _report(
            _candidate("run-42", "Run #42", "pass"),
            _candidate("run-43", "Run #43", "fail", reasons=[_WORSE_REASON]),
        )

        expected = "Run #43 failed: Run #43 summary.\n- actionability"
        with pytest.raises(ComparisonGateFailedError, match=expected) as error:
            report.raise_for_gate()
        assert error.value.candidate.run.id == "run-43"
        assert error.value.decision == "fail"
        assert error.value.reasons[0].code == "metric_worse"
        assert error.value.reasons[0].metric_id is not None
        assert error.value.reasons[0].metric_id.evaluator == "actionability"

    def test_fail_wins_over_inconclusive(self) -> None:
        report = _report(
            _candidate("run-42", "Run #42", "inconclusive"),
            _candidate("run-43", "Run #43", "fail", reasons=[_WORSE_REASON]),
        )

        with pytest.raises(ComparisonGateFailedError):
            report.raise_for_gate(allow_inconclusive=True)

    def test_inconclusive_raises_by_default(self) -> None:
        reason = {"code": "nothing_tested", "message": "No metric of the gate could be tested."}
        report = _report(_candidate("run-43", "Run #43", "inconclusive", reasons=[reason]))

        with pytest.raises(ComparisonGateInconclusiveError, match="nothing_tested|could be tested") as error:
            report.raise_for_gate()
        assert error.value.reasons[0].code == "nothing_tested"

    def test_inconclusive_allowed_warns(self) -> None:
        report = _report(_candidate("run-43", "Run #43", "inconclusive"))

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            report.raise_for_gate(allow_inconclusive=True)
        assert "Run #43 is inconclusive" in str(caught[0].message)


class TestToMarkdown:
    def test_renders_verdict_tables_goals_and_records(self) -> None:
        candidate = _candidate("run-43", "Run #43", "fail", reasons=[_WORSE_REASON])
        rules = [{"statistic": "avg", "operator": "gte", "value": 0.9}]
        candidate["metrics"] = [
            _metric(
                "actionability",
                "pass",
                verdict="worse",
                baseline=0.91,
                candidate=0.81,
                delta=-0.10,
                flips={"pass_to_fail": 6, "fail_to_pass": 0},
                goal={
                    "scope": "whole_run",
                    "baseline": {"met": True, "rules": rules},
                    "candidate": {"met": False, "rules": rules},
                },
            ),
            _metric("tone", "avg", verdict="not_enough_data", pairs=4, baseline=0.7, candidate=0.75, delta=0.05),
            _metric("correctness", "pass_at_3", verdict="not_tested", baseline=0.8, candidate=0.9, delta=0.1),
            _metric("cost_usd", "avg", counts_in_gate=False, baseline=0.012, candidate=0.031, delta=0.019),
            _metric(
                "latency_ms",
                "avg",
                counts_in_gate=False,
                verdict="worse",
                baseline=900,
                candidate=1200,
                delta=300,
                evidence={"method": "t_test", "pairs": 57, "p_value": 0.004, "adjusted_p_value": None},
            ),
        ]
        candidate["comparability"] = [{"code": "error_rate_high", "message": "7% of Run #43 records failed."}]
        report = ComparisonReport.model_validate({**_response(candidate), "url": "https://studio/compare"})

        markdown = report.to_markdown()

        assert markdown.startswith("# Comparison against Run #41\n\n[Open in AI Studio](https://studio/compare)\n")
        assert "## Run #43 vs Run #41" in markdown
        assert "**Verdict: Fail.** Run #43 summary." in markdown
        assert "- actionability: 6 records go from pass to fail." in markdown
        assert "> ⚠️ 7% of Run #43 records failed." in markdown
        assert (
            "| actionability · pass | 91.0% | 81.0% | -10.0 pts | Worse (p = 0.03, 6 pass → fail, 0 fail → pass) |"
            in (markdown)
        )
        assert "| tone · avg | 0.7 | 0.75 | +0.05 | Not enough data (4 pairs) |" in markdown
        assert "| correctness · pass_at_3 | 80.0% | 90.0% | +10.0 pts | Not tested |" in markdown
        not_counted = markdown.index("**Not counted in the verdict**")
        assert markdown.index("| cost_usd · avg | 0.012 | 0.031 | +0.019 | No detected difference |") > not_counted
        assert "| latency_ms · avg | 900 | 1200 | +300 | Worse (p = 0.004) |" in markdown
        assert "- actionability: avg ≥ 0.9. Run #41: met. Run #43: not met." in markdown
        assert (
            "Records: 57 records compared, 1 set aside, 2 only in Run #43. Failed records: Run #41 0, Run #43 4."
            in (markdown)
        )
        assert "Mixed" not in markdown

    def test_pass_lists_no_reasons(self) -> None:
        candidate = _candidate("run-43", "Run #43", "pass", reasons=[{"code": "no_proven_regression", "message": "x"}])

        markdown = _report(candidate).to_markdown()

        assert "**Verdict: Pass.**" in markdown
        assert "- x" not in markdown

    def test_escapes_pipes_in_names(self) -> None:
        candidate = _candidate("run-43", "a|b", "pass")

        assert "## a\\|b vs Run #41" in _report(candidate).to_markdown()
