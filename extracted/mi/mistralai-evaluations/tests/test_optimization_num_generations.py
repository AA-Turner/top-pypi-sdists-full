"""A custom optimizer runs one evaluation with replicas: ``ctx.evaluate(..., num_generations=...)``."""

from __future__ import annotations

from typing import Any

import pytest

from mistralai.evaluations import Evaluator, Mistral, TaskContext, Tunable
from mistralai.evaluations.models import Evaluation, Project
from mistralai.evaluations.optimization import runtime
from mistralai.evaluations.optimization.search_space import TunableSystem, seed_values
from mistralai.evaluations.optimization.types import (
    Candidate,
    OptimizationResult,
    OptimizeContext,
    Optimizer,
    OptimizeVariantRaw,
    TrialResolution,
)
from tests.test_optimization_persistence import _FakeManager, _noop_mutator


class _ReplicatedTestOptimizer(Optimizer):
    """Scores the seed on val once and on test with replicas, as Optimus Prime does."""

    mutator = staticmethod(_noop_mutator)

    def __init__(self, *, test_generations: Any = 3) -> None:
        self.test_generations = test_generations
        self.candidates: dict[str, Candidate] = {}

    async def search(self, ctx: OptimizeContext) -> OptimizationResult:
        groups = self.split_dataset(ctx.dataset, ["val", "test"], split="split")
        overrides = seed_values(ctx.tunables)
        val = await ctx.evaluate(overrides, dataset=groups["val"], gen="0", parent_id=None, observation_type="val")
        test = await ctx.evaluate(
            overrides,
            dataset=groups["test"],
            gen="0",
            parent_id=None,
            observation_type="test",
            num_generations=self.test_generations,
        )
        self.candidates = {"val": val, "test": test}
        variant = OptimizeVariantRaw(params=dict(val.overrides), score=val.aggregate, run_id=val.run_id)
        return OptimizationResult(
            baseline=variant,
            optimized=variant,
            improvement=0.0,
            improved=False,
            trial_resolutions={"0": TrialResolution.BASELINE},
            candidates=[val, test],
        )


def _dataset() -> list[dict[str, Any]]:
    return [{"q": 1, "split": "val"}, {"q": 2, "split": "val"}, {"q": 3, "split": "test"}, {"q": 4, "split": "test"}]


async def test_one_optimization_runs_val_once_and_test_three_times_on_the_same_trial() -> None:
    manager = _FakeManager()

    await runtime.optimize(
        manager,
        task=lambda record: "out",
        evaluators=[Evaluator(name="score", scorer=lambda record, output: 1.0)],
        system=TunableSystem(name="sys", params={"x": Tunable(seed=1, bounds=(0, 10))}),
        dataset=_dataset(),
        algo=_ReplicatedTestOptimizer(),
        project=Project(name="p"),
        evaluation=Evaluation(name="e"),
    )

    runs = {call["optimization_observation_type"]: call for call in manager.run_calls}
    assert runs["val"]["num_generations"] == 1
    assert runs["test"]["num_generations"] == 3
    # Both runs are observations of the seed's trial: the test run stays attached to the optimization.
    assert len(manager._endpoints.trials_created) == 1
    assert runs["val"]["optimization_trial_id"] == runs["test"]["optimization_trial_id"] == "trial-1"


async def test_none_keeps_the_value_given_to_optimize() -> None:
    manager = _FakeManager()

    await runtime.optimize(
        manager,
        task=lambda record: "out",
        evaluators=[Evaluator(name="score", scorer=lambda record, output: 1.0)],
        system=TunableSystem(name="sys", params={"x": Tunable(seed=1, bounds=(0, 10))}),
        dataset=_dataset(),
        algo=_ReplicatedTestOptimizer(test_generations=None),
        num_generations=2,
        project=Project(name="p"),
        evaluation=Evaluation(name="e"),
    )

    assert [call["num_generations"] for call in manager.run_calls] == [2, 2]


async def test_the_test_run_records_three_generations_per_record() -> None:
    calls: list[int] = []

    async def task(ctx: TaskContext) -> str:
        calls.append(ctx.input_record["q"])
        return "ok"

    algo = _ReplicatedTestOptimizer()
    await Mistral(api_key="test").evaluation.optimize(
        system=TunableSystem(name="sys", params={"x": Tunable(seed=0, bounds=(0, 10))}),
        task=task,
        dataset=_dataset(),
        evaluators=[Evaluator(name="score", scorer=lambda record, output: 1.0)],
        algo=algo,
        local=True,
    )

    # The val records (1, 2) ran once, the test records (3, 4) three times each.
    assert sorted(calls) == [1, 2, 3, 3, 3, 4, 4, 4]
    assert algo.candidates["test"].statistics["score"].count == 6
    assert algo.candidates["val"].statistics["score"].count == 2


@pytest.mark.parametrize(
    ("value", "error", "message"),
    [
        (0, ValueError, "between 1 and 100, got 0"),
        (101, ValueError, "between 1 and 100, got 101"),
        (True, TypeError, "must be an int, got bool"),
        (2.0, TypeError, "must be an int, got float"),
    ],
)
async def test_an_invalid_value_fails_before_the_trial_is_created(value: Any, error: type, message: str) -> None:
    manager = _FakeManager()

    with pytest.raises(error, match=message):
        await runtime.optimize(
            manager,
            task=lambda record: "out",
            evaluators=[Evaluator(name="score", scorer=lambda record, output: 1.0)],
            system=TunableSystem(name="sys", params={"x": Tunable(seed=1, bounds=(0, 10))}),
            dataset=_dataset(),
            algo=_ReplicatedTestOptimizer(test_generations=value),
            project=Project(name="p"),
            evaluation=Evaluation(name="e"),
        )

    # Only the val run ran: the test call failed before its run, and created no other trial.
    assert [call["optimization_observation_type"] for call in manager.run_calls] == ["val"]
    assert len(manager._endpoints.trials_created) == 1
