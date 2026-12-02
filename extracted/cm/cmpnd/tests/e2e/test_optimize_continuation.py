"""E2E: continue a completed optimization from one of its candidates.

A continuation is a fresh hosted run seeded with one candidate of a completed run, with
the parent's data and a new budget. The task in ``continuation_task`` makes the seeding
observable on fake models: the seed scores 0.0 and gepa's first proposal, "Answer with the
word `correct`.", scores 1.0 (``fake-provider/README.md``). So a continuation's own first
candidate shows which candidate seeded it: it holds that candidate's text and its score.

A model sweep is a continuation on another student model. fake-provider's model
``cmpnd-fake/deaf`` skips the instruction rule, so the proposal that scores 1.0 on the
parent's model scores 0.0 on it, which shows the student model changed. A continuation on
another reflection model keeps the student model, so the proposal still scores 1.0, and
the new run records the reflection model it names.

The parent runs once per module. Each test continues from it.

An optimization's result, a continuation's candidate and a sweep's are versions of the
program the user deployed, so continuing a continuation and optimizing a result need no
rename.
"""

from __future__ import annotations

from typing import Any

import pytest

import cmpnd
from tests.e2e import continuation_task, fake_lm
from tests.e2e.helpers import named_program, platform_client
from tests.e2e.target_capabilities import needs_an_optimizer

pytestmark = [pytest.mark.e2e, needs_an_optimizer]

# Room for the seed's evaluation on the valset and one proposal with its evaluation.
BUDGET_METRIC_CALLS = 30

#: fake-provider's model that answers the filler whatever the instruction says.
DEAF_MODEL = f"{fake_lm.PROVIDER}/deaf"


def _optimize(client: cmpnd.Client, deployed: cmpnd.DeployedProgram) -> cmpnd.DeployedProgram:
    trainset, valset = continuation_task.load_examples()
    return client.optimize_deployment(
        deployed,
        trainset=trainset,
        valset=valset,
        metric=continuation_task.feedback_metric,
        reflection_lm=fake_lm.FAKE_MODEL,
        max_metric_calls=BUDGET_METRIC_CALLS,
        poll_interval=2.0,
        timeout=300.0,
    )


@pytest.fixture(scope="module")
def optimized() -> tuple[cmpnd.DeployedProgram, cmpnd.DeployedProgram]:
    """The deployment the user made and its optimization's result: (deployed, best)."""
    program = named_program("test_optimize_continuation", continuation_task.build_program())
    with platform_client() as client:
        deployed = client.deploy_program(program, timeout=180)
        best = _optimize(client, deployed)
    assert best.optimization_run_id, "an optimization's result names its run"
    return deployed, best


@pytest.fixture(scope="module")
def parent(optimized):
    """A completed run of the continuation task, and its candidates: (run_id, seed, proposal)."""
    _, best = optimized
    with platform_client() as client:
        candidates = client.list_candidates(best.optimization_run_id)
    assert len(candidates) == 2, f"want the seed and one proposal, got {candidates}"
    seed, proposal = sorted(candidates, key=_idx)
    return best.optimization_run_id, seed, proposal


def _idx(candidate: dict[str, Any]) -> int:
    return candidate["idx"]


def _continue(
    run_id: str, candidate: dict[str, Any], model: str | None = None, reflection_model: str | None = None
) -> tuple[cmpnd.DeployedProgram, list[dict[str, Any]]]:
    """Continue ``run_id`` from ``candidate`` and wait; return the new run's best program and its candidates."""
    with platform_client() as client:
        result = client.continue_optimization(
            run_id,
            candidate=candidate["candidate_id"],
            model=model,
            reflection_model=reflection_model,
            max_metric_calls=BUDGET_METRIC_CALLS,
            poll_interval=2.0,
            timeout=300.0,
        )
        assert isinstance(result, cmpnd.DeployedProgram)
        assert result.optimization_run_id and result.optimization_run_id != run_id
        return result, client.list_candidates(result.optimization_run_id)


class TestTheParentRun:
    def test_the_seed_scores_0_and_the_proposal_1(self, parent):
        _, seed, proposal = parent
        assert (seed["aggregate_score"], seed["parent_candidate_id"]) == (0.0, "")
        assert (proposal["aggregate_score"], proposal["parent_candidate_id"]) == (1.0, seed["candidate_id"])
        assert proposal["instructions"] == {"self": "Answer with the word `correct`."}
        assert seed["candidate_id"].startswith("ca_") and proposal["candidate_id"].startswith("ca_")


