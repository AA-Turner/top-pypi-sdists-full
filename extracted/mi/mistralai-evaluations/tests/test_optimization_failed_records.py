"""optimize() runs a candidate's failed records once more before scoring it, and reports what still fails."""

from collections import Counter
from types import SimpleNamespace
from typing import Any

import pytest

from mistralai.evaluations import Evaluator, Mistral, TaskContext, Tunable
from mistralai.evaluations import _managers as _managers_module
from mistralai.evaluations.models import EvaluationRun, EvaluationRunRecord, Generation, _Score
from mistralai.evaluations.optimization import MutationResult, SimpleOptimizer
from mistralai.evaluations.optimization.reflection import build_diagnosis_prompt
from mistralai.evaluations.optimization.search_space import TunableSystem
from mistralai.evaluations.optimization.types import MutationRequest


async def test_a_saved_run_patches_the_records_the_backend_selects(monkeypatch: pytest.MonkeyPatch) -> None:
    manager = Mistral(api_key="test").evaluation
    patched: list[Any] = []

    async def second_record_failed(run_id: str, dataset: Any) -> list[Any]:
        return [_managers_module._RetrySelection(global_index=1, source_input_record_id="in-2")]

    async def get_run(run_id: str) -> Any:
        return SimpleNamespace(evaluators=[SimpleNamespace(name="e", num_scores=1, id="ev-1")])

    async def patch_failed_output_records(run_id: str, request: Any) -> None:
        patched.append(request)

    monkeypatch.setattr(manager, "_select_retryable_records", second_record_failed)
    monkeypatch.setattr(manager.beta, "get_run", get_run)
    monkeypatch.setattr(manager._endpoints, "patch_failed_output_records", patch_failed_output_records)
    evaluator = Evaluator(name="e", scorer=lambda record, output: 1.0)
    run = EvaluationRun(
        task=lambda record: "ok",
        evaluators=[evaluator],
        dataset=[{"q": 1}, {"q": 2}],
        output_records=[
            EvaluationRunRecord(
                input_record={"q": 1}, generations=[Generation(output="ok", scores={"e": [_Score(value=1.0)]})]
            ),
            EvaluationRunRecord(input_record={"q": 2}, generations=[Generation(status="error", error="boom")]),
        ],
        run_id="r1",
    )

    assert await manager._retry_failed_records_in_place(run) == 1
    assert run.failed_record_count == 0
    assert run.statistics["e"].count == 2
    assert len(patched) == 1


async def test_optimize_retries_failed_records_once_and_reports_what_still_fails() -> None:
    attempts: Counter[tuple[Any, str]] = Counter()
    parents: list[MutationRequest] = []

    async def task(ctx: TaskContext) -> str:
        key = (ctx.system.params["x"], ctx.input_record["q"])
        attempts[key] += 1
        if ctx.input_record["q"] == "flaky" and attempts[key] == 1:
            msg = "transient"
            raise RuntimeError(msg)
        if ctx.input_record["q"] == "broken":
            msg = "always"
            raise RuntimeError(msg)
        return "ok"

    async def mutator(request: MutationRequest) -> MutationResult:
        parents.append(request)
        return MutationResult(overrides={"x": 1}, hypothesis="try 1")

    await Mistral(api_key="test").evaluation.optimize(
        system=TunableSystem(name="sys", params={"x": Tunable(seed=0, bounds=(0, 10))}),
        task=task,
        dataset=[{"q": "ok"}, {"q": "flaky"}, {"q": "broken"}],
        evaluators=[Evaluator(name="correctness", scorer=lambda record, output: 0.5)],
        algo=SimpleOptimizer(iterations=1, mutator=mutator),
        local=True,
    )

    # Each failed record ran twice, the others once: the flaky one is scored, the broken one still fails.
    assert attempts[(0, "ok")] == 1
    assert attempts[(0, "flaky")] == 2
    assert attempts[(0, "broken")] == 2
    report = parents[0].parent.gate_report
    assert report[0]["records"] == 3
    assert report[0]["failed_records"] == 1
    assert "correctness: avg 0.500 on 2/3 records, 1 failed" in build_diagnosis_prompt(parents[0])
