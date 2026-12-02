"""parse_proposal — turning the mutator's JSON into a valid MutationResult."""

import json

from mistralai.evaluations.optimization.reflection import (
    build_diagnosis_prompt,
    build_mutation_prompt,
    parse_proposal,
)
from mistralai.evaluations.optimization.search_space import Scalar, Tunable
from mistralai.evaluations.optimization.types import Candidate, MutationRequest

_TUNABLES = {"x": Tunable(seed=1, bounds=(0, 10)), "instruction": Tunable(seed="seed")}
_PARENT: dict[str, Scalar] = {"x": 5, "instruction": "parent"}


def test_parse_proposal_applies_valid_values() -> None:
    result = parse_proposal(json.dumps({"x": 8, "instruction": "new"}), _TUNABLES, _PARENT)
    assert result.overrides == {"x": 8, "instruction": "new"}


def test_parse_proposal_keeps_parent_on_null_or_missing() -> None:
    # An explicit JSON null (x) and an omitted key (instruction) both mean "no proposal":
    # keep the parent's current value rather than coercing None into a bogus scalar.
    result = parse_proposal(json.dumps({"x": None}), _TUNABLES, _PARENT)
    assert result.overrides == {"x": 5, "instruction": "parent"}


def _collapsed_request() -> MutationRequest:
    """A degenerate parent: high aggregate (0.5) masking an accuracy collapse (0.0) that fails
    the accuracy gate — the mutator must be told *why* it was rejected, not just that it was."""
    parent = Candidate(
        overrides={"instruction": "summarize"},
        gen="1",
        parent_id=None,
        aggregate=0.5,
        passed_goals=False,
        gate_report=[
            {"name": "accuracy", "avg": 0.0, "target": ">= 0.4", "actual": 0.0, "passed": False},
            {"name": "conciseness", "avg": 1.0, "target": None, "actual": None, "passed": None},
        ],
    )
    return MutationRequest(parent=parent, tunables={"instruction": Tunable(seed="summarize")})


def test_diagnosis_prompt_surfaces_gate_breakdown() -> None:
    prompt = build_diagnosis_prompt(_collapsed_request())
    # The collapsed metric, its target, its actual value, and the verdict must all be explicit...
    assert "accuracy" in prompt and "0.000" in prompt
    assert "[>= 0.4]" in prompt and "FAILED" in prompt
    assert "conciseness" in prompt and "1.000" in prompt
    # ...and the overall rejection must be stated, not inferred from the aggregate.
    assert "gates passed: no" in prompt.lower()


def test_mutation_prompt_surfaces_gate_breakdown() -> None:
    prompt = build_mutation_prompt(_collapsed_request(), diagnosis="accuracy is failing")
    assert "[>= 0.4]" in prompt and "FAILED" in prompt
    assert "gates passed: no" in prompt.lower()


def test_gate_breakdown_reports_the_targeted_statistic() -> None:
    # A goal on min (not avg) must be shown against min, not the (higher, passing-looking) avg.
    parent = Candidate(
        overrides={},
        gen="1",
        parent_id=None,
        passed_goals=False,
        gate_report=[{"name": "coverage", "avg": 0.72, "target": "min >= 0.8", "actual": 0.30, "passed": False}],
    )
    prompt = build_diagnosis_prompt(MutationRequest(parent=parent, tunables={"x": Tunable(seed=1)}))
    assert "avg 0.720" in prompt  # the objective value
    assert "[min >= 0.8] actual 0.300 → FAILED" in prompt  # gate evaluated on the right stat
