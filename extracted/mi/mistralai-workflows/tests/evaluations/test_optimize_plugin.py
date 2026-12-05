"""Tests for evaluation.optimize (GEPA-style) using in-process Temporal."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from mistralai.evaluations.api_models import (
    EvaluationRunGenerationResponse,
    EvaluationRunOutputRecordResponse,
    EvaluationRunRecordResponse,
    EvaluationRunScoreResponse,
    ListEvaluationRunRecordsResponse,
    PaginatedResult,
)
from temporalio.client import WorkflowFailureError
from temporalio.exceptions import ApplicationError

from mistralai.workflows import get_workflow_definition, workflow
from mistralai.workflows.plugins.evaluations import GEPA, MutatorProposal, MutatorRequest, Tunable, evaluation
from mistralai.workflows.plugins.evaluations._activities import (
    heartbeat_optimization,
    heartbeat_run,
    optimize_change_descriptor,
    optimize_fetch_records,
    optimize_mutate,
    patch_run_status,
)
from mistralai.workflows.plugins.evaluations.types import Evaluator, Score, TaskContext, TunableSystem

from .test_evaluation_plugin import (
    _EVAL_ACTIVITIES,
    _create_test_worker_with_mock_obs,
    _make_mock_obs_client,
)


@evaluation.task
async def opt_task(ctx: TaskContext) -> str:
    # The output (hence the score) is driven purely by the tunable `x`.
    return str(ctx.system.params["x"])


@evaluation.scorer
async def opt_scorer(input_record: dict[str, Any], output: str) -> Score:
    return Score(value=float(output) / 10.0)


@evaluation.mutator
async def bump_to_nine(request: MutatorRequest) -> MutatorProposal:
    # Custom mutator as an activity: ignores the LLM entirely, proposes x=9 directly.
    # `request` is typed — attribute access, not dict lookups.
    return MutatorProposal(changed={"x": 9}, hypothesis=f"bump x to 9 (saw {len(request.failures)} failures)")


@workflow.define(name="bump-mutator-subworkflow")
class BumpMutatorSubworkflow:
    @workflow.entrypoint
    async def run(self, params: MutatorRequest) -> MutatorProposal:
        # Custom mutator as a subworkflow: receives the typed request as `params`,
        # returns the same MutatorProposal contract. Proposes x=8.
        return MutatorProposal(changed={"x": 8}, hypothesis="subworkflow bump to 8")


# The activities evaluation.optimize schedules around the search itself: each candidate run's lifecycle
# (heartbeat_run, patch_run_status), the optimization's liveness beat and the change descriptor. They are
# registered so each one succeeds on its first attempt, as in production. If one is missing, it fails with
# NotFoundError and the time-skipping test server skips its retry backoff: about 28 s of virtual time over a
# 9-run search, which runs into the optimize workflow's 30 s heartbeat (_optimize._HEARTBEAT_INTERVAL_S). A
# beat scheduled at the very end can hang the test server: it rejects the cancel of an activity whose result
# is already buffered (ACTIVITY_UNKNOWN) and the workflow task never completes. Each test asserts that
# _activity_retries_and_failures finds no activity that failed, timed out or retried, beyond the ones it expects.
_OPTIMIZE_RUN_ACTIVITIES = [heartbeat_run, patch_run_status, heartbeat_optimization, optimize_change_descriptor]


def _optimize_obs_client() -> Any:
    mock_client = _make_mock_obs_client()
    # patch_run_status returns the run verdict from the PATCH response; no verdict, as before.
    mock_client.evaluation.beta.update_run = AsyncMock(return_value=SimpleNamespace(passed=None, goal_results={}))
    return mock_client


async def _activity_retries_and_failures(handle: Any) -> list[tuple[str, str]]:
    """Every activity in the workflow's history that did not succeed on its first attempt."""
    names: dict[int, str] = {}
    found: list[tuple[str, str]] = []
    async for event in handle.fetch_history_events():
        if event.HasField("activity_task_scheduled_event_attributes"):
            names[event.event_id] = event.activity_task_scheduled_event_attributes.activity_type.name
        elif event.HasField("activity_task_started_event_attributes"):
            started = event.activity_task_started_event_attributes
            if started.attempt > 1:
                found.append((names[started.scheduled_event_id], f"attempt {started.attempt}"))
        elif event.HasField("activity_task_failed_event_attributes"):
            failed = event.activity_task_failed_event_attributes
            found.append((names[failed.scheduled_event_id], failed.failure.message))
        elif event.HasField("activity_task_timed_out_event_attributes"):
            timed_out = event.activity_task_timed_out_event_attributes
            found.append((names[timed_out.scheduled_event_id], "timed out"))
    return found