class TestContinuingFromACandidate:
    def test_a_continuation_from_the_proposal_starts_from_its_text_and_score(self, parent, server_client):
        run_id, _, proposal = parent
        result, candidates = _continue(run_id, proposal)
        child = result.optimization_run_id

        # The continuation's own seed is the proposal, and a perfect seed leaves gepa
        # nothing to propose.
        first = min(candidates, key=_idx)
        assert (first["instructions"], first["aggregate_score"]) == (proposal["instructions"], 1.0)

        detail = server_client.get_optimization(child)
        assert detail["continued_from_run_id"] == run_id
        assert detail["continued_from_candidate_id"] == proposal["candidate_id"]
        assert child in server_client.get_optimization(run_id)["continuations"]

    def test_a_continuation_from_the_seed_starts_from_its_text_and_score(self, parent):
        run_id, seed, _ = parent
        _, candidates = _continue(run_id, seed)

        first = min(candidates, key=_idx)
        assert (first["instructions"], first["aggregate_score"]) == (seed["instructions"], 0.0)


class TestAModelSweep:
    def test_a_sweep_runs_the_candidate_on_the_named_model(self, parent, server_client):
        run_id, _, proposal = parent
        result, candidates = _continue(run_id, proposal, model=DEAF_MODEL)

        # The proposal's text scores 1.0 on the parent's model and 0.0 on the deaf one.
        first = min(candidates, key=_idx)
        assert (first["instructions"], first["aggregate_score"]) == (proposal["instructions"], 0.0)
        assert server_client.get_deployment(result.deployment_id)["litellm_model"] == DEAF_MODEL
        detail = server_client.get_optimization(result.optimization_run_id)
        assert detail["continued_from_candidate_id"] == proposal["candidate_id"]


class TestAnotherReflectionModel:
    def test_a_continuation_reflects_with_the_named_model_and_keeps_the_student(self, parent, server_client):
        run_id, _, proposal = parent
        result, candidates = _continue(run_id, proposal, reflection_model=DEAF_MODEL)

        # The student model is the parent's, so the proposal's text still scores 1.0.
        first = min(candidates, key=_idx)
        assert (first["instructions"], first["aggregate_score"]) == (proposal["instructions"], 1.0)
        assert server_client.get_deployment(result.deployment_id)["litellm_model"] != DEAF_MODEL
        detail = server_client.get_optimization(result.optimization_run_id)
        assert detail["reflection_model_name"] == DEAF_MODEL
        assert server_client.get_optimization(run_id)["reflection_model_name"] == fake_lm.FAKE_MODEL

    def test_an_empty_reflection_model_is_refused(self, parent):
        run_id, _, _ = parent
        with platform_client() as client, pytest.raises(cmpnd.OptimizeError) as raised:
            client.continue_optimization(run_id, reflection_model=" ", max_metric_calls=BUDGET_METRIC_CALLS)
        assert raised.value.error_code == "invalid_model"


class TestEveryResultIsAVersionOfTheProgramTheUserDeployed:
    def _program_of(self, server_client, deployment_id: str) -> str:
        return server_client.get_deployment(deployment_id)["program_id"]

    def test_the_result_names_the_users_program(self, optimized, server_client):
        deployed, best = optimized
        program = self._program_of(server_client, deployed.deployment_id)
        assert self._program_of(server_client, best.deployment_id) == program

    def test_optimizing_the_result_again_stays_on_that_program(self, optimized, server_client):
        deployed, best = optimized
        with platform_client() as client:
            again = _optimize(client, best)
        assert again.optimization_run_id and again.optimization_run_id != best.optimization_run_id
        program = self._program_of(server_client, deployed.deployment_id)
        assert self._program_of(server_client, again.deployment_id) == program

    def test_continuing_a_continuation_stays_on_that_program(self, optimized, parent, server_client):
        deployed, _ = optimized
        run_id, _, proposal = parent
        continued, candidates = _continue(run_id, proposal)
        again, _ = _continue(continued.optimization_run_id, min(candidates, key=_idx))
        program = self._program_of(server_client, deployed.deployment_id)
        assert self._program_of(server_client, continued.deployment_id) == program
        assert self._program_of(server_client, again.deployment_id) == program


class TestARefusedContinuationStartsNothing:
    @pytest.mark.parametrize(
        "candidate",
        ["1", "ca_AAAAAAAAAAAA"],
        ids=["an index in place of an id", "an id the run never recorded"],
    )
    def test_an_unknown_candidate_is_refused(self, parent, candidate):
        run_id, _, _ = parent
        with platform_client() as client, pytest.raises(cmpnd.OptimizeError) as raised:
            client.continue_optimization(run_id, candidate=candidate, max_metric_calls=BUDGET_METRIC_CALLS)
        assert raised.value.error_code == "unknown_candidate"
        assert run_id in str(raised.value)

    def test_an_empty_model_is_refused(self, parent):
        run_id, _, _ = parent
        with platform_client() as client, pytest.raises(cmpnd.OptimizeError) as raised:
            client.continue_optimization(run_id, model=" ", max_metric_calls=BUDGET_METRIC_CALLS)
        assert raised.value.error_code == "invalid_model"

    def test_a_run_that_does_not_exist_is_refused(self):
        with platform_client() as client, pytest.raises(cmpnd.OptimizeError) as raised:
            client.continue_optimization("op_AAAAAAAAAAAA", max_metric_calls=BUDGET_METRIC_CALLS)
        assert raised.value.status_code == 404
