import asyncio
import re
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import structlog.testing

from mistralai.evaluations._api import ObservabilityAPIError
from mistralai.evaluations._managers import DEFAULT_PROJECT_NAME, _EvaluationManager, _ProjectManager
from mistralai.evaluations.api_models import (
    EvaluationRunCreationResponse,
    EvaluationRunOutputRecordResponse,
    EvaluationRunRecordResponse,
    EvaluatorResponse,
)
from mistralai.evaluations.models import Dataset, Evaluation, Evaluator, Project, RecordRange, RunEvaluator

UUID_PATTERN = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
MANAGED_DATASET_ID = "018f879d-20cd-7e9f-a1bc-2f4f08b6f170"


@pytest.fixture
def evaluators() -> list[Evaluator]:
    return [Evaluator(name="accuracy", scorer=lambda input_record, output: 1)]


@pytest.fixture
def dataset() -> list[dict]:
    return [{"text": "hello"}]


def _make_run_response(
    evaluators: list[Evaluator],
    name: str = "Run #1",
    *,
    num_generations: int = 1,
    run_evaluator_names: list[str] | None = None,
    system: dict | None = None,
    statistics: dict | None = None,
) -> dict:
    return EvaluationRunCreationResponse(
        id="run-123",
        name=name,
        num_generations=num_generations,
        evaluators=[
            EvaluatorResponse(id=f"eval-id-{e.name}", name=e.name, num_scores=e.num_scores) for e in evaluators
        ],
        run_evaluators=[
            EvaluatorResponse(id=f"run-eval-id-{name}", name=name, num_scores=1) for name in run_evaluator_names or []
        ],
        system=system,
        statistics=statistics or {},
    ).model_dump()


def _make_project_response(name: str = "my project", slug: str = "my-project") -> dict:
    return {"id": "project-id-123", "name": name, "slug": slug}


def _make_evaluation_response(name: str = "my eval", slug: str = "my-eval") -> dict:
    return {"id": "eval-id-123", "name": name, "slug": slug}


def _make_manager() -> tuple[_EvaluationManager, MagicMock]:
    with patch("mistralai.evaluations._managers._ObservabilityAPI") as mock_obs:
        mock_api = MagicMock()
        mock_obs.from_client.return_value = mock_api
        manager = _EvaluationManager(MagicMock())
    return manager, mock_api


def _managed_dataset_page(
    *records: tuple[str, dict],
    count: int | None = None,
    next_page: bool = False,
) -> SimpleNamespace:
    return SimpleNamespace(
        records=SimpleNamespace(
            count=len(records) if count is None else count,
            results=[
                SimpleNamespace(
                    id=record_id,
                    payload=payload,
                    properties={"ignored": True},
                    source="DIRECT_INPUT",
                )
                for record_id, payload in records
            ],
            next="next-page" if next_page else None,
        )
    )


def _make_project_manager() -> tuple[_ProjectManager, MagicMock]:
    with patch("mistralai.evaluations._managers._ObservabilityAPI") as mock_obs:
        mock_api = MagicMock()
        mock_obs.from_client.return_value = mock_api
        manager = _ProjectManager(MagicMock())
    return manager, mock_api


# --- Beta resource method tests ---


@pytest.mark.asyncio
async def test_project_create_sends_project_payload() -> None:
    manager, mock_api = _make_project_manager()
    mock_api.post = AsyncMock(return_value=_make_project_response(slug="my-project"))

    result = await manager.beta.create("my project", description="description")

    mock_api.post.assert_called_once_with(
        "/projects",
        {"name": "my project", "description": "description"},
    )
    assert result.slug == "my-project"


@pytest.mark.asyncio
async def test_project_get_or_create_sends_project_payload() -> None:
    manager, mock_api = _make_project_manager()
    mock_api.post_with_status = AsyncMock(return_value=(201, _make_project_response(slug="my-project")))

    result = await manager.beta.get_or_create("my project")

    mock_api.post_with_status.assert_called_once_with(
        "/projects/get-or-create",
        {"name": "my project"},
    )
    assert result.slug == "my-project"


@pytest.mark.asyncio
async def test_create_sends_evaluation_payload() -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(return_value=_make_evaluation_response(slug="my-eval"))

    result = await manager.beta.create(
        "my-project",
        "my eval",
        tags=["prod"],
        description="description",
        metadata={"source": "test"},
    )

    mock_api.post.assert_called_once_with(
        "/evaluations_v2",
        {
            "project_slug": "my-project",
            "name": "my eval",
            "description": "description",
            "tags": ["prod"],
            "metadata": {"source": "test"},
        },
    )
    assert result.slug == "my-eval"


@pytest.mark.asyncio
async def test_get_or_create_sends_evaluation_payload() -> None:
    manager, mock_api = _make_manager()
    mock_api.post_with_status = AsyncMock(return_value=(201, _make_evaluation_response(slug="my-eval")))

    result = await manager.beta.get_or_create("my eval", project_slug="my-project")

    mock_api.post_with_status.assert_called_once_with(
        "/evaluations_v2/get-or-create",
        {"project_slug": "my-project", "name": "my eval"},
    )
    assert result.slug == "my-eval"


@pytest.mark.asyncio
async def test_get_fetches_evaluation_by_slug() -> None:
    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_evaluation_response(slug="my-eval"))

    result = await manager.beta.get("my-eval")

    mock_api.get.assert_called_once_with("/evaluations_v2/my-eval")
    assert result.slug == "my-eval"


@pytest.mark.asyncio
async def test_update_sends_only_explicit_fields_and_can_clear_description() -> None:
    manager, mock_api = _make_manager()
    mock_api.patch = AsyncMock(return_value=_make_evaluation_response(slug="my-eval"))

    await manager.beta.update("my-eval", description=None, tags=["prod"], metadata={})

    mock_api.patch.assert_called_once_with(
        "/evaluations_v2/my-eval",
        {"description": None, "tags": ["prod"], "metadata": {}},
    )