def _mock_obs_client_with_record(output: str, value: float) -> Any:
    mock_client = _optimize_obs_client()
    record = EvaluationRunRecordResponse(
        id="r1",
        input={"a": 1},
        output_record=EvaluationRunOutputRecordResponse(
            generations=[
                EvaluationRunGenerationResponse(
                    output=output,
                    status="success",
                    scores={"accuracy": [EvaluationRunScoreResponse(value=value, status="success", rationale="ok")]},
                )
            ],
        ),
    )
    mock_client.evaluation.beta.list_records = AsyncMock(
        return_value=ListEvaluationRunRecordsResponse(records=PaginatedResult(results=[record], count=1, next=None))
    )
    return mock_client


@workflow.define(name="test-optimize-workflow")
class OptimizeWorkflow:
    @workflow.entrypoint
    async def run(self, params: dict) -> dict:
        result = await evaluation.optimize(
            # "model" is a fixed (non-Tunable) slot: it must survive into the result params.
            system=TunableSystem(name="candidate", params={"x": Tunable(1, bounds=(0, 10)), "model": "fixed-model"}),
            dataset=params["dataset"],
            task=opt_task,
            evaluators=[Evaluator(name="accuracy", scorer=opt_scorer)],
            # 4 records → D_pareto=2, D_feedback=2; 2 mutation attempts, no holdout (scored on D_pareto).
            algo=GEPA(iterations=2, pareto_size=2, minibatch_size=1, holdout=0),
        )
        win = result.winner or result.best_attempt
        best = max(result.trajectory, key=lambda c: c.score)  # trajectory is generation-order, so pick the top scorer
        seed = next(c for c in result.trajectory if c.from_ is None)
        return {
            "baseline_x": result.baseline.system["x"],
            "optimized_x": win.system["x"] if win else None,
            "baseline_model": result.baseline.system.get("model"),
            "optimized_model": win.system.get("model") if win else None,
            "optimized_score": win.score if win else None,
            "verdict": result.verdict,
            "gain": win.gain if win else None,
            "n_candidates": len(result.trajectory),
            "top_score": best.score,
            "top_reasoning": best.reasoning,
            "seed_reasoning": seed.reasoning,
        }


@workflow.define(name="test-optimize-custom-mutator-workflow")
class OptimizeCustomMutatorWorkflow:
    @workflow.entrypoint
    async def run(self, params: dict) -> dict:
        result = await evaluation.optimize(
            # Two tunables, but bump_to_nine only returns {"x": 9} — the untouched "y" must keep
            # its seed value (7), not be dropped from the candidate.
            system=TunableSystem(
                name="candidate", params={"x": Tunable(1, bounds=(0, 10)), "y": Tunable(7, bounds=(0, 10))}
            ),
            dataset=params["dataset"],
            task=opt_task,
            evaluators=[Evaluator(name="accuracy", scorer=opt_scorer)],
            algo=GEPA(iterations=2, pareto_size=2, minibatch_size=1, holdout=0, mutator=bump_to_nine),  # type: ignore[arg-type]
        )
        win = result.winner or result.best_attempt
        best = max(result.trajectory, key=lambda c: c.score)
        return {
            "baseline_x": result.baseline.system["x"],
            "optimized_x": win.system["x"] if win else None,
            "optimized_y": win.system.get("y") if win else None,
            "verdict": result.verdict,
            "top_reasoning": best.reasoning,
        }


@workflow.define(name="test-optimize-subworkflow-mutator-workflow")
class OptimizeSubworkflowMutatorWorkflow:
    @workflow.entrypoint
    async def run(self, params: dict) -> dict:
        result = await evaluation.optimize(
            system=TunableSystem(name="candidate", params={"x": Tunable(1, bounds=(0, 10))}),
            dataset=params["dataset"],
            task=opt_task,
            evaluators=[Evaluator(name="accuracy", scorer=opt_scorer)],
            algo=GEPA(iterations=2, pareto_size=2, minibatch_size=1, holdout=0, mutator=BumpMutatorSubworkflow),  # type: ignore[arg-type]
        )
        win = result.winner or result.best_attempt
        best = max(result.trajectory, key=lambda c: c.score)
        return {
            "baseline_x": result.baseline.system["x"],
            "optimized_x": win.system["x"] if win else None,
            "verdict": result.verdict,
            "top_reasoning": best.reasoning,
        }


