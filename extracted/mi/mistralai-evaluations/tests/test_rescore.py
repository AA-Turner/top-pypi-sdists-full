import warnings
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from mistralai.evaluations._managers import _EvaluationManager
from mistralai.evaluations.models import Evaluator, RunEvaluator, StaleRunEvaluatorWarning


def _make_manager() -> tuple[_EvaluationManager, MagicMock]:
    with patch("mistralai.evaluations._managers._ObservabilityAPI") as mock_obs:
        mock_api = MagicMock()
        mock_obs.from_client.return_value = mock_api
        manager = _EvaluationManager(MagicMock())
    return manager, mock_api


def _run_response(
    evaluators: list[str],
    *,
    run_evaluators: list[str] | None = None,
    run_scores: dict | None = None,
    num_generations: int = 1,
    system: dict | None = None,
    metadata: dict | None = None,
) -> dict:
    return {
        "id": "run-123",
        "name": "Run #1",
        "num_generations": num_generations,
        "evaluators": [{"id": f"eval-id-{n}", "name": n, "num_scores": 1} for n in evaluators],
        "run_evaluators": [{"id": f"run-eval-id-{n}", "name": n, "num_scores": 1} for n in (run_evaluators or [])],
        "run_scores": run_scores or {},
        "system": system,
        "metadata": metadata or {},
        "statistics": {},
    }


def _records_response(
    gen_id: str = "gen-1",
    output: str = "hello",
    *,
    record_metadata: dict | None = None,
    generation_metadata: dict | None = None,
) -> dict:
    return {
        "records": {
            "results": [
                {
                    "id": "rec-1",
                    "input": {"text": "hi"},
                    "output_record": {
                        "id": "out-1",
                        "metadata": record_metadata or {},
                        "generations": [
                            {
                                "id": gen_id,
                                "output": output,
                                "status": "success",
                                "metadata": generation_metadata or {},
                                "scores": {},
                            }
                        ],
                    },
                }
            ],
            "count": 1,
            "next": None,
            "previous": None,
        }
    }


@pytest.mark.asyncio
async def test_rescore_scores_persisted_generations() -> None:
    manager, mock_api = _make_manager()
    posted: list[tuple[str, dict]] = []

    async def mock_get(path: str) -> dict:
        return _run_response(["accuracy"])

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        posted.append((path, payload))
        if path.endswith("/evaluators"):
            return _run_response(["accuracy"])
        if "records/search" in path:
            return _records_response()
        if "generation-scores" in path:
            return {"replaced_count": len(payload["generations"])}
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.rescore(
        run_id="run-123",
        evaluators=[Evaluator(name="accuracy", scorer=lambda input_record, output: 1)],
    )

    gen_score_calls = [payload for path, payload in posted if "generation-scores" in path]
    assert len(gen_score_calls) == 1
    patch_payload = gen_score_calls[0]["generations"][0]
    assert patch_payload["generation_id"] == "gen-1"
    assert patch_payload["scores"][0]["evaluator_id"] == "eval-id-accuracy"
    assert patch_payload["scores"][0]["value"] == 1
    assert result.scored_generation_count == 1
    assert result.potentially_stale_run_evaluators == []


@pytest.mark.asyncio
async def test_rescore_warns_when_persisted_run_scores_not_recomputed() -> None:
    manager, mock_api = _make_manager()

    async def mock_get(path: str) -> dict:
        return _run_response(
            ["accuracy"],
            run_evaluators=["overall", "pass_rate"],
            run_scores={
                "overall": {"value": 1, "status": "success"},
                "pass_rate": {"value": 1, "status": "success"},
            },
        )

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path.endswith("/evaluators"):
            return _run_response(["accuracy"], run_evaluators=["overall", "pass_rate"])
        if "records/search" in path:
            return _records_response()
        if "generation-scores" in path:
            return {"replaced_count": len(payload["generations"])}
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    with pytest.warns(StaleRunEvaluatorWarning, match="were not recomputed"):
        result = await manager.rescore(
            run_id="run-123",
            evaluators=[Evaluator(name="accuracy", scorer=lambda input_record, output: 1)],
        )
    assert set(result.potentially_stale_run_evaluators) == {"overall", "pass_rate"}


