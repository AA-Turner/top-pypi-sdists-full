import sys
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from mistralai.evaluations import (
    ComparedRecords,
    ComparisonReport,
    ComparisonWorkLimitExceededError,
    Evaluator,
    ObservabilityAPIError,
)
from mistralai.evaluations._managers import _EvaluationManager
from tests.test_comparison import _candidate, _make_manager, _response, _run, _search_response

RECORDS_PATH = "/evaluations_v2/support-tickets/runs/compare/records"


def _side(avg: float, *, passed: bool | None) -> dict[str, Any]:
    return {"values": {"avg": avg}, "passed": passed, "errored": False}


def _pair(record_id: str, *, delta: float = -1.0, transition: str = "pass_to_fail") -> dict[str, Any]:
    return {
        "state": "matched",
        "dataset_record_id": record_id,
        "baseline": {"id": f"b-{record_id}", "input": {"q": record_id}},
        "candidate": {"id": f"c-{record_id}", "input": {"q": record_id}},
        "evaluators": [
            {
                "evaluator": "actionability",
                "baseline": _side(1.0, passed=True),
                "candidate": _side(1.0 + delta, passed=False),
                "deltas": {"avg": delta},
                "transition": transition,
            }
        ],
    }


def _page(pairs: list[dict[str, Any]], *, next_page: bool, version: str = "v1") -> dict[str, Any]:
    return {
        "baseline": _run("run-41", "Run #41"),
        "candidate": _run("run-43", "Run #43"),
        "change_counts": {"all": 57, "worse": 7, "better": 2, "unchanged": 47, "set_aside": 1},
        "version": version,
        "pairs": {"count": 7, "results": pairs, "next": "next" if next_page else None, "previous": None},
    }


def _records(pairs: list[dict[str, Any]]) -> ComparedRecords:
    return ComparedRecords.model_validate({**_page(pairs, next_page=False), "pairs": pairs})


def _wire(mock_api: MagicMock, pages: list[dict[str, Any]] | Exception) -> None:
    remaining = pages if isinstance(pages, Exception) else list(pages)

    async def post(path: str, payload: dict[str, Any], **kwargs: Any) -> dict[str, Any]:
        if path.startswith("/evaluation-runs_v2/search"):
            return _search_response()
        if path.startswith(RECORDS_PATH):
            if isinstance(remaining, Exception):
                raise remaining
            return remaining.pop(0)
        return _response(_candidate("run-42", "Run #42", "pass"), _candidate("run-43", "Run #43", "fail"))

    mock_api.post = AsyncMock(side_effect=post)


async def _report(mock_api: MagicMock, manager: _EvaluationManager) -> ComparisonReport:
    return await manager.compare(baseline="run-41", candidates=["run-42", "run-43"])


def _records_calls(mock_api: MagicMock) -> list[Any]:
    return [call for call in mock_api.post.await_args_list if call.args[0].startswith(RECORDS_PATH)]


