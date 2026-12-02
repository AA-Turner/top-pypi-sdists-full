"""Create-first optimization persistence for ``optimize()`` (Optimizer v0, OBS-2023).

Covers the SDK runtime wiring — POST /optimizations up front, each candidate run linked at
creation, PATCH finalize (completed/failed) — plus the endpoint serialization, using a fake
manager/endpoints so no real HTTP or LLM runs.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any
from unittest.mock import AsyncMock

import pytest

from mistralai.evaluations._endpoints import _ObservabilityEndpoints
from mistralai.evaluations.api_models import (
    CreateOptimizationRequest,
    CreateOptimizationTrialRequest,
    OptimizationCreationResponse,
    OptimizationResponse,
    OptimizationTrialResponse,
    PatchOptimizationRequest,
    PatchOptimizationTrialRequest,
    PatchOptimizationTrialRunRequest,
)
from mistralai.evaluations.models import Evaluation, Evaluator, Project
from mistralai.evaluations.optimization import runtime
from mistralai.evaluations.optimization.search_space import Tunable, TunableSystem
from mistralai.evaluations.optimization.simple import SimpleOptimizer
from mistralai.evaluations.optimization.types import MutationRequest, MutationResult, Optimizer


async def _task(input_record: dict[str, Any]) -> str:
    return "out"


async def _scorer(input_record: dict[str, Any], output: Any) -> float:
    return 1.0


async def _noop_mutator(request: MutationRequest) -> MutationResult:
    # Keep the search cheap and LLM-free: never actually mutate.
    return MutationResult(overrides=dict(request.parent.overrides), hypothesis=None)


def _evaluators() -> list[Evaluator]:
    return [Evaluator(name="score", scorer=_scorer)]


def _system() -> TunableSystem:
    return TunableSystem(name="sys", params={"x": Tunable(seed=1, bounds=(0, 10))})


class _FakeEndpoints:
    def __init__(self) -> None:
        self.created: CreateOptimizationRequest | None = None
        self.patched: list[tuple[str, PatchOptimizationRequest]] = []
        self.trials_created: list[CreateOptimizationTrialRequest] = []
        self.trials_patched: list[tuple[str, PatchOptimizationTrialRequest]] = []
        self.trial_runs_patched: list[tuple[str, PatchOptimizationTrialRunRequest]] = []
        self._trial_seq = 0

    async def create_optimization(self, request: CreateOptimizationRequest) -> OptimizationCreationResponse:
        self.created = request
        return OptimizationCreationResponse(
            id="opt-1",
            name=request.name or "Optimization #1",
            tags=list(request.tags),
            metadata={},
            organization_id="org-1",
            workspace_id="ws-1",
        )

    async def patch_optimization(self, optimization_id: str, request: PatchOptimizationRequest) -> OptimizationResponse:
        self.patched.append((optimization_id, request))
        return OptimizationResponse(id=optimization_id, name="Optimization #1")

    async def create_optimization_trial(
        self, optimization_id: str, request: CreateOptimizationTrialRequest
    ) -> OptimizationTrialResponse:
        self._trial_seq += 1
        self.trials_created.append(request)
        return OptimizationTrialResponse(
            id=f"trial-{self._trial_seq}",
            optimization_id=optimization_id,
            algorithm_trial_key=request.algorithm_trial_key,
            status=request.status,
            parent_trial_id=request.parent_trial_id,
            hypothesis=request.hypothesis,
            resolution=request.resolution,
            metadata=request.metadata,
        )

    async def patch_optimization_trial(
        self, trial_id: str, request: PatchOptimizationTrialRequest
    ) -> OptimizationTrialResponse:
        self.trials_patched.append((trial_id, request))
        return OptimizationTrialResponse(
            id=trial_id, optimization_id="opt-1", algorithm_trial_key="0", status=request.status or "completed"
        )

    async def patch_optimization_trial_run(self, run_id: str, request: PatchOptimizationTrialRunRequest) -> None:
        self.trial_runs_patched.append((run_id, request))


class _FakeManager:
    """The subset of ``_EvaluationManager`` that ``runtime.optimize`` reaches."""

    def __init__(self, *, project_slug: str | None = "proj-slug") -> None:
        self.client = None
        self._endpoints = _FakeEndpoints()
        self._project_slug = project_slug
        self.run_calls: list[dict[str, Any]] = []

    async def _resolve_evaluation_slug(self, project: Project | None, evaluation: Evaluation) -> tuple[str, str | None]:
        return "eval-slug", self._project_slug

    def _build_optimization_url(
        self,
        project_slug: str | None,
        optimization_id: str,
        organization_id: str | None = None,
        workspace_id: str | None = None,
    ) -> str | None:
        if project_slug is None:
            return None
        return f"https://console.test/observability/optimizations/{optimization_id}"

    async def run(self, **kwargs: Any) -> Any:
        self.run_calls.append(kwargs)
        return SimpleNamespace(
            statistics={}, output_records=[], failed_record_count=0, run_id="run-x", run_url="https://run"
        )


async def _run_optimize(manager: _FakeManager, **overrides: Any) -> Any:
    kwargs: dict[str, Any] = {
        "task": _task,
        "evaluators": _evaluators(),
        "system": _system(),
        "dataset": [{"in": 1}, {"in": 2}],
        "algo": SimpleOptimizer(iterations=1, mutator=_noop_mutator),
        "project": Project(name="p"),
        "evaluation": Evaluation(name="e"),
    }
    kwargs.update(overrides)
    return await runtime.optimize(manager, **kwargs)


# --- create-first end-to-end (fake manager) ---------------------------------


async def test_optimize_creates_running_row_and_links_candidates() -> None:
    manager = _FakeManager()

    result = await _run_optimize(manager)

    created = manager._endpoints.created
    assert created is not None
    assert created.project_slug == "proj-slug"
    assert created.evaluation_slug == "eval-slug"
    assert created.algorithm == "SimpleOptimizer"
    assert created.source == "sdk"

    assert manager.run_calls, "expected at least one candidate run"
    for call in manager.run_calls:
        # Runs are now observations of a trial (SimpleOptimizer scores on the whole set → "all").
        assert call["optimization_trial_id"] is not None
        assert call["optimization_observation_type"] == "all"
        assert call["optimization_metadata"] == {
            "display_views": ["search"],
            "display_gate_after": False,
        }
    # A trial is created per generation (the seed's is keyed "0").
    assert manager._endpoints.trials_created
    assert manager._endpoints.trials_created[0].algorithm_trial_key == "0"

    # The detail-page URL is surfaced on the result (top of the serialized output).
    assert result.optimization_url is not None
    assert "optimizations/opt-1" in result.optimization_url
    assert list(result.model_dump())[0] == "optimization_url"


async def test_optimizer_rejects_empty_dataset_before_creating_optimization() -> None:
    manager = _FakeManager()

    with pytest.raises(ValueError, match="non-empty dataset"):
        await _run_optimize(manager, dataset=[])

    assert manager._endpoints.created is None


async def test_optimize_finalizes_completed_with_outcome() -> None:
    manager = _FakeManager()

    await _run_optimize(manager)

    assert manager._endpoints.patched, "expected a finalize PATCH"
    optimization_id, patch = manager._endpoints.patched[-1]
    assert optimization_id == "opt-1"
    assert patch.status == "completed"
    assert patch.outcome is not None
    assert "verdict" in patch.outcome


async def test_optimize_finalizes_trials_with_resolution() -> None:
    # The success-path counterpart of _finalize_trials: every trial is marked completed and carries
    # the engine's resolution. SimpleOptimizer with a no-op mutator gives a seed ("baseline") plus one
    # non-improving child that is "rejected". (resolution="accepted" is exercised by the workflow
    # plugin's persist test, which climbs on real scores.)
    manager = _FakeManager()

    await _run_optimize(manager)

    patched = manager._endpoints.trials_patched
    assert patched, "expected each trial to be finalized"
    assert all(req.status == "completed" for _, req in patched)
    # Map the finalized trial ids back to their algorithm_trial_key (created in order as trial-1, …).
    key_by_id = {f"trial-{i + 1}": req.algorithm_trial_key for i, req in enumerate(manager._endpoints.trials_created)}
    resolution_by_key = {key_by_id[trial_id]: req.resolution for trial_id, req in patched}
    assert resolution_by_key["0"] == "baseline"  # the seed
    assert resolution_by_key["1"] == "rejected"  # the non-improving child


async def test_missing_trial_resolution_defaults_to_rejected() -> None:
    class _MissingResolutionAlgo(SimpleOptimizer):
        async def search(self, ctx: Any) -> Any:
            result = await super().search(ctx)
            result.trial_resolutions.clear()
            return result

    manager = _FakeManager()

    await _run_optimize(manager, algo=_MissingResolutionAlgo(iterations=1, mutator=_noop_mutator))

    assert manager._endpoints.patched[-1][1].status == "completed"
    assert {request.resolution for _, request in manager._endpoints.trials_patched} == {"rejected"}


async def test_optimize_marks_failed_on_search_error() -> None:
    from mistralai.evaluations.optimization.search_space import seed_values

    class _FailingAlgo(Optimizer):
        mutator = staticmethod(_noop_mutator)

        async def search(self, ctx: Any) -> Any:
            # Score the seed first so a trial exists, then fail mid-search.
            await ctx.evaluate(seed_values(ctx.tunables), gen="0", parent_id=None)
            msg = "boom"
            raise RuntimeError(msg)

    manager = _FakeManager()

    with pytest.raises(RuntimeError, match="boom"):
        await _run_optimize(manager, algo=_FailingAlgo())

    assert manager._endpoints.created is not None
    assert manager._endpoints.patched, "expected a failed PATCH"
    _, patch = manager._endpoints.patched[-1]
    assert patch.status == "failed"
    assert patch.outcome is None
    # The seed trial was created, but the SDK no longer fails trials one-by-one: the backend fails any
    # still-running trials in the same transaction as the failed optimization PATCH, so the
    # client issues no per-trial PATCH on the failure path.
    assert manager._endpoints.trials_created, "expected the seed trial to have been created"
    assert manager._endpoints.trials_patched == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"local": True},
        {"evaluation": None},
    ],
)
async def test_optimize_skips_persistence(overrides: dict[str, Any]) -> None:
    manager = _FakeManager()

    await _run_optimize(manager, **overrides)

    assert manager._endpoints.created is None
    assert manager._endpoints.patched == []
    assert manager._endpoints.trials_created == []
    for call in manager.run_calls:
        assert call["optimization_trial_id"] is None


async def test_optimize_degrades_when_project_slug_unknown() -> None:
    # Evaluation identified by slug → no project slug → optimization not persisted, runs unlinked.
    manager = _FakeManager(project_slug=None)

    await _run_optimize(manager)

    assert manager._endpoints.created is None
    assert manager._endpoints.patched == []
    assert manager._endpoints.trials_created == []
    for call in manager.run_calls:
        assert call["optimization_trial_id"] is None


# --- endpoint serialization -------------------------------------------------


async def test_create_optimization_endpoint_excludes_none() -> None:
    api = SimpleNamespace(post=AsyncMock(return_value={"id": "opt-1", "name": "Optimization #1"}))
    endpoints = _ObservabilityEndpoints(api)  # type: ignore[arg-type]

    response = await endpoints.create_optimization(
        CreateOptimizationRequest(project_slug="proj", algorithm="GEPA", source="sdk")
    )

    assert response.id == "opt-1"
    path, payload = api.post.call_args.args
    assert path == "/optimizations"
    assert payload == {"project_slug": "proj", "algorithm": "GEPA", "source": "sdk", "tags": []}


async def test_patch_optimization_endpoint_sends_status_and_outcome() -> None:
    api = SimpleNamespace(patch=AsyncMock(return_value={"id": "opt-1", "name": "Optimization #1"}))
    endpoints = _ObservabilityEndpoints(api)  # type: ignore[arg-type]

    await endpoints.patch_optimization(
        "opt-1", PatchOptimizationRequest(status="completed", outcome={"verdict": "success"})
    )

    path, payload = api.patch.call_args.args
    assert path == "/optimizations/opt-1"
    assert payload == {"status": "completed", "outcome": {"verdict": "success"}}


async def test_patch_optimization_endpoint_omits_none_outcome() -> None:
    api = SimpleNamespace(patch=AsyncMock(return_value={"id": "opt-1", "name": "Optimization #1"}))
    endpoints = _ObservabilityEndpoints(api)  # type: ignore[arg-type]

    await endpoints.patch_optimization("opt-1", PatchOptimizationRequest(status="failed"))

    _, payload = api.patch.call_args.args
    assert payload == {"status": "failed"}