@pytest.mark.asyncio
async def test_rescore_no_warning_when_run_evaluator_supplied() -> None:
    manager, mock_api = _make_manager()

    async def mock_get(path: str) -> dict:
        return _run_response(
            ["accuracy"],
            run_evaluators=["overall"],
            run_scores={"overall": {"value": 1, "status": "success"}},
        )

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path.endswith("/evaluators"):
            return _run_response(["accuracy"], run_evaluators=["overall"])
        if "records/search" in path:
            return _records_response()
        if "generation-scores" in path:
            return {"replaced_count": len(payload["generations"])}
        if "run-scores" in path:
            return _run_response(["accuracy"], run_evaluators=["overall"])
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    with warnings.catch_warnings():
        warnings.simplefilter("error", StaleRunEvaluatorWarning)
        result = await manager.rescore(
            run_id="run-123",
            evaluators=[Evaluator(name="accuracy", scorer=lambda input_record, output: 1)],
            run_evaluators=[RunEvaluator(name="overall", scorer=lambda ctx: 1.0)],
        )
    assert result.potentially_stale_run_evaluators == []
    assert "overall" in result.run_scores_recomputed


@pytest.mark.asyncio
async def test_rescore_run_evaluators_only_does_not_warn() -> None:
    manager, mock_api = _make_manager()

    async def mock_get(path: str) -> dict:
        return _run_response([], run_evaluators=["overall"], run_scores={"overall": {"value": 1, "status": "success"}})

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path.endswith("/evaluators"):
            return _run_response([], run_evaluators=["overall"])
        if "records/search" in path:
            return _records_response()
        if "run-scores" in path:
            return _run_response([], run_evaluators=["overall"])
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    with warnings.catch_warnings():
        warnings.simplefilter("error", StaleRunEvaluatorWarning)
        result = await manager.rescore(
            run_id="run-123",
            run_evaluators=[RunEvaluator(name="overall", scorer=lambda ctx: 1.0)],
        )
    assert result.scored_generation_count == 0
    assert result.potentially_stale_run_evaluators == []


@pytest.mark.asyncio
async def test_run_task_only_uploads_outputs_without_scores() -> None:
    from mistralai.evaluations.models import Evaluation, Project

    manager, mock_api = _make_manager()
    posted: list[tuple[str, dict]] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        posted.append((path, payload))
        if path == "/projects/get-or-create":
            return {"id": "p", "name": "my project", "slug": "my-project"}
        if path == "/evaluations_v2/get-or-create":
            return {"id": "e", "name": "my eval", "slug": "my-eval"}
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _run_response([])

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        dataset=[{"text": "x"}],
        task=lambda input_record: "out",
        evaluators=[],
    )

    output_calls = [payload for path, payload in posted if "output-records" in path]
    assert len(output_calls) == 1
    generation = output_calls[0]["records"][0]["generations"][0]
    assert generation["output"] == "out"
    assert generation["scores"] == []


@pytest.mark.asyncio
async def test_rescore_passes_persisted_metadata_to_scorers() -> None:
    from mistralai.evaluations.models import ScorerContext

    manager, mock_api = _make_manager()
    seen: list[dict] = []

    def scorer(ctx: ScorerContext) -> int:
        seen.append(dict(ctx.metadata))
        return 1

    async def mock_get(path: str) -> dict:
        return _run_response(["accuracy"], metadata={"suite": "v2"})

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path.endswith("/evaluators"):
            return _run_response(["accuracy"], metadata={"suite": "v2"})
        if "records/search" in path:
            return _records_response()
        if "generation-scores" in path:
            return {"replaced_count": 1}
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    await manager.rescore(run_id="run-123", evaluators=[Evaluator(name="accuracy", scorer=scorer)])
    assert seen == [{"suite": "v2"}]


@pytest.mark.asyncio
async def test_rescore_exposes_persisted_record_and_generation_metadata() -> None:
    from mistralai.evaluations.models import ScorerContext

    manager, mock_api = _make_manager()
    seen: list[tuple[dict, dict]] = []

    def scorer(ctx: ScorerContext) -> int:
        seen.append((dict(ctx.record_metadata), dict(ctx.generation_metadata)))
        return 1

    async def mock_get(path: str) -> dict:
        return _run_response(["accuracy"])

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path.endswith("/evaluators"):
            return _run_response(["accuracy"])
        if "records/search" in path:
            return _records_response(record_metadata={"patch": "diff"}, generation_metadata={"tokens": 12})
        if "generation-scores" in path:
            return {"replaced_count": 1}
        return {}

    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    await manager.rescore(run_id="run-123", evaluators=[Evaluator(name="accuracy", scorer=scorer)])
    assert seen == [({"patch": "diff"}, {"tokens": 12})]


@pytest.mark.asyncio
async def test_rescore_requires_at_least_one_evaluator() -> None:
    manager, _ = _make_manager()
    with pytest.raises(ValueError, match="at least one"):
        await manager.rescore(run_id="run-123")


@pytest.mark.asyncio
async def test_rescore_requires_run_id() -> None:
    manager, _ = _make_manager()
    with pytest.raises(ValueError, match="non-empty run_id"):
        await manager.rescore(run_id="", evaluators=[Evaluator(name="accuracy", scorer=lambda i, o: 1)])
