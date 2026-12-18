"""E2E: an optimization runs the author's own instruction proposer.

Two runs, each with a proposer the client declares, against the review app's own
optimizer, executors and egress. Every check reads serve's API.

- The documented proposer, `python-sdk/examples/generalizing_proposer.py`, runs to a
  completed result, in kernels (`proposal_kernels`), on the model its binding names.
  Its traces show the split: the program's rollouts spend the program's model and the
  proposer's turns spend the proposer binding's, so neither is served on the other's
  authority.
- A proposer that refuses every task ends its run: serve settles it `failed`, the
  reason names the proposer, and the run still reports the kernels its proposer ran in.
  A search that spends its budget through those refusals and reports the seed
  candidate as its result is the silent failure this test forbids.

The run's models are the fake models, so fake-provider answers every call. Its answer
for an output field with no demo is a fixed filler, which differs from the instruction
the program ships with, so the documented proposer always has a rewrite to return
(`fake-provider/README.md`).
"""

from __future__ import annotations

import importlib.util
import pathlib
import sys

import dspy
import pytest

import cmpnd
from tests.e2e import fake_lm, helpers, optimization_evidence
from tests.e2e.target_capabilities import needs_an_optimizer, needs_the_fake_model_credential

pytestmark = [pytest.mark.e2e, needs_an_optimizer, needs_the_fake_model_credential]

# The workers require a budget term. Small, because each test waits for its run to settle.
BUDGET_METRIC_CALLS = 12

# The binding name the documented proposer selects its model by (`lms["proposer-lm"]`).
PROPOSER_BINDING = "proposer-lm"

# The model the proposer binding names. The review app's fake-provider answers any
# `cmpnd-fake/` model, so the proposer gets a name of its own, and its calls are told
# apart from the program's (`fake_lm.FAKE_MODEL`) by the model each LM span names.
PROPOSER_MODEL = f"{fake_lm.MODEL_PREFIX}proposer"
REFLECTION_MODEL = f"{fake_lm.MODEL_PREFIX}reflection"

# What the refusing proposer raises. A module constant, so it travels with the function
# into the kernel.
PROPOSER_REFUSAL = "this proposer refuses every task it is handed"

EXAMPLES = [
    {"question": "What colour is the sky on a clear day?", "answer": "blue"},
    {"question": "How many legs does a spider have?", "answer": "eight"},
    {"question": "What is the capital of France?", "answer": "paris"},
    {"question": "What gas do plants take in?", "answer": "carbon dioxide"},
]


