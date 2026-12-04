"""rescore() returns the rescored run's URL and AI Studio's goal verdict, read back best-effort."""

import json
from unittest.mock import AsyncMock, MagicMock, patch
from urllib.parse import parse_qs, urlparse

import pytest

from mistralai.evaluations._managers import _EvaluationManager
from mistralai.evaluations.models import Evaluator, RescoreResult

_CONSOLE = "https://console.example.com"


def _make_manager(console_base_url: str | None = _CONSOLE) -> tuple[_EvaluationManager, MagicMock]:
    with patch("mistralai.evaluations._managers._ObservabilityAPI") as mock_obs:
        mock_api = MagicMock()
        mock_api.console_base_url = console_base_url
        mock_obs.from_client.return_value = mock_api
        manager = _EvaluationManager(MagicMock())
    return manager, mock_api


def _run(**extra: object) -> dict:
    return {
        "id": "run-123",
        "name": "Run #1",
        "num_generations": 1,
        "evaluators": [{"id": "eval-id-accuracy", "name": "accuracy", "num_scores": 1}],
        "run_evaluators": [],
        "run_scores": {},
        "system": None,
        "metadata": {},
        "statistics": {},
        **extra,
    }


_FAILED_GOAL = {
    "passed": False,
    "results": [
        {
            "metric": "avg",
            "operator": "gte",
            "target": 0.8,
            "actual": 0.5,
            "passed": False,
            "coverage": 0.75,
            "min_coverage": 0.9,
        }
    ],
}

_RUN_WITH_REFS = _run(
    passed=False,
    goal_results={"accuracy": _FAILED_GOAL},
    evaluation={"id": "ev-1", "name": "Support", "slug": "support"},
    project={"id": "pr-1", "name": "Bot", "slug": "bot"},
    organization_id="org-1",
    workspace_id="ws-1",
)

_RECORDS = {
    "records": {
        "results": [
            {
                "id": "rec-1",
                "input": {"text": "hi"},
                "output_record": {
                    "id": "out-1",
                    "metadata": {},
                    "generations": [
                        {"id": "gen-1", "output": "hello", "status": "success", "metadata": {}, "scores": {}}
                    ],
                },
            }
        ],
        "count": 1,
        "next": None,
        "previous": None,
    }
}


def _wire(mock_api: MagicMock, search: object) -> list[tuple[str, dict]]:
    """Mock the rescore round trips; ``search`` is the run search response, or an exception it raises."""
    posted: list[tuple[str, dict]] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        posted.append((path, payload))
        if path.startswith("/evaluation-runs_v2/search"):
            if isinstance(search, Exception):
                raise search
            return search  # type: ignore[return-value]
        if path.endswith("/evaluators"):
            return _run()
        if "records/search" in path:
            return _RECORDS
        if "generation-scores" in path:
            return {"replaced_count": len(payload["generations"])}
        return {}

    mock_api.get = AsyncMock(return_value=_run())
    mock_api.post = AsyncMock(side_effect=mock_post)
    return posted


def _search_response(*runs: dict) -> dict:
    return {"runs": {"results": list(runs), "count": len(runs), "next": None, "previous": None}}


async def _rescore(manager: _EvaluationManager) -> RescoreResult:
    return await manager.rescore(
        run_id="run-123",
        evaluators=[Evaluator(name="accuracy", scorer=lambda input_record, output: 1)],
    )


@pytest.mark.asyncio
async def test_rescore_returns_run_url_with_share_context_and_verdict() -> None:
    manager, mock_api = _make_manager()
    posted = _wire(mock_api, _search_response(_RUN_WITH_REFS))

    result = await _rescore(manager)

    search_calls = [(path, payload) for path, payload in posted if path.startswith("/evaluation-runs_v2/search")]
    assert len(search_calls) == 1
    path, payload = search_calls[0]
    assert payload == {"run_ids": ["run-123"]}
    assert parse_qs(urlparse(path).query) == {"page": ["1"], "page_size": ["1"]}
    # The verdict is read after every score is persisted.
    assert posted[-1] == search_calls[0]

    assert result.run_url is not None
    url = urlparse(result.run_url)
    assert f"{url.scheme}://{url.netloc}{url.path}" == (
        f"{_CONSOLE}/observability/projects/bot/evaluations/support/runs/run-123"
    )
    assert json.loads(parse_qs(url.query)["shareContext"][0]) == {"organizationId": "org-1", "workspaceId": "ws-1"}
    assert result.passed is False
    item = result.goal_results["accuracy"].results[0]
    assert (item.actual, item.coverage, item.min_coverage) == (0.5, 0.75, 0.9)
    assert result.scored_generation_count == 1


@pytest.mark.asyncio
async def test_rescore_run_url_without_share_context_before_dora_returns_ids() -> None:
    manager, mock_api = _make_manager()
    run = {k: v for k, v in _RUN_WITH_REFS.items() if k not in {"organization_id", "workspace_id"}}
    _wire(mock_api, _search_response(run))

    result = await _rescore(manager)

    assert result.run_url == f"{_CONSOLE}/observability/projects/bot/evaluations/support/runs/run-123"


@pytest.mark.asyncio
async def test_rescore_keeps_verdict_when_refs_are_missing() -> None:
    manager, mock_api = _make_manager()
    _wire(mock_api, _search_response({**_RUN_WITH_REFS, "evaluation": None, "project": None}))

    result = await _rescore(manager)

    assert result.run_url is None
    assert result.passed is False
    assert set(result.goal_results) == {"accuracy"}


@pytest.mark.asyncio
async def test_rescore_without_console_url_has_no_run_url() -> None:
    manager, mock_api = _make_manager(console_base_url=None)
    _wire(mock_api, _search_response(_RUN_WITH_REFS))

    result = await _rescore(manager)

    assert result.run_url is None
    assert result.passed is False


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "search",
    [RuntimeError("search is down"), _search_response()],
    ids=["read-fails", "run-not-visible"],
)
async def test_rescore_succeeds_without_verdict_when_the_run_cannot_be_read(search: object) -> None:
    manager, mock_api = _make_manager()
    _wire(mock_api, search)

    result = await _rescore(manager)

    assert result.scored_generation_count == 1
    assert result.run_url is None
    assert result.passed is None
    assert result.goal_results == {}


@pytest.mark.asyncio
async def test_rescore_passed_is_none_without_goals() -> None:
    manager, mock_api = _make_manager()
    _wire(mock_api, _search_response({**_RUN_WITH_REFS, "passed": None, "goal_results": {}}))

    result = await _rescore(manager)

    assert result.passed is None
    assert result.goal_results == {}
    assert result.run_url is not None