@pytest.mark.asyncio
async def test_evaluation_delete_and_delete_run_hit_their_routes() -> None:
    manager, mock_api = _make_manager()
    mock_api.delete = AsyncMock(return_value=None)

    await manager.beta.delete("my-eval")
    await manager.beta.delete_run("run-1")

    assert [call.args for call in mock_api.delete.call_args_list] == [
        ("/evaluations_v2/my-eval",),
        ("/evaluation-runs_v2/run-1",),
    ]


@pytest.mark.asyncio
async def test_project_get_update_and_delete_hit_the_project_routes() -> None:
    manager, mock_api = _make_project_manager()
    mock_api.get = AsyncMock(return_value=_make_project_response())
    mock_api.patch = AsyncMock(return_value=_make_project_response())
    mock_api.delete = AsyncMock(return_value=None)

    await manager.beta.get("my-project")
    await manager.beta.update("my-project", description=None)
    await manager.beta.delete("my-project")

    mock_api.get.assert_called_once_with("/projects/my-project")
    mock_api.patch.assert_called_once_with("/projects/my-project", {"description": None})
    mock_api.delete.assert_called_once_with("/projects/my-project")


@pytest.mark.asyncio
async def test_project_update_rejects_a_null_name() -> None:
    manager, _ = _make_project_manager()

    with pytest.raises(ValueError, match="name cannot be None"):
        await manager.beta.update("my-project", name=None)  # type: ignore[arg-type]


@pytest.mark.asyncio
async def test_create_run_sends_sdk_owned_run_info(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(return_value=_make_run_response(evaluators, name="resource run"))

    result = await manager.beta.create_run(
        "my-eval",
        name="resource run",
        description="Created outside the high-level runner",
        tags=["sdk"],
        num_generations=2,
        metadata={"source": "test"},
        evaluators=[{"name": "accuracy", "num_scores": 1}],
        run_evaluators=[{"name": "latency", "tags": ["run"]}],
        system={"name": "candidate", "params": {"temperature": 0.2}},
    )

    mock_api.post.assert_called_once()
    path, payload = mock_api.post.call_args.args
    assert path == "/evaluations_v2/my-eval/runs"
    assert payload["name"] == "resource run"
    assert payload["description"] == "Created outside the high-level runner"
    assert payload["tags"] == ["sdk"]
    assert payload["num_generations"] == 2
    assert payload["metadata"] == {"source": "test"}
    assert payload["run_info"]["sdk"]["name"] == "mistralai-evaluations"
    assert payload["run_info"]["sdk"]["entrypoint"] == "create_run"
    assert "upload_batch_size" not in payload["run_info"]["sdk"]
    assert "max_concurrency" not in payload["run_info"]["sdk"]
    assert payload["evaluators"] == [{"name": "accuracy", "tags": [], "num_scores": 1, "weight": 1.0}]
    assert payload["run_evaluators"] == [{"name": "latency", "tags": ["run"]}]
    assert payload["system"] == {"name": "candidate", "params": {"temperature": 0.2}, "kind": "custom"}
    assert result.name == "resource run"


@pytest.mark.asyncio
async def test_get_run_fetches_run_by_id(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))

    result = await manager.beta.get_run("run-123")

    mock_api.get.assert_called_once_with("/evaluation-runs_v2/run-123")
    assert result.id == "run-123"


