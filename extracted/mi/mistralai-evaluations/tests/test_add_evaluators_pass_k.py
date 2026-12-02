from types import SimpleNamespace
from typing import Any, cast

import pytest

from mistralai.evaluations._endpoints import _ObservabilityEndpoints
from mistralai.evaluations._managers import _EvaluationBeta
from mistralai.evaluations.api_models import AddEvaluatorsRequest, EvaluatorRequest
from mistralai.evaluations.statistic import PassStatisticSpec, Statistic


class _FakeEndpoints:
    def __init__(self, num_generations: int | None) -> None:
        self.num_generations = num_generations
        self.get_run_calls = 0
        self.sent: AddEvaluatorsRequest | None = None

    async def get_run(self, run_id: str) -> Any:
        self.get_run_calls += 1
        return SimpleNamespace(num_generations=self.num_generations)

    async def add_evaluators(self, run_id: str, payload: AddEvaluatorsRequest) -> Any:
        self.sent = payload
        return None


def _sent_ks(endpoints: _FakeEndpoints) -> list[int | None]:
    assert endpoints.sent is not None
    statistics = endpoints.sent.evaluators[0].statistics or []
    return [spec.k for spec in statistics if isinstance(spec, PassStatisticSpec)]


@pytest.mark.asyncio
async def test_add_evaluators_resolves_pass_k_from_the_run() -> None:
    endpoints = _FakeEndpoints(num_generations=5)
    beta = _EvaluationBeta(cast(_ObservabilityEndpoints, endpoints))
    evaluator = EvaluatorRequest(
        name="correct",
        num_scores=1,
        statistics=[Statistic.pass_at(threshold=1), Statistic.pass_k(k=3, threshold=1)],
    )

    await beta.add_evaluators("run-1", evaluators=[evaluator])

    assert _sent_ks(endpoints) == [5, 3]
    assert endpoints.get_run_calls == 1


@pytest.mark.asyncio
async def test_add_evaluators_without_unresolved_pass_k_does_not_read_the_run() -> None:
    endpoints = _FakeEndpoints(num_generations=5)
    beta = _EvaluationBeta(cast(_ObservabilityEndpoints, endpoints))
    evaluator = EvaluatorRequest(name="correct", num_scores=1, statistics=[Statistic.pass_at(k=2, threshold=1)])

    await beta.add_evaluators("run-1", evaluators=[evaluator])

    assert _sent_ks(endpoints) == [2]
    assert endpoints.get_run_calls == 0
