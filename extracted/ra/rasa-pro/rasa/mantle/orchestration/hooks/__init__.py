"""Orchestrator / processor call-site helpers for Mantle insertion-point hooks."""

from rasa.mantle.hooks.outgoing_message import (
    OutgoingMessageDecision,
    apply_outgoing_message_hooks,
    has_outgoing_message_hooks,
)
from rasa.mantle.orchestration.hooks.incoming_message import (
    apply_incoming_message_hooks,
    mark_logged_user_utterance_discarded,
)
from rasa.mantle.orchestration.hooks.knowledge_query import apply_knowledge_query_hooks
from rasa.mantle.orchestration.hooks.knowledge_results import (
    apply_knowledge_results_hooks,
)
from rasa.mantle.orchestration.hooks.model_request import apply_model_request_hooks
from rasa.mantle.orchestration.hooks.model_response import (
    ModelResponseHookResult,
    apply_model_response_hooks,
)
from rasa.mantle.orchestration.hooks.outgoing_message import (
    resolve_outgoing_rejection_fallback,
)
from rasa.mantle.orchestration.hooks.tool_call import (
    PreflightedToolCall,
    ToolCallPreflightResult,
    preflight_tool_calls,
)
from rasa.mantle.orchestration.hooks.tool_result import (
    ToolResultHookOutcome,
    apply_tool_result_hooks,
)
from rasa.mantle.orchestration.hooks.turn_lifecycle import (
    fire_turn_finished,
    fire_turn_started,
    turn_finished_status,
)

__all__ = [
    "ModelResponseHookResult",
    "OutgoingMessageDecision",
    "PreflightedToolCall",
    "ToolCallPreflightResult",
    "ToolResultHookOutcome",
    "apply_incoming_message_hooks",
    "apply_knowledge_query_hooks",
    "apply_knowledge_results_hooks",
    "apply_model_request_hooks",
    "apply_model_response_hooks",
    "apply_outgoing_message_hooks",
    "apply_tool_result_hooks",
    "fire_turn_finished",
    "fire_turn_started",
    "has_outgoing_message_hooks",
    "mark_logged_user_utterance_discarded",
    "preflight_tool_calls",
    "resolve_outgoing_rejection_fallback",
    "turn_finished_status",
]