@pytest.mark.asyncio
async def test_update_run_patches_metadata_by_id(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    mock_api.patch = AsyncMock(return_value=_make_run_response(evaluators))

    await manager.beta.update_run("run-123", metadata={"pass_rate": 0.9})

    mock_api.patch.assert_called_once_with(
        "/evaluation-runs_v2/run-123",
        {"metadata": {"pass_rate": 0.9}},
    )


@pytest.mark.asyncio
async def test_list_runs_uses_one_page_pagination() -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(return_value={"runs": {"results": [], "count": 0, "next": None, "previous": None}})

    result = await manager.beta.list_runs(
        "my-eval",
        page=2,
        page_size=25,
    )

    mock_api.post.assert_called_once_with(
        "/evaluations_v2/my-eval/runs/search?page=2&page_size=25",
        {},
    )
    assert result.runs.count == 0


@pytest.mark.asyncio
async def test_list_records_uses_one_page_pagination() -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(return_value={"records": {"results": [], "count": 0, "next": None, "previous": None}})

    result = await manager.beta.list_records(
        "run-123",
        page=3,
        page_size=10,
    )

    mock_api.post.assert_called_once_with(
        "/evaluation-runs_v2/run-123/records/search?page=3&page_size=10",
        {},
    )
    assert result.records.count == 0


@pytest.mark.parametrize("output_record", [None, EvaluationRunOutputRecordResponse()])
def test_hydrated_run_record_preserves_dataset_record_id(
    output_record: EvaluationRunOutputRecordResponse | None,
) -> None:
    record = EvaluationRunRecordResponse(
        id="input-record-1",
        input={"text": "hello"},
        dataset_record_id="dataset-record-1",
        output_record=output_record,
    )

    hydrated = _EvaluationManager._to_local_run_record(record)

    assert hydrated.dataset_record_id == "dataset-record-1"


@pytest.mark.asyncio
async def test_upload_methods_hide_bulk_envelopes_and_return_server_responses(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(
        side_effect=[
            {"created_count": 1},
            {"created_count": 1},
            _make_run_response(evaluators),
        ]
    )

    input_response = await manager.beta.upload_input_records(
        "run-123",
        records=[{"id": "record-1", "input": {"text": "hello"}}],
    )
    output_response = await manager.beta.upload_output_records(
        "run-123",
        records=[{"input_record_id": "record-1", "generations": [{"output": "bonjour"}]}],
    )
    run_score_response = await manager.beta.upload_run_scores(
        "run-123",
        scores=[{"evaluator_id": "eval-id-accuracy", "value": 1}],
    )

    assert input_response.created_count == 1
    assert output_response.created_count == 1
    assert run_score_response.id == "run-123"
    assert mock_api.post.call_args_list[0].args == (
        "/evaluation-runs_v2/run-123/input-records",
        {"records": [{"id": "record-1", "input": {"text": "hello"}}]},
    )
    assert mock_api.post.call_args_list[1].args == (
        "/evaluation-runs_v2/run-123/output-records",
        {
            "records": [
                {
                    "input_record_id": "record-1",
                    "metadata": {},
                    "generations": [
                        {
                            "output": "bonjour",
                            "metadata": {},
                            "scores": [],
                            "status": "success",
                            "error": None,
                        }
                    ],
                }
            ]
        },
    )
    assert mock_api.post.call_args_list[2].args == (
        "/evaluation-runs_v2/run-123/run-scores",
        {
            "scores": [
                {
                    "evaluator_id": "eval-id-accuracy",
                    "value": 1,
                    "rationale": None,
                    "metadata": {},
                    "status": "success",
                    "error": None,
                }
            ]
        },
    )


# --- Basic run tests ---


@pytest.mark.asyncio
async def test_run_resolves_managed_dataset_before_local_execution(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    list_records = AsyncMock(
        side_effect=[
            _managed_dataset_page(("record-1", {"text": "first"}), count=2, next_page=True),
            _managed_dataset_page(("record-2", {"text": "second"}), count=2),
        ]
    )
    cast(Any, manager.client).beta.observability.datasets.list_records_async = list_records
    mock_api.post = AsyncMock()
    task_inputs: list[dict] = []

    def task(input_record: dict) -> str:
        task_inputs.append(input_record)
        return "output"

    with structlog.testing.capture_logs() as logs:
        run = await manager.run(
            dataset=Dataset(id=MANAGED_DATASET_ID),
            task=task,
            evaluators=evaluators,
            local=True,
            max_concurrency=1,
        )

    assert [call.kwargs for call in list_records.call_args_list] == [
        {"dataset_id": MANAGED_DATASET_ID, "page_size": 100, "page": 1},
        {"dataset_id": MANAGED_DATASET_ID, "page_size": 100, "page": 2},
    ]
    assert list(run.dataset) == [{"text": "first"}, {"text": "second"}]
    assert task_inputs == [{"text": "first"}, {"text": "second"}]
    assert run.dataset_id == MANAGED_DATASET_ID
    assert [record.dataset_record_id for record in run.output_records] == ["record-1", "record-2"]
    mock_api.post.assert_not_called()

    dataset_logs = [log for log in logs if "dataset" in log.get("event", "").lower()]
    assert dataset_logs == [
        {
            "dataset_id": MANAGED_DATASET_ID,
            "page_size": 100,
            "event": "Resolving managed dataset",
            "log_level": "info",
        },
        {
            "dataset_id": MANAGED_DATASET_ID,
            "page": 1,
            "records": 1,
            "fetched": 1,
            "total": 2,
            "event": "Fetched managed dataset page",
            "log_level": "debug",
        },
        {
            "dataset_id": MANAGED_DATASET_ID,
            "page": 2,
            "records": 1,
            "fetched": 2,
            "total": 2,
            "event": "Fetched managed dataset page",
            "log_level": "debug",
        },
        {
            "dataset_id": MANAGED_DATASET_ID,
            "records": 2,
            "pages": 2,
            "duration_ms": dataset_logs[-1]["duration_ms"],
            "event": "Managed dataset resolved",
            "log_level": "info",
        },
    ]
    assert isinstance(dataset_logs[-1]["duration_ms"], int)


@pytest.mark.asyncio
async def test_run_resolves_managed_dataset_slug_to_id_before_local_execution(
    evaluators: list[Evaluator],
) -> None:
    manager, mock_api = _make_manager()
    datasets_api = cast(Any, manager.client).beta.observability.datasets
    datasets_api.fetch_async = AsyncMock(return_value=SimpleNamespace(id=MANAGED_DATASET_ID))
    datasets_api.list_records_async = AsyncMock(return_value=_managed_dataset_page(("record-1", {"text": "hello"})))
    mock_api.post = AsyncMock()

    run = await manager.run(
        dataset=Dataset(slug="customer-support-golden-set"),
        task=lambda input_record: "output",
        evaluators=evaluators,
        local=True,
    )

    datasets_api.fetch_async.assert_awaited_once_with(dataset_id="customer-support-golden-set")
    datasets_api.list_records_async.assert_awaited_once_with(
        dataset_id=MANAGED_DATASET_ID,
        page_size=100,
        page=1,
    )
    assert run.dataset_id == MANAGED_DATASET_ID
    assert run.output_records[0].dataset_record_id == "record-1"
    mock_api.post.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("invalid_config", "error"),
    [
        ("num_generations", "greater than or equal to 1"),
        ("duplicate_evaluator_name", "Evaluator names must be unique"),
    ],
)
async def test_run_validates_configuration_before_resolving_managed_dataset(
    evaluators: list[Evaluator],
    invalid_config: str,
    error: str,
) -> None:
    manager, mock_api = _make_manager()
    list_records = AsyncMock()
    cast(Any, manager.client).beta.observability.datasets.list_records_async = list_records
    mock_api.post = AsyncMock()

    configured_evaluators = evaluators
    num_generations = 0
    if invalid_config == "duplicate_evaluator_name":
        configured_evaluators = [
            evaluators[0],
            Evaluator(name=evaluators[0].name, scorer=lambda input_record, output: 1),
        ]
        num_generations = 1

    with pytest.raises(ValueError, match=error):
        await manager.run(
            dataset=Dataset(id=MANAGED_DATASET_ID),
            task=lambda input_record: "output",
            evaluators=configured_evaluators,
            num_generations=num_generations,
        )

    list_records.assert_not_awaited()
    mock_api.post.assert_not_called()


@pytest.mark.asyncio
async def test_run_persists_managed_dataset_ids(evaluators: list[Evaluator]) -> None:
    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    cast(Any, manager.client).beta.observability.datasets.list_records_async = AsyncMock(
        return_value=_managed_dataset_page(("record-1", {"text": "hello"}))
    )
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    run = await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        dataset=Dataset(id=MANAGED_DATASET_ID),
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    create_run_call = next(call for call in mock_api.post.call_args_list if call.args[0].endswith("/runs"))
    assert create_run_call.args[1]["dataset_id"] == MANAGED_DATASET_ID
    input_records_call = next(call for call in mock_api.post.call_args_list if "input-records" in call.args[0])
    assert input_records_call.args[1]["records"][0]["dataset_record_id"] == "record-1"
    assert run.dataset_id == MANAGED_DATASET_ID
    assert run.output_records[0].dataset_record_id == "record-1"
    assert "dataset_query" not in create_run_call.args[1]


@pytest.mark.asyncio
async def test_run_on_part_of_a_managed_dataset_records_the_query(evaluators: list[Evaluator]) -> None:
    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    manager, mock_api = _make_manager()
    cast(Any, manager.client).beta.observability.datasets.list_records_async = AsyncMock(
        return_value=_managed_dataset_page(
            ("record-1", {"text": "a"}), ("record-2", {"text": "b"}), ("record-3", {"text": "c"})
        )
    )

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)
    task_inputs: list[str] = []

    def task(input_record: dict) -> str:
        task_inputs.append(input_record["text"])
        return "output"

    run = await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        dataset=Dataset(id=MANAGED_DATASET_ID, records=RecordRange(offset=1, limit=1)),
        task=task,
        evaluators=evaluators,
    )

    assert task_inputs == ["b"]
    create_run_call = next(call for call in mock_api.post.call_args_list if call.args[0].endswith("/runs"))
    assert create_run_call.args[1]["dataset_id"] == MANAGED_DATASET_ID
    assert create_run_call.args[1]["dataset_query"] == {"offset": 1, "limit": 1, "dataset_record_count": 3}
    input_records_call = next(call for call in mock_api.post.call_args_list if "input-records" in call.args[0])
    assert [record["dataset_record_id"] for record in input_records_call.args[1]["records"]] == ["record-2"]
    assert run.dataset_id == MANAGED_DATASET_ID


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("pages", "error"),
    [
        (
            [
                _managed_dataset_page(("record-1", {"text": "first"}), count=2, next_page=True),
                _managed_dataset_page(("record-2", {"text": "second"}), count=3),
            ],
            "record count changed",
        ),
        (
            [
                _managed_dataset_page(("record-1", {"text": "first"}), count=2, next_page=True),
                _managed_dataset_page(("record-1", {"text": "second"}), count=2),
            ],
            "duplicate record",
        ),
        (
            [_managed_dataset_page(("record-1", {"text": "first"}), count=2)],
            "expected 2 records but fetched 1",
        ),
        (
            [_managed_dataset_page(count=10_001)],
            "exceeding the 10000-record evaluation limit",
        ),
    ],
)
async def test_run_rejects_inconsistent_managed_dataset_resolution(
    evaluators: list[Evaluator],
    pages: list[SimpleNamespace],
    error: str,
) -> None:
    manager, mock_api = _make_manager()
    cast(Any, manager.client).beta.observability.datasets.list_records_async = AsyncMock(side_effect=pages)
    mock_api.post = AsyncMock()

    with pytest.raises(ValueError, match=error):
        await manager.run(
            dataset=Dataset(id=MANAGED_DATASET_ID),
            task=lambda input_record: "output",
            evaluators=evaluators,
            evaluation=Evaluation(name="my eval"),
        )

    mock_api.post.assert_not_called()


