"""A workflow with a Decision check step loads: the type, its question and bars, and the routes its next steps carry."""

import pytest
from pydantic import ValidationError

from xpander_sdk.models.orchestrations import (
    OrchestrationDecisionCheckNode,
    OrchestrationDecisionCheckOutput,
    OrchestrationNode,
    OrchestrationNodeType,
    OrchestrationSendToEndNode,
)


def test_a_saved_decision_check_loads_with_its_settings():
    node = OrchestrationNode.model_validate({
        "id": "check",
        "type": "decision_check",
        "next_node_ids": ["fix", "close"],
        "definition": {"question": "Is it a bug?", "yes_at": 0.75, "no_at": 0.2},
    })
    assert node.type == OrchestrationNodeType.DecisionCheck
    assert isinstance(node.definition, OrchestrationDecisionCheckNode)
    assert (node.definition.question, node.definition.yes_at, node.definition.no_at) == ("Is it a bug?", 0.75, 0.2)


def test_bars_default_and_crossed_ones_still_load_as_a_decision_check():
    assert OrchestrationDecisionCheckNode(question="q").model_dump() == {"question": "q", "yes_at": 0.8, "no_at": 0.3}
    # the platform refuses crossed bars on save; loading never turns the step into another definition type
    node = OrchestrationNode.model_validate({"type": "decision_check", "definition": {"question": "q", "yes_at": 0.2, "no_at": 0.6}})
    assert isinstance(node.definition, OrchestrationDecisionCheckNode)


def test_other_definitions_still_load_as_themselves():
    node = OrchestrationNode.model_validate({"type": "send_to_end", "definition": {"message": "done"}})
    assert isinstance(node.definition, OrchestrationSendToEndNode)


def test_the_output_is_answer_confidence_and_reason():
    out = OrchestrationDecisionCheckOutput(answer="unsure", confidence=0.5, reason="cannot tell")
    assert out.model_dump() == {"answer": "unsure", "confidence": 0.5, "reason": "cannot tell"}
    with pytest.raises(ValidationError):
        OrchestrationDecisionCheckOutput(answer="maybe", confidence=0.5)
