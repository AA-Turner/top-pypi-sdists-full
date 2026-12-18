import asyncio
from collections.abc import Iterator
from contextlib import ExitStack
from unittest.mock import patch

import pytest
from temporalio.testing import WorkflowEnvironment

from mistralai.workflows.core import worker as worker_module
from mistralai.workflows.core.config.config import AppConfig, WorkerConfig
from mistralai.workflows.core.worker_health.slow_activations import ActivationExecutor


@pytest.fixture
def observed(monkeypatch: pytest.MonkeyPatch) -> Iterator[list[bool]]:
    """What `observe_activations` was asked to log, one entry per call; the schedule never collects."""
    calls: list[bool] = []

    def observe_activations(*, log_slow: bool) -> None:
        calls.append(log_slow)

    async def keep_full_collections_out_of_activations(**_: object) -> None:
        await asyncio.Event().wait()

    monkeypatch.setattr(worker_module, "observe_activations", observe_activations)
    monkeypatch.setattr(
        worker_module, "keep_full_collections_out_of_activations", keep_full_collections_out_of_activations
    )
    yield calls


class TestWorkerHealthConfig:
    def test_defaults_neither_log_slow_activations_nor_schedule_collections(self) -> None:
        config = WorkerConfig()

        assert config.experimental_log_slow_workflow_activations is False
        assert config.experimental_schedule_full_garbage_collections is False

    @pytest.mark.parametrize(
        ("log_slow", "schedule", "expected_calls", "schedules"),
        [
            (False, False, [], False),
            (True, False, [True], False),
            (False, True, [False], True),
            (True, True, [True], True),
        ],
    )
    async def test_starts_what_the_config_asks_for(
        self,
        observed: list[bool],
        log_slow: bool,
        schedule: bool,
        expected_calls: list[bool],
        schedules: bool,
    ) -> None:
        config = WorkerConfig(
            experimental_log_slow_workflow_activations=log_slow, experimental_schedule_full_garbage_collections=schedule
        )

        async with asyncio.TaskGroup() as tg:
            task = worker_module._observe_workflow_activations(config, tg)
            if task is not None:
                task.cancel()

        assert observed == expected_calls
        assert (task is not None) is schedules

    @pytest.mark.parametrize(
        ("settings", "observed"),
        [
            ({}, False),
            ({"experimental_log_slow_workflow_activations": True}, True),
            ({"experimental_schedule_full_garbage_collections": True}, True),
        ],
    )
    async def test_temporal_workers_hand_activations_to_an_activation_executor(
        self, temporal_env: WorkflowEnvironment, settings: dict[str, bool], observed: bool
    ) -> None:
        """
        *Prepare*: The worker settings off, or either one on.
        *Do*: Create the Temporal workers, then close their registrations, as the worker's shutdown does.
        *Assert*: With either on, every worker hands its activations to an `ActivationExecutor` of temporalio's own
            default size, shut down with the registrations; with both off, temporalio's own pool.
        """
        with (
            patch("mistralai.workflows.core.worker.get_all_temporal_activities", return_value=[]),
            ExitStack() as registrations,
        ):
            workers, _ = worker_module._create_temporal_workers(
                temporal_client=temporal_env.client,
                workflows=[],
                config=AppConfig(worker={"local_retry_backoff_coefficient": 0, **settings}),
                task_queue="test-task-queue",
                workflow_config_registrations=registrations,
            )
            executors = [worker.config().get("workflow_task_executor") for worker in workers]

        assert executors
        if not observed:
            assert executors == [None] * len(executors)
            return
        assert all(isinstance(executor, ActivationExecutor) for executor in executors)
        assert {executor._max_workers for executor in executors} == {500}  # type: ignore[union-attr]
        for executor in executors:
            with pytest.raises(RuntimeError):
                executor.submit(print)  # type: ignore[union-attr]