@pytest.mark.asyncio
async def test_run_propagates_managed_dataset_resolution_error_before_run_creation(
    evaluators: list[Evaluator],
) -> None:
    manager, mock_api = _make_manager()
    cast(Any, manager.client).beta.observability.datasets.list_records_async = AsyncMock(
        side_effect=PermissionError("forbidden")
    )
    mock_api.post = AsyncMock()

    with pytest.raises(PermissionError, match="forbidden"):
        await manager.run(
            dataset=Dataset(id=MANAGED_DATASET_ID),
            task=lambda input_record: "output",
            evaluators=evaluators,
            evaluation=Evaluation(name="my eval"),
        )

    mock_api.post.assert_not_called()


@pytest.mark.asyncio
async def test_run_does_not_call_api_when_no_evaluation(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock()

    await manager.run(
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    mock_api.post.assert_not_called()


@pytest.mark.asyncio
async def test_run_with_project_and_evaluation_names(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    call_log: list[str] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        call_log.append(path)
        if path == "/projects/get-or-create":
            return _make_project_response(name=payload["name"])
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response(name=payload["name"])
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    run = await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    assert call_log[0] == "/projects/get-or-create"
    assert call_log[1] == "/evaluations_v2/get-or-create"
    assert "/runs" in call_log[2]
    create_run_call = next(call for call in mock_api.post.call_args_list if call.args[0].endswith("/runs"))
    assert "dataset_id" not in create_run_call.args[1]
    input_records_call = next(call for call in mock_api.post.call_args_list if "input-records" in call.args[0])
    assert all("dataset_record_id" not in record for record in input_records_call.args[1]["records"])
    assert run.run_id == "run-123"


@pytest.mark.asyncio
async def test_run_with_evaluation_name_only_uses_default_project(
    evaluators: list[Evaluator], dataset: list[dict]
) -> None:
    get_or_created_project_name: str | None = None

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        nonlocal get_or_created_project_name
        if path == "/projects/get-or-create":
            get_or_created_project_name = payload["name"]
            return _make_project_response(name=payload["name"], slug="default-project")
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response(name=payload["name"])
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    await manager.run(
        evaluation=Evaluation(name="my eval"),
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    assert get_or_created_project_name == DEFAULT_PROJECT_NAME


# --- Slug-based resolution tests ---


@pytest.mark.asyncio
async def test_run_with_evaluation_slug_uses_get_and_ignores_project(
    evaluators: list[Evaluator], dataset: list[dict]
) -> None:
    get_paths: list[str] = []

    async def mock_get(path: str) -> dict:
        get_paths.append(path)
        if "/evaluations_v2/" in path:
            return _make_evaluation_response(slug="my-eval-slug")
        return _make_project_response()

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock()

    with structlog.testing.capture_logs() as logs:
        await manager.run(
            project=Project(name="my project"),
            evaluation=Evaluation(slug="my-eval-slug"),
            name="test run",
            dataset=dataset,
            task=lambda input_record: "output",
            evaluators=evaluators,
        )

    assert any("/evaluations_v2/my-eval-slug" in p for p in get_paths)
    mock_api.post_with_status.assert_not_called()
    assert any("project parameter is ignored" in log.get("event", "") for log in logs)


@pytest.mark.asyncio
async def test_run_with_evaluation_slug_no_project(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    async def mock_get(path: str) -> dict:
        return _make_evaluation_response(slug="my-eval-slug")

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)

    await manager.run(
        evaluation=Evaluation(slug="my-eval-slug"),
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    mock_api.get.assert_called_once()


@pytest.mark.asyncio
async def test_run_with_project_slug_and_evaluation_name(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    get_paths: list[str] = []
    post_paths: list[str] = []

    async def mock_get(path: str) -> dict:
        get_paths.append(path)
        return _make_project_response(slug="my-project-slug")

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        post_paths.append(path)
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response(name=payload["name"])
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(side_effect=mock_get)
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    await manager.run(
        project=Project(slug="my-project-slug"),
        evaluation=Evaluation(name="my eval"),
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    # Should GET project by slug, then get-or-create evaluation
    assert any("/projects/my-project-slug" in p for p in get_paths)
    assert "/evaluations_v2/get-or-create" in post_paths


# --- Upload tests ---


@pytest.mark.asyncio
async def test_run_uploads_records(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        name="test run",
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    # get-or-create project + get-or-create eval (via post_with_status)
    # then: create_run + input batch + output batch + statistics recompute (finalization) (via post)
    assert mock_api.post.call_count == 4
    create_run_call, upload_input_call, upload_output_call, recompute_call = mock_api.post.call_args_list
    assert "/runs" in create_run_call[0][0]
    assert "input-records" in upload_input_call[0][0]
    assert "statistics/recompute" in recompute_call[0][0]
    uploaded_records = upload_input_call[0][1]["records"]
    assert len(uploaded_records) == 1
    assert uploaded_records[0]["input"] == {"text": "hello"}
    assert re.match(UUID_PATTERN, uploaded_records[0]["id"])

    assert "output-records" in upload_output_call[0][0]
    output_records = upload_output_call[0][1]["records"]
    assert len(output_records) == 1
    assert output_records[0]["input_record_id"] == uploaded_records[0]["id"]
    assert len(output_records[0]["generations"]) == 1
    gen = output_records[0]["generations"][0]
    assert gen["output"] == "output"
    assert len(gen["scores"]) == 1
    assert gen["scores"][0]["evaluator_id"] == "eval-id-accuracy"
    assert gen["scores"][0]["value"] == 1


@pytest.mark.asyncio
async def test_run_streams_output_records_in_batches(evaluators: list[Evaluator]) -> None:
    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    records = [{"text": f"record-{i}"} for i in range(25)]

    await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        name="test run",
        dataset=records,
        task=lambda input_record: "output",
        evaluators=evaluators,
        upload_batch_size=10,
    )

    # 1 create_run + 1 input batch (25 < 100) + 3 output batches (10+10+5) + 1 statistics recompute
    assert mock_api.post.call_count == 6
    run_payload = mock_api.post.call_args_list[0][0][1]
    assert run_payload["run_info"]["sdk"]["entrypoint"] == "run"
    assert run_payload["run_info"]["sdk"]["upload_batch_size"] == 10
    assert run_payload["run_info"]["sdk"]["max_concurrency"] > 0

    input_upload_calls = mock_api.post.call_args_list[1:2]
    assert len(input_upload_calls[0][0][1]["records"]) == 25

    output_upload_calls = [c for c in mock_api.post.call_args_list[2:] if "output-records" in c[0][0]]
    assert len(output_upload_calls) == 3
    assert len(output_upload_calls[0][0][1]["records"]) == 10
    assert len(output_upload_calls[1][0][1]["records"]) == 10
    assert len(output_upload_calls[2][0][1]["records"]) == 5


@pytest.mark.asyncio
async def test_run_recovers_failed_batch_in_next_flush(
    evaluators: list[Evaluator],
) -> None:
    upload_results: list[dict] = []
    output_call_count = 0

    async def flaky_post(path: str, payload: dict, **_kwargs: object) -> dict:
        nonlocal output_call_count
        if "output-records" in path:
            output_call_count += 1
            if output_call_count == 1:
                upload_results.append({"num_records": len(payload["records"]), "success": False})
                error_msg = "transient failure"
                raise ConnectionError(error_msg)
            upload_results.append({"num_records": len(payload["records"]), "success": True})
            return {"created_count": len(payload["records"])}
        if "input-records" in path:
            return {"created_count": len(payload["records"])}
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await flaky_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=flaky_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    records = [{"text": f"record-{i}"} for i in range(15)]

    await manager.run(
        project=Project(name="my project"),
        evaluation=Evaluation(name="my eval"),
        name="retry test",
        dataset=records,
        task=lambda input_record: "output",
        evaluators=evaluators,
        upload_batch_size=10,
    )

    assert upload_results == [
        {"num_records": 10, "success": False},
        {"num_records": 10, "success": True},
        {"num_records": 5, "success": True},
    ]


@pytest.mark.asyncio
async def test_run_raises_when_final_flush_fails(evaluators: list[Evaluator]) -> None:
    async def failing_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "output-records" in path:
            error_msg = "final flush failure"
            raise ConnectionError(error_msg)
        if "input-records" in path:
            return {"created_count": len(payload["records"])}
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await failing_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=failing_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    with pytest.raises(ConnectionError, match="final flush failure"):
        await manager.run(
            project=Project(name="my project"),
            evaluation=Evaluation(name="my eval"),
            name="final flush failure test",
            dataset=[{"text": "record-0"}],
            task=lambda input_record: "output",
            evaluators=evaluators,
            upload_batch_size=10,
        )


def _rejecting_output_upload_manager(
    evaluators: list[Evaluator], status_code: int = 422
) -> tuple[_EvaluationManager, MagicMock, list[str]]:
    """A manager whose output-records uploads are answered with a client error, plus the run statuses patched."""
    patched_statuses: list[str] = []

    async def post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "output-records" in path:
            msg = "JSON field exceeds the maximum allowed size"
            raise ObservabilityAPIError(msg, status_code=status_code)
        if "input-records" in path:
            return {"created_count": len(payload["records"])}
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        return _make_run_response(evaluators)

    async def post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await post(path, payload)

    async def patch(path: str, payload: dict, **_kwargs: object) -> dict:
        patched_statuses.append(payload["status"])
        return _make_run_response(evaluators)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=post)
    mock_api.post_with_status = AsyncMock(side_effect=post_with_status)
    mock_api.patch = AsyncMock(side_effect=patch)
    return manager, mock_api, patched_statuses


@pytest.mark.asyncio
async def test_run_fails_fast_on_permanent_upload_rejection(evaluators: list[Evaluator]) -> None:
    manager, mock_api, patched_statuses = _rejecting_output_upload_manager(evaluators)
    executed: list[str] = []

    def task(input_record: dict) -> str:
        executed.append(input_record["text"])
        return "output"

    with pytest.raises(ObservabilityAPIError) as raised:
        await manager.run(
            project=Project(name="my project"),
            evaluation=Evaluation(name="my eval"),
            name="fail fast test",
            dataset=[{"text": f"record-{i}"} for i in range(5)],
            task=task,
            evaluators=evaluators,
            upload_batch_size=2,
            max_concurrency=1,
        )

    assert raised.value.status_code == 422
    # The first batch of 2 records is rejected: the other 3 records never run.
    assert executed == ["record-0", "record-1"]
    assert len([c for c in mock_api.post.call_args_list if "output-records" in c[0][0]]) == 1
    assert "failed" in patched_statuses
    assert "completed" not in patched_statuses


@pytest.mark.asyncio
async def test_run_fails_fast_on_permanent_upload_rejection_with_concurrency(evaluators: list[Evaluator]) -> None:
    manager, mock_api, patched_statuses = _rejecting_output_upload_manager(evaluators)
    executed: list[str] = []

    async def task(input_record: dict) -> str:
        executed.append(input_record["text"])
        await asyncio.sleep(0)
        return "output"

    with pytest.raises(ObservabilityAPIError):
        await manager.run(
            project=Project(name="my project"),
            evaluation=Evaluation(name="my eval"),
            name="fail fast test",
            dataset=[{"text": f"record-{i}"} for i in range(20)],
            task=task,
            evaluators=evaluators,
            upload_batch_size=2,
            max_concurrency=2,
        )

    assert len(executed) < 20
    assert len([c for c in mock_api.post.call_args_list if "output-records" in c[0][0]]) == 1
    assert "failed" in patched_statuses
    assert "completed" not in patched_statuses


@pytest.mark.asyncio
@pytest.mark.parametrize("status_code", [401, 404, 429])
async def test_run_keeps_going_after_a_retried_upload_failure(evaluators: list[Evaluator], status_code: int) -> None:
    manager, mock_api, patched_statuses = _rejecting_output_upload_manager(evaluators, status_code=status_code)
    executed: list[str] = []

    def task(input_record: dict) -> str:
        executed.append(input_record["text"])
        return "output"

    # The error never clears here, so the final flush fails the run, but only after every record ran.
    with pytest.raises(ObservabilityAPIError):
        await manager.run(
            project=Project(name="my project"),
            evaluation=Evaluation(name="my eval"),
            name="transient test",
            dataset=[{"text": f"record-{i}"} for i in range(5)],
            task=task,
            evaluators=evaluators,
            upload_batch_size=2,
            max_concurrency=1,
        )

    assert len(executed) == 5
    assert "failed" in patched_statuses


# --- Local flag tests ---


@pytest.mark.asyncio
async def test_run_local_flag_skips_api_calls(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock()
    mock_api.post_with_status = AsyncMock()

    result = await manager.run(
        evaluation=Evaluation(name="my eval"),
        local=True,
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    mock_api.post.assert_not_called()
    mock_api.post_with_status.assert_not_called()
    assert len(result.output_records) == 1


@pytest.mark.asyncio
async def test_run_without_name_has_none_name_for_local_run(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock()

    result = await manager.run(
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    assert result.name is None


@pytest.mark.asyncio
async def test_run_without_name_passes_none_to_api(evaluators: list[Evaluator], dataset: list[dict]) -> None:
    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if path == "/projects/get-or-create":
            return _make_project_response()
        if path == "/evaluations_v2/get-or-create":
            return _make_evaluation_response()
        if "input-records" in path or "output-records" in path:
            return {"created_count": len(payload["records"])}
        return _make_run_response(evaluators)

    async def mock_post_with_status(path: str, payload: dict) -> tuple[int, dict]:
        return 201, await mock_post(path, payload)

    manager, mock_api = _make_manager()
    mock_api.post = AsyncMock(side_effect=mock_post)
    mock_api.post_with_status = AsyncMock(side_effect=mock_post_with_status)

    result = await manager.run(
        evaluation=Evaluation(name="my eval"),
        dataset=dataset,
        task=lambda input_record: "output",
        evaluators=evaluators,
    )

    create_run_call = mock_api.post.call_args_list[0]
    payload = create_run_call[0][1]
    assert "name" not in payload
    # Server-generated name should be propagated back
    assert result.name == "Run #1"


# --- Retry failed records tests ---


@pytest.mark.asyncio
async def test_retry_failed_records_selects_executes_and_patches_retryable_records(
    evaluators: list[Evaluator],
) -> None:
    task_inputs: list[str] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {
                "records": [
                    {"index": 0, "source_input_record_id": "source-a"},
                    {"index": 2, "source_input_record_id": "source-c"},
                ]
            }
        if "failed-output-record-patches" in path:
            return {"patched_count": len(payload["records"])}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    def task(input_record: dict) -> str:
        text = str(input_record["text"])
        task_inputs.append(text)
        return text.upper()

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=[{"text": "a"}, {"text": "b"}, {"text": "c"}],
        task=task,
        evaluators=evaluators,
    )

    assert result.run_id == "run-123"
    assert result.retried_count == 2
    assert result.patched_count == 2
    assert result.run_scores_recomputed is False
    assert task_inputs == ["a", "c"]

    retryable_call, patch_call = mock_api.post.call_args_list
    assert retryable_call.args[0] == "/evaluation-runs_v2/run-123/records/retryable"
    assert retryable_call.args[1]["records"] == [
        {"input": {"text": "a"}},
        {"input": {"text": "b"}},
        {"input": {"text": "c"}},
    ]
    assert patch_call.args[0] == "/evaluation-runs_v2/run-123/failed-output-record-patches"
    patched_records = patch_call.args[1]["records"]
    assert [record["input_record_id"] for record in patched_records] == ["source-a", "source-c"]
    assert [record["generations"][0]["output"] for record in patched_records] == ["A", "C"]
    assert not any("records/search" in call.args[0] for call in mock_api.post.call_args_list)


@pytest.mark.asyncio
async def test_retry_failed_records_resolves_a_managed_dataset_by_slug(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    datasets = cast(Any, manager.client).beta.observability.datasets
    datasets.fetch_async = AsyncMock(return_value=SimpleNamespace(id="dataset-id"))
    datasets.list_records_async = AsyncMock(
        side_effect=[
            _managed_dataset_page(("record-1", {"text": "a"}), ("record-2", {"text": "b"}), count=3, next_page=True),
            _managed_dataset_page(("record-3", {"text": "c"}), count=3),
        ]
    )

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {"records": [{"index": 2, "source_input_record_id": "source-c"}]}
        if "failed-output-record-patches" in path:
            return {"patched_count": len(payload["records"])}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    task_inputs: list[str] = []

    def task(input_record: dict) -> str:
        task_inputs.append(str(input_record["text"]))
        return str(input_record["text"]).upper()

    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=Dataset(slug="support-golden-set"),
        task=task,
        evaluators=evaluators,
    )

    datasets.fetch_async.assert_awaited_once_with(dataset_id="support-golden-set")
    assert result.retried_count == 1
    assert task_inputs == ["c"]
    retryable_call, patch_call = mock_api.post.call_args_list
    # The records go in the dataset's order, as run() loaded them, so the backend's indexes match.
    assert retryable_call.args[1]["records"] == [
        {"input": {"text": "a"}},
        {"input": {"text": "b"}},
        {"input": {"text": "c"}},
    ]
    assert [record["input_record_id"] for record in patch_call.args[1]["records"]] == ["source-c"]


@pytest.mark.asyncio
async def test_retry_failed_records_patches_records_as_they_complete(evaluators: list[Evaluator]) -> None:
    events: list[str] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {
                "records": [
                    {"index": 0, "source_input_record_id": "source-a"},
                    {"index": 1, "source_input_record_id": "source-b"},
                ]
            }
        if "failed-output-record-patches" in path:
            output = payload["records"][0]["generations"][0]["output"]
            events.append(f"patch:{output}")
            return {"patched_count": len(payload["records"])}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    async def task(input_record: dict) -> str:
        text = str(input_record["text"])
        events.append(f"task:{text}")
        await asyncio.sleep(0)
        return text.upper()

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=[{"text": "a"}, {"text": "b"}],
        task=task,
        evaluators=evaluators,
        upload_batch_size=1,
        max_concurrency=1,
    )

    assert result.patched_count == 2
    assert events == ["task:a", "patch:A", "task:b", "patch:B"]


@pytest.mark.asyncio
async def test_retry_failed_records_fails_fast_on_permanent_upload_rejection(evaluators: list[Evaluator]) -> None:
    task_inputs: list[str] = []

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {"records": [{"index": i, "source_input_record_id": f"source-{i}"} for i in range(4)]}
        if "failed-output-record-patches" in path:
            msg = "rejected"
            raise ObservabilityAPIError(msg, status_code=422)
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    def task(input_record: dict) -> str:
        task_inputs.append(str(input_record["text"]))
        return "output"

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    with pytest.raises(ObservabilityAPIError):
        await manager.retry_failed_records(
            run_id="run-123",
            dataset=[{"text": f"record-{i}"} for i in range(4)],
            task=task,
            evaluators=evaluators,
            upload_batch_size=2,
            max_concurrency=1,
        )

    assert task_inputs == ["record-0", "record-1"]
    assert len([c for c in mock_api.post.call_args_list if "failed-output-record-patches" in c[0][0]]) == 1


@pytest.mark.asyncio
async def test_retry_failed_records_noops_when_no_retryable_records(evaluators: list[Evaluator]) -> None:
    task_calls = 0

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {"records": []}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    def task(input_record: dict) -> str:
        nonlocal task_calls
        task_calls += 1
        return str(input_record["text"])

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    with structlog.testing.capture_logs() as logs:
        result = await manager.retry_failed_records(
            run_id="run-123",
            dataset=[{"text": "a"}],
            task=task,
            evaluators=evaluators,
        )

    assert result.retried_count == 0
    assert result.patched_count == 0
    assert result.run_scores_recomputed is False
    assert task_calls == 0
    assert mock_api.post.call_count == 1
    assert any("No retryable records found" in log.get("event", "") for log in logs)


@pytest.mark.asyncio
async def test_retry_failed_records_rejects_config_mismatch_before_selection(evaluators: list[Evaluator]) -> None:
    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators, num_generations=2))
    mock_api.post = AsyncMock()

    with pytest.raises(ValueError, match="num_generations"):
        await manager.retry_failed_records(
            run_id="run-123",
            dataset=[{"text": "a"}],
            task=lambda input_record: input_record["text"],
            evaluators=evaluators,
            num_generations=1,
        )

    mock_api.post.assert_not_called()


@pytest.mark.asyncio
async def test_retry_failed_records_chunks_selection_requests(evaluators: list[Evaluator]) -> None:
    dataset = [{"text": f"record-{i}"} for i in range(501)]

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path and len(payload["records"]) == 500:
            return {"records": [{"index": 499, "source_input_record_id": "source-499"}]}
        if "records/retryable" in path and len(payload["records"]) == 1:
            return {"records": [{"index": 0, "source_input_record_id": "source-500"}]}
        if "failed-output-record-patches" in path:
            return {"patched_count": len(payload["records"])}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=dataset,
        task=lambda input_record: input_record["text"],
        evaluators=evaluators,
    )

    retryable_calls = [call for call in mock_api.post.call_args_list if "records/retryable" in call.args[0]]
    patch_call = [call for call in mock_api.post.call_args_list if "failed-output-record-patches" in call.args[0]][0]
    assert [len(call.args[1]["records"]) for call in retryable_calls] == [500, 1]
    assert result.retried_count == 2
    assert [record["input_record_id"] for record in patch_call.args[1]["records"]] == ["source-499", "source-500"]
    assert [record["generations"][0]["output"] for record in patch_call.args[1]["records"]] == [
        "record-499",
        "record-500",
    ]


@pytest.mark.asyncio
async def test_retry_failed_records_dedupes_selection_by_source_input_record_id(
    evaluators: list[Evaluator],
) -> None:
    dataset = [{"text": "first"}, {"text": "second"}]

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {
                "records": [
                    {"index": 0, "source_input_record_id": "source-dup"},
                    {"index": 1, "source_input_record_id": "source-dup"},
                ]
            }
        if "failed-output-record-patches" in path:
            return {"patched_count": len(payload["records"])}
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=dataset,
        task=lambda input_record: input_record["text"],
        evaluators=evaluators,
    )

    patch_call = [call for call in mock_api.post.call_args_list if "failed-output-record-patches" in call.args[0]][0]
    assert result.retried_count == 1
    assert patch_call.args[1]["records"][0]["input_record_id"] == "source-dup"
    assert patch_call.args[1]["records"][0]["generations"][0]["output"] == "first"


@pytest.mark.asyncio
async def test_retry_failed_records_recomputes_run_evaluators_from_hydrated_records(
    evaluators: list[Evaluator],
) -> None:
    run_evaluator = RunEvaluator(name="record_count", scorer=lambda context: len(context.records))

    async def mock_post(path: str, payload: dict, **_kwargs: object) -> dict:
        if "records/retryable" in path:
            return {"records": [{"index": 0, "source_input_record_id": "source-a"}]}
        if "failed-output-record-patches" in path:
            return {"patched_count": len(payload["records"])}
        if "records/search?page=1" in path:
            return {
                "records": {
                    "results": [
                        {
                            "id": "source-stable",
                            "input": {"text": "stable"},
                            "output_record": {
                                "metadata": {},
                                "generations": [
                                    {
                                        "output": "old",
                                        "metadata": {},
                                        "scores": {
                                            "accuracy": [
                                                {"value": 1, "metadata": {}, "status": "success", "error": None}
                                            ]
                                        },
                                        "statistics": {},
                                        "status": "success",
                                        "error": None,
                                    }
                                ],
                                "statistics": {},
                            },
                        }
                    ],
                    "count": 2,
                    "next": "next-page",
                    "previous": None,
                }
            }
        if "records/search?page=2" in path:
            return {
                "records": {
                    "results": [
                        {
                            "id": "source-a",
                            "input": {"text": "retry"},
                            "output_record": {
                                "metadata": {},
                                "generations": [
                                    {
                                        "output": "new",
                                        "metadata": {},
                                        "scores": {
                                            "accuracy": [
                                                {"value": 1, "metadata": {}, "status": "success", "error": None}
                                            ]
                                        },
                                        "statistics": {},
                                        "status": "success",
                                        "error": None,
                                    }
                                ],
                                "statistics": {},
                            },
                        }
                    ],
                    "count": 2,
                    "next": None,
                    "previous": "previous-page",
                }
            }
        if "run-scores" in path:
            return _make_run_response(evaluators, run_evaluator_names=["record_count"])
        msg = f"Unexpected POST {path}"
        raise AssertionError(msg)

    manager, mock_api = _make_manager()
    mock_api.get = AsyncMock(return_value=_make_run_response(evaluators, run_evaluator_names=["record_count"]))
    mock_api.post = AsyncMock(side_effect=mock_post)

    result = await manager.retry_failed_records(
        run_id="run-123",
        dataset=[{"text": "retry"}],
        task=lambda input_record: "new",
        evaluators=evaluators,
        run_evaluators=[run_evaluator],
    )

    run_score_call = [call for call in mock_api.post.call_args_list if "run-scores" in call.args[0]][0]
    assert result.run_scores_recomputed is True
    assert run_score_call.args[1]["scores"] == [
        {
            "evaluator_id": "run-eval-id-record_count",
            "value": 2,
            "rationale": None,
            "metadata": {},
            "status": "success",
            "error": None,
        }
    ]
    records_search_calls = [call for call in mock_api.post.call_args_list if "records/search" in call.args[0]]
    assert len(records_search_calls) == 2
    assert all("page_size=100" in call.args[0] for call in records_search_calls)


# --- _build_run_url: base URL + optional shareContext (org + workspace) ---

_RUN_URL_BASE = "https://console.mistral.ai/observability/projects/my-project/evaluations/my-eval/runs/run-123"


def test_build_run_url_appends_share_context_when_both_ids_present() -> None:
    manager, mock_api = _make_manager()
    mock_api.console_base_url = "https://console.mistral.ai"

    url = manager._build_run_url("my-project", "my-eval", "run-123", organization_id="org-1", workspace_id="ws-1")

    # Compact, URL-encoded JSON with camelCase keys, matching the console's shareContext gate.
    assert url == (
        _RUN_URL_BASE + "?shareContext=%7B%22organizationId%22%3A%22org-1%22%2C%22workspaceId%22%3A%22ws-1%22%7D"
    )


@pytest.mark.parametrize(
    ("organization_id", "workspace_id"),
    [(None, None), ("org-1", None), (None, "ws-1")],
)
def test_build_run_url_omits_share_context_when_an_id_is_missing(
    organization_id: str | None, workspace_id: str | None
) -> None:
    manager, mock_api = _make_manager()
    mock_api.console_base_url = "https://console.mistral.ai"

    url = manager._build_run_url(
        "my-project", "my-eval", "run-123", organization_id=organization_id, workspace_id=workspace_id
    )

    assert url == _RUN_URL_BASE


def test_build_run_url_returns_none_without_console_base_or_project() -> None:
    manager, mock_api = _make_manager()

    mock_api.console_base_url = None
    assert manager._build_run_url("my-project", "my-eval", "run-123", "org-1", "ws-1") is None

    mock_api.console_base_url = "https://console.mistral.ai"
    assert manager._build_run_url(None, "my-eval", "run-123", "org-1", "ws-1") is None