class TestRecords:
    async def test_reads_the_pairs_of_a_candidate(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, [_page([_pair("r1"), _pair("r2")], next_page=False)])
        report = await _report(mock_api, manager)

        records = await report.records("run-43")

        assert isinstance(records, ComparedRecords)
        call = _records_calls(mock_api)[0]
        assert call.args == (
            f"{RECORDS_PATH}?page=1&page_size=100",
            {"baseline_run_id": "run-41", "candidate_run_id": "run-43"},
        )
        assert call.kwargs == {"retry_on_network_error": True}
        assert records.candidate.id == "run-43"
        assert records.change_counts.worse == 7
        assert [pair.dataset_record_id for pair in records.pairs] == ["r1", "r2"]
        actionability = records.pairs[0].evaluator("actionability")
        assert actionability.transition == "pass_to_fail"
        assert actionability.deltas == {"avg": -1.0}
        assert records.pairs[0].candidate is not None
        assert records.pairs[0].candidate.input == {"q": "r1"}

    async def test_change_evaluator_and_order_by_take_an_evaluator_or_its_name(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, [_page([_pair("r1")], next_page=False)])
        report = await _report(mock_api, manager)
        actionability = Evaluator(name="actionability", scorer=lambda record: 1.0)

        await report.records(report.candidate("run-43"), change="worse", evaluator=actionability, order_by="tone")

        assert _records_calls(mock_api)[0].args[1] == {
            "baseline_run_id": "run-41",
            "candidate_run_id": "run-43",
            "change": "worse",
            "evaluator": "actionability",
            "sort": {"evaluator": "tone", "statistic": "avg", "by": "delta", "order": "asc"},
        }

    async def test_reads_every_page_with_the_version_of_the_first(self) -> None:
        manager, mock_api = _make_manager()
        _wire(
            mock_api,
            [
                _page([_pair("r1"), _pair("r2")], next_page=True, version="v7"),
                _page([_pair("r3")], next_page=False, version="v7"),
            ],
        )
        report = await _report(mock_api, manager)

        records = await report.records("run-43")

        calls = _records_calls(mock_api)
        assert [call.args[0] for call in calls] == [
            f"{RECORDS_PATH}?page=1&page_size=100",
            f"{RECORDS_PATH}?page=2&page_size=100",
        ]
        assert "version" not in calls[0].args[1]
        assert calls[1].args[1]["version"] == "v7"
        assert [pair.dataset_record_id for pair in records.pairs] == ["r1", "r2", "r3"]

    async def test_limit_stops_reading_and_trims(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, [_page([_pair("r1"), _pair("r2"), _pair("r3")], next_page=True)])
        report = await _report(mock_api, manager)

        records = await report.records("run-43", limit=2)

        assert len(_records_calls(mock_api)) == 1
        assert [pair.dataset_record_id for pair in records.pairs] == ["r1", "r2"]
        assert records.change_counts.all == 57

    async def test_rejects_a_run_that_is_not_a_candidate(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, [])
        report = await _report(mock_api, manager)

        with pytest.raises(KeyError, match="run-99"):
            await report.records("run-99")
        assert _records_calls(mock_api) == []

    async def test_rejects_a_limit_below_one(self) -> None:
        manager, mock_api = _make_manager()
        _wire(mock_api, [])
        report = await _report(mock_api, manager)

        with pytest.raises(ValueError, match="at least 1"):
            await report.records("run-43", limit=0)

    async def test_needs_a_report_from_compare(self) -> None:
        report = ComparisonReport.model_validate(_response(_candidate("run-43", "Run #43", "pass")))

        with pytest.raises(RuntimeError, match=r"client\.evaluation\.compare\(\)"):
            await report.records("run-43")

    async def test_work_limit_error_is_typed(self) -> None:
        manager, mock_api = _make_manager()
        error = ObservabilityAPIError("Too many scores.", status_code=422, error_code="COMPARISON_WORK_LIMIT_EXCEEDED")
        _wire(mock_api, error)
        report = await _report(mock_api, manager)

        with pytest.raises(ComparisonWorkLimitExceededError):
            await report.records("run-43")

    async def test_other_api_errors_pass_through(self) -> None:
        manager, mock_api = _make_manager()
        error = ObservabilityAPIError("Runs changed.", status_code=409, error_code="COMPARISON_RUNS_CHANGED")
        _wire(mock_api, error)
        report = await _report(mock_api, manager)

        with pytest.raises(ObservabilityAPIError) as caught:
            await report.records("run-43")
        assert caught.value.error_code == "COMPARISON_RUNS_CHANGED"


class TestToPandas:
    def test_one_row_per_pair(self) -> None:
        pd = pytest.importorskip("pandas")
        records = _records([_pair("r1"), _pair("r2", delta=0.0)])

        frame = records.to_pandas()

        assert isinstance(frame, pd.DataFrame)
        assert list(frame["dataset_record_id"]) == ["r1", "r2"]
        assert list(frame["actionability.delta"]) == [-1.0, 0.0]
        assert frame["actionability.transition"][0] == "pass_to_fail"

    def test_says_how_to_install_pandas(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setitem(sys.modules, "pandas", None)
        records = _records([_pair("r1")])

        with pytest.raises(ImportError, match="pip install pandas"):
            records.to_pandas()