class ShortAnswer(dspy.Signature):
    """Answer the question with a single lowercase word or phrase."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def feedback_metric(gold, pred, trace=None, pred_name=None, pred_trace=None):
    """Exact match with partial credit for a wrong answer, so the seed scores above zero and below one.

    A seed with a perfect score ends the search before any proposal, and the proposer
    is what these tests drive.
    """
    import dspy

    got = str(getattr(pred, "answer", "") or "").strip().lower()
    want = str(getattr(gold, "answer", "") or "").strip().lower()
    if got == want:
        return dspy.Prediction(score=1.0, feedback="exactly right")
    if got:
        return dspy.Prediction(
            score=0.25, feedback=f"answered {got!r} but the expected answer is {want!r}; answer in one lowercase word"
        )
    return dspy.Prediction(score=0.0, feedback=f"answered nothing; the expected answer is {want!r}")


def refuse_every_proposal(candidate, reflective_dataset, components):
    """A proposer that never works. GEPA swallows each refusal per task, so the run must end it."""
    raise RuntimeError(PROPOSER_REFUSAL)


def documented_proposer():
    """`examples/generalizing_proposer.propose`, loaded as a module registered in `sys.modules`.

    The SDK recovers a proposer's source through `sys.modules`, so the module must be
    registered there, as an ordinary import registers a user's own proposer.
    """
    if "generalizing_proposer" not in sys.modules:
        path = pathlib.Path(__file__).resolve().parents[2] / "examples" / "generalizing_proposer.py"
        spec = importlib.util.spec_from_file_location("generalizing_proposer", path)
        assert spec is not None and spec.loader is not None
        module = importlib.util.module_from_spec(spec)
        sys.modules["generalizing_proposer"] = module
        spec.loader.exec_module(module)
    return sys.modules["generalizing_proposer"].propose


@pytest.fixture(scope="module")
def trainset():
    return [dspy.Example(**row).with_inputs("question") for row in EXAMPLES]


def deploy() -> tuple[str, str]:
    """A fresh program per run, so each run's rows stay apart on a shared review app.

    Returns the deployment's id and its program's name.
    """
    named = helpers.named_program("test_optimize_custom_proposer", dspy.Predict(ShortAnswer))
    return str(helpers.platform_client().deploy_program(named, metric=feedback_metric, timeout=180)), named.name


def optimize(deployment_id: str, trainset, proposer, lms: dict[str, str]):
    return helpers.platform_client().optimize_deployment(
        deployment_id,
        optimizer="gepa",
        trainset=trainset,
        valset=trainset,
        metric=feedback_metric,
        reflection_lm=REFLECTION_MODEL,
        proposer=proposer,
        lms=lms,
        max_metric_calls=BUDGET_METRIC_CALLS,
        poll_interval=2.0,
        timeout=300.0,
    )


def test_the_documented_proposer_completes_a_run(trainset, server_client):
    deployment_id, program_name = deploy()

    result = optimize(deployment_id, trainset, documented_proposer(), {PROPOSER_BINDING: PROPOSER_MODEL})

    # `optimize_deployment` returns only when serve's status route answers "completed".
    assert result.deployment_id, "the optimization returned no deployment"
    assert result.score is not None, "the optimization returned no score, so its terminal poll carried none"
    assert server_client.get_deployment(result.deployment_id)["status"] == "ready"
    run_id = result.optimization_run_id
    assert run_id, "the optimization names no run"

    # The proposer is untrusted code, so it runs in a fresh kernel per proposal, and
    # this count is the only place on the path that says so.
    run = optimization_evidence.settled_run(server_client, run_id, field="proposal_kernels")
    assert run["status"] == "completed", f"run {run_id} is {run['status']!r}, want 'completed'"
    assert run["proposal_kernels"] >= 2, (
        f"run {run_id} reports {run['proposal_kernels']} proposal kernels, so its proposer never ran in a sandbox"
    )

    # The probe can publish the first reflection trace before the custom proposer runs.
    def with_proposal():
        rows = optimization_evidence.run_traces(
            server_client, program_name=program_name, run_id=run_id, phases=("rollout", "reflection")
        )
        return rows if sum(optimization_evidence.phase_of(row) == "reflection" for row in rows) >= 2 else []

    rows = helpers.poll_until(with_proposal, timeout=optimization_evidence.TRACES_SECONDS)
    assert rows, "expected reflection traces for both preflight and the custom proposer"
    models = optimization_evidence.lm_models_by_phase(server_client, rows, phases_with_calls=("rollout", "reflection"))
    # Only the probe uses the ambient reflection model. Every rewrite must use proposer-lm.
    assert models["reflection"].pop(optimization_evidence.wire_model(REFLECTION_MODEL), 0) == 1, models
    optimization_evidence.assert_each_phase_spent_its_binding(
        models, {"rollout": fake_lm.FAKE_MODEL, "reflection": PROPOSER_MODEL}
    )


def test_a_proposer_that_refuses_every_task_fails_its_run(trainset, server_client):
    deployment_id, _ = deploy()

    with pytest.raises(cmpnd.OptimizeFailed) as refused:
        optimize(deployment_id, trainset, refuse_every_proposal, {})

    assert "proposer" in (refused.value.error or "").lower(), (
        f"the caller was told {refused.value.error!r}, which does not name the proposer that stopped the run"
    )
    assert refused.value.optimization_id, "the refusal names no optimization run"
    run = server_client.get_optimization(refused.value.optimization_id)
    assert run["status"] == "failed", f"run {run['run_id']} is {run['status']!r}, want 'failed'"
    assert "proposer" in (run.get("error_message") or "").lower(), (
        f"run {run['run_id']} records {run.get('error_message')!r}, which does not name the proposer"
    )
    assert run["total_candidates"] <= 1, (
        f"run {run['run_id']} holds {run['total_candidates']} candidates, but a proposer that refuses "
        "every task cannot produce one beyond the seed"
    )
    # Serve's own word for how the run ended, beside the execution API's status.
    settled = optimization_evidence.settlement(server_client, deployment_id, refused.value.optimization_id)
    assert settled == "failed", f"serve settled run {run['run_id']} {settled!r}, want 'failed'"
    # The proposer ran and refused, which is a different ending from a proposer that was
    # never reached, and the kernel count is what tells the two apart.
    run = optimization_evidence.settled_run(server_client, refused.value.optimization_id, field="proposal_kernels")
    assert run["proposal_kernels"] >= 2, (
        f"run {run['run_id']} reports {run['proposal_kernels']} proposal kernels, so its proposer never ran"
    )
