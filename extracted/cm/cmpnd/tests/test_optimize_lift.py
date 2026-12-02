"""Deterministic optimization-lift proof (CMP-254, built on CMP-255's fake LM).

This restores the ``optimized > baseline`` assertion that real-LM variance
forced us to delete from the optimize-loop tests (``0.4 > 0.4`` flaked). It runs
``dspy.BootstrapFewShot`` in-process against the deterministic fake LM with a
``lift_responder`` whose answer is conditioned on the optimizer's footprint
(few-shot demos), so the lift is exact and reproducible:

- a bare program sees no demos and doesn't know the valset golds → scores 0;
- ``BootstrapFewShot`` collects demos from the trainset (the responder answers
  trainset inputs correctly so they're collectable);
- the optimized program carries those demos → scores 100.

Fully in-process: no backend, no network, no third-party provider. This is the
deterministic home for the *lift* assertion; the optimize *loop* wiring is
covered by the (real-LM, completion-only) tests under ``tests/real_models/``.
"""

from __future__ import annotations

import dspy
import litellm
import pytest

from tests.e2e import fake_lm

# (input value -> gold answer) for every example, trainset and valset alike.
_CAPITALS = {
    "What is the capital of France?": "Paris",
    "What is the capital of Italy?": "Rome",
    "What is the capital of Japan?": "Tokyo",
    "What is the capital of Spain?": "Madrid",
    "What is the capital of Germany?": "Berlin",
    "What is the capital of Egypt?": "Cairo",
}


class CapitalQA(dspy.Signature):
    """Answer the question with the capital city."""

    question: str = dspy.InputField()
    answer: str = dspy.OutputField()


def _examples(pairs: list[tuple[str, str]]) -> list[dspy.Example]:
    return [dspy.Example(question=q, answer=a).with_inputs("question") for q, a in pairs]


def _exact_match(example: dspy.Example, prediction: dspy.Prediction, trace: object = None) -> bool:
    return example.answer.strip().lower() == (prediction.answer or "").strip().lower()


@pytest.fixture
def datasets() -> tuple[list[dspy.Example], list[dspy.Example]]:
    items = list(_CAPITALS.items())
    return _examples(items[:3]), _examples(items[3:])


@pytest.fixture(autouse=True)
def _register_lift_responder(datasets: tuple[list[dspy.Example], list[dspy.Example]]):
    """Register the optimizer-conditioned responder; restore the map afterwards."""
    saved = list(litellm.custom_provider_map)
    trainset, _valset = datasets
    trainset_inputs = {ex.question for ex in trainset}
    fake_lm.register(fake_lm.lift_responder(_CAPITALS, trainset_inputs, input_field="question"))
    yield
    litellm.custom_provider_map = saved


def test_bootstrap_fewshot_lifts_score_deterministically(
    datasets: tuple[list[dspy.Example], list[dspy.Example]],
):
    trainset, valset = datasets
    evaluate = dspy.Evaluate(devset=valset, metric=_exact_match, num_threads=1, display_progress=False)

    with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)):
        baseline = dspy.Predict(CapitalQA)
        baseline_score = evaluate(baseline).score

        optimizer = dspy.BootstrapFewShot(metric=_exact_match, max_bootstrapped_demos=3, max_labeled_demos=0)
        optimized = optimizer.compile(dspy.Predict(CapitalQA), trainset=trainset)
        optimized_score = evaluate(optimized).score

    # The optimizer actually collected demos from the trainset...
    assert len(optimized.demos) > 0
    # ...and the lift is exact: no demos -> all valset wrong; demos -> all right.
    assert baseline_score == 0.0
    assert optimized_score == 100.0
    assert optimized_score > baseline_score


def test_baseline_program_answers_wrong_without_demos():
    """The mechanism's floor: a bare program on an unseen (valset) input misses."""
    with dspy.context(lm=dspy.LM(fake_lm.FAKE_MODEL, cache=False)):
        pred = dspy.Predict(CapitalQA)(question="What is the capital of Spain?")
    assert pred.answer != "Madrid"