class TestEvaluationOptimize:
    @pytest.mark.asyncio
    async def test_optimize_climbs_and_returns_winner(self, temporal_env: Any) -> None:
        mock_client = _optimize_obs_client()
        # The reflective mutation activity asks the LLM for improved values; stub it to
        # jump the tunable to 9 (score 0.9) so the search visibly climbs off the seed.
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = json.dumps({"hypothesis": "raise x hard", "x": 9})
        mock_client.chat.complete_async = AsyncMock(return_value=response)
        # The fetch activity reads per-record scores/rationales for Pareto + reflection.
        record = EvaluationRunRecordResponse(
            id="r1",
            input={"a": 1},
            output_record=EvaluationRunOutputRecordResponse(
                generations=[
                    EvaluationRunGenerationResponse(
                        output="9",
                        status="success",
                        scores={"accuracy": [EvaluationRunScoreResponse(value=1.0, status="success", rationale="ok")]},
                    )
                ],
            ),
        )
        mock_client.evaluation.beta.list_records = AsyncMock(
            return_value=ListEvaluationRunRecordsResponse(records=PaginatedResult(results=[record], count=1, next=None))
        )

        async with _create_test_worker_with_mock_obs(
            temporal_env,
            workflows=[OptimizeWorkflow],
            activities=[
                opt_task,
                opt_scorer,
                optimize_mutate,
                optimize_fetch_records,
                *_EVAL_ACTIVITIES,
                *_OPTIMIZE_RUN_ACTIVITIES,
            ],
            mock_client=mock_client,
        ):
            workflow_def = get_workflow_definition(OptimizeWorkflow)
            handle = await temporal_env.client.start_workflow(
                workflow_def.name,
                {"params": {"dataset": [{"a": 1}, {"a": 2}, {"a": 3}, {"a": 4}]}},
                id="test-optimize-basic",
                task_queue="test-task-queue",
            )
            result = await handle.result()
            assert await _activity_retries_and_failures(handle) == []

        out = result["result"]
        assert out["baseline_x"] == 1  # the initial seed
        assert out["optimized_x"] == 9  # climbed from seed x=1
        # Fixed (non-Tunable) slots are merged back into the result params, not dropped.
        assert out["baseline_model"] == "fixed-model"
        assert out["optimized_model"] == "fixed-model"
        assert out["optimized_score"] == pytest.approx(0.9)  # validated on the holdout
        assert out["verdict"] == "success"  # winner beats the baseline
        assert out["gain"] == pytest.approx(0.8)  # 0.9 - 0.1
        assert out["n_candidates"] == 3  # seed + 2 mutations
        assert out["top_score"] == pytest.approx(0.9)  # best candidate in the trajectory
        assert "raise x hard" in (out["top_reasoning"] or "")  # mutation reasoning captured on candidates
        assert out["seed_reasoning"] is None  # the seed has no mutation reasoning

    @pytest.mark.asyncio
    async def test_optimize_with_custom_mutator_activity(self, temporal_env: Any) -> None:
        # No chat mock: a custom @evaluation.mutator replaces the default reflective activity,
        # so the LLM is never called. optimize_mutate is not even registered — proving the
        # custom activity path is taken.
        mock_client = _mock_obs_client_with_record(output="9", value=1.0)

        async with _create_test_worker_with_mock_obs(
            temporal_env,
            workflows=[OptimizeCustomMutatorWorkflow],
            activities=[
                opt_task,
                opt_scorer,
                bump_to_nine,
                optimize_fetch_records,
                *_EVAL_ACTIVITIES,
                *_OPTIMIZE_RUN_ACTIVITIES,
            ],
            mock_client=mock_client,
        ):
            workflow_def = get_workflow_definition(OptimizeCustomMutatorWorkflow)
            handle = await temporal_env.client.start_workflow(
                workflow_def.name,
                {"params": {"dataset": [{"a": 1}, {"a": 2}, {"a": 3}, {"a": 4}]}},
                id="test-optimize-custom-mutator",
                task_queue="test-task-queue",
            )
            result = await handle.result()
            assert await _activity_retries_and_failures(handle) == []

        out = result["result"]
        assert out["baseline_x"] == 1
        assert out["optimized_x"] == 9  # climbed via the custom mutator
        assert out["optimized_y"] == 7  # untouched slot kept its seed value (not dropped)
        assert out["verdict"] == "success"
        assert "bump x to 9" in (out["top_reasoning"] or "")  # custom mutator's reasoning captured

    @pytest.mark.asyncio
    async def test_optimize_with_custom_mutator_subworkflow(self, temporal_env: Any) -> None:
        mock_client = _mock_obs_client_with_record(output="8", value=1.0)

        async with _create_test_worker_with_mock_obs(
            temporal_env,
            workflows=[OptimizeSubworkflowMutatorWorkflow, BumpMutatorSubworkflow],
            activities=[opt_task, opt_scorer, optimize_fetch_records, *_EVAL_ACTIVITIES, *_OPTIMIZE_RUN_ACTIVITIES],
            mock_client=mock_client,
        ):
            workflow_def = get_workflow_definition(OptimizeSubworkflowMutatorWorkflow)
            handle = await temporal_env.client.start_workflow(
                workflow_def.name,
                {"params": {"dataset": [{"a": 1}, {"a": 2}, {"a": 3}, {"a": 4}]}},
                id="test-optimize-custom-mutator-subworkflow",
                task_queue="test-task-queue",
            )
            result = await handle.result()
            assert await _activity_retries_and_failures(handle) == []

        out = result["result"]
        assert out["baseline_x"] == 1
        assert out["optimized_x"] == 8  # climbed via the subworkflow mutator
        assert out["verdict"] == "success"
        assert "subworkflow bump to 8" in (out["top_reasoning"] or "")

    @pytest.mark.asyncio
    async def test_optimize_persists_optimization_create_first(self, temporal_env: Any) -> None:
        # The workflow-side create-first wiring: an upfront create_optimization, each candidate run
        # linked via _orchestrator.run, and a completed finalize — end-to-end through the worker.
        mock_client = _optimize_obs_client()
        response = MagicMock()
        response.choices = [MagicMock()]
        response.choices[0].message.content = json.dumps({"hypothesis": "raise x", "x": 9})
        mock_client.chat.complete_async = AsyncMock(return_value=response)
        record = EvaluationRunRecordResponse(
            id="r1",
            input={"a": 1},
            output_record=EvaluationRunOutputRecordResponse(
                generations=[
                    EvaluationRunGenerationResponse(
                        output="9",
                        status="success",
                        scores={"accuracy": [EvaluationRunScoreResponse(value=1.0, status="success", rationale="ok")]},
                    )
                ],
            ),
        )
        mock_client.evaluation.beta.list_records = AsyncMock(
            return_value=ListEvaluationRunRecordsResponse(records=PaginatedResult(results=[record], count=1, next=None))
        )

        async with _create_test_worker_with_mock_obs(
            temporal_env,
            workflows=[OptimizeWorkflow],
            activities=[
                opt_task,
                opt_scorer,
                optimize_mutate,
                optimize_fetch_records,
                *_EVAL_ACTIVITIES,
                *_OPTIMIZE_RUN_ACTIVITIES,
            ],
            mock_client=mock_client,
        ):
            workflow_def = get_workflow_definition(OptimizeWorkflow)
            handle = await temporal_env.client.start_workflow(
                workflow_def.name,
                {"params": {"dataset": [{"a": 1}, {"a": 2}, {"a": 3}, {"a": 4}]}},
                id="test-optimize-persist",
                task_queue="test-task-queue",
            )
            result = await handle.result()
            assert await _activity_retries_and_failures(handle) == []

        # 1. The optimization row is created up front with source="workflow".
        create = mock_client.evaluation._endpoints.create_optimization
        create.assert_awaited_once()
        create_req = create.call_args.args[0]
        assert create_req.source == "workflow"
        assert create_req.algorithm == "GEPA"

        # 2. Candidate runs are linked to a trial (as observations) at creation. GEPA's minibatch
        # probes (re-scoring a parent) are intentionally left unlinked, so only assert the linked ones.
        create_trial = mock_client.evaluation._endpoints.create_optimization_trial
        create_trial.assert_awaited()
        run_calls = mock_client.evaluation.beta.create_run.call_args_list
        linked = [c for c in run_calls if c.kwargs.get("optimization_trial_id") is not None]
        assert linked, "expected at least one run linked to a trial"
        for call in linked:
            assert call.kwargs["optimization_trial_id"] == "test-trial-id"
            assert call.kwargs["optimization_observation_type"] is not None

        # 3. The optimization is finalized completed, with an outcome.
        # The liveness beat re-sends status "running" on the same PATCH endpoint (heartbeat_optimization), so
        # count the finalize PATCH apart from the beats, and check every other PATCH is a pure beat: an early
        # or duplicate finalize can't hide among them.
        patch = mock_client.evaluation._endpoints.patch_optimization
        finalize = [c for c in patch.await_args_list if c.args[1].status != "running"]
        beats = [c for c in patch.await_args_list if c.args[1].status == "running"]
        assert len(finalize) == 1
        assert all(c.args[0] == "test-optimization-id" for c in beats)
        assert all(c.args[1].model_dump(exclude_unset=True) == {"status": "running"} for c in beats)
        assert finalize[0].args[0] == "test-optimization-id"
        patch_req = finalize[0].args[1]
        assert patch_req.status == "completed"
        assert patch_req.outcome is not None
        # (optimization_url on the result is covered by the SDK test; OptimizeWorkflow here returns a
        # custom dict, not result.model_dump(), so there's nothing to assert on that front.)
        assert result["result"]["verdict"] == "success"

        # 4. Each trial is finalized completed with its resolution — the seed is "baseline" and at
        # least one candidate is "accepted" (kept) since x=9 climbs off the seed.
        patch_trial = mock_client.evaluation._endpoints.patch_optimization_trial
        patch_trial.assert_awaited()
        finalized = [c.args[1] for c in patch_trial.call_args_list]
        assert all(r.status == "completed" for r in finalized)
        resolutions = {r.resolution for r in finalized}
        assert "baseline" in resolutions  # the seed
        assert "accepted" in resolutions  # a kept candidate

    @pytest.mark.asyncio
    async def test_optimize_marks_optimization_failed_on_search_error(self, temporal_env: Any) -> None:
        # If the search raises (here: the reflective mutation LLM call keeps failing), the workflow
        # must finalize the optimization as `failed` before propagating.
        mock_client = _optimize_obs_client()
        mock_client.chat.complete_async = AsyncMock(side_effect=RuntimeError("llm unavailable"))
        record = EvaluationRunRecordResponse(
            id="r1",
            input={"a": 1},
            output_record=EvaluationRunOutputRecordResponse(
                generations=[
                    EvaluationRunGenerationResponse(
                        output="1",
                        status="success",
                        scores={"accuracy": [EvaluationRunScoreResponse(value=0.1, status="success", rationale="ok")]},
                    )
                ],
            ),
        )
        mock_client.evaluation.beta.list_records = AsyncMock(
            return_value=ListEvaluationRunRecordsResponse(records=PaginatedResult(results=[record], count=1, next=None))
        )

        async with _create_test_worker_with_mock_obs(
            temporal_env,
            workflows=[OptimizeWorkflow],
            activities=[
                opt_task,
                opt_scorer,
                optimize_mutate,
                optimize_fetch_records,
                *_EVAL_ACTIVITIES,
                *_OPTIMIZE_RUN_ACTIVITIES,
            ],
            mock_client=mock_client,
        ):
            workflow_def = get_workflow_definition(OptimizeWorkflow)
            handle = await temporal_env.client.start_workflow(
                workflow_def.name,
                {"params": {"dataset": [{"a": 1}, {"a": 2}, {"a": 3}, {"a": 4}]}},
                id="test-optimize-failed",
                task_queue="test-task-queue",
            )
            with pytest.raises(WorkflowFailureError):
                await handle.result()
            # Only the search's own mutation fails: the run and optimization lifecycle still succeed.
            assert {name for name, _ in await _activity_retries_and_failures(handle)} == {"optimize_mutate"}

        patch = mock_client.evaluation._endpoints.patch_optimization
        statuses = [call.args[1].status for call in patch.call_args_list]
        assert "failed" in statuses

        # The workflow no longer fails trials one-by-one: the backend fails any still-running trials in
        # the same transaction as the failed optimization PATCH (OBS-2262), so no per-trial PATCH is
        # issued on the failure path.
        patch_trial = mock_client.evaluation._endpoints.patch_optimization_trial
        assert [call.args[1].status for call in patch_trial.call_args_list] == []


@pytest.mark.asyncio
async def test_optimize_rejects_local_mode() -> None:
    # Workflow optimize reads each candidate's records back from AI Studio; a local run doesn't
    # persist them, so local=True is rejected up front rather than returning empty scores. It fails
    # the workflow without retry: a retried workflow task would fail the same way, forever.
    with pytest.raises(ApplicationError, match="local") as exc_info:
        await evaluation.optimize(
            system=TunableSystem(name="candidate", params={"x": Tunable(1, bounds=(0, 10))}),
            dataset=[{"a": 1}],
            task=opt_task,
            evaluators=[Evaluator(name="accuracy", scorer=opt_scorer)],
            algo=GEPA(iterations=1, pareto_size=1, minibatch_size=1, holdout=0),
            local=True,
        )
    assert exc_info.value.type == "ValueError"
    assert exc_info.value.non_retryable is True
