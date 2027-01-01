"""Facts one model call needs to decide which built-in tools to offer.

The object is frozen so a definition can only read this turn. The offered
list is built from it, and the ``listen`` definition decides whether
``listen`` is offered from the executor facts stored here.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from rasa.mantle.config.builtin_tool_constraints import knowledge_search_offered

if TYPE_CHECKING:
    from rasa.mantle.agent_archive.bootstrap import AgentBootstrap
    from rasa.mantle.memory.correctable import CorrectableMemoryItem
    from rasa.mantle.memory.field import MemoryField
    from rasa.mantle.state.pending_tool_confirmation import PendingToolConfirmation
    from rasa.mantle.tools.mcp_runtime import MCPRuntime


@dataclass(frozen=True)
class ToolOfferContext:
    """Everything a built-in tool reads to decide its schema and offer.

    The first fields are the facts the offer builder reads for schemas.
    The remaining fields are the executor and turn facts the ``listen``
    rules need, so a definition never calls the executor or the orchestrator.

    Attributes:
        bootstrap: Loaded model bundle (catalog, tools, project memory).
        memory_values: Current memory values used for routing and gates.
        mcp_runtime: Processor-owned MCP runtime, if any.
        active_target_id: Target id of the active stack frame, if any.
        settable_fields: Memory names exposed on ``set_memory`` this turn.
        settable_descriptions: Field name to description for ``set_memory``.
        correctable_memory_items: Earlier values ``set_memory`` can revise.
        knowledge_available: Whether a knowledge base is configured, before
            the builder's ``search_knowledge`` constraint is applied.
        knowledge_searched: Whether ``search_knowledge`` already ran this turn.
        pending_tool_confirmation: Pending ``requires_confirmation`` payload.
        listen_requires_reply: Whether offered ``listen`` needs an
            acknowledgement. The orchestrator computes this; it also drives
            the turn loop.
        is_voice: Whether the turn is on a voice channel.
        allowed_target_ids: FAISS-filtered ``activate`` targets, or ``None``.
        paused_block_ids: Same-skill blocks parked under the active frame.
        extra_memory_fields: Memory fields for qualified ``set_memory`` names.
        has_active_collect_step: Whether a collect step is active.
        collect_question_already_asked: Whether that collect question was
            already asked in an earlier turn.
        engine_repeats_active_collect: Whether the engine will repeat the
            active collect question after a text reply.
        agent_spoke_this_turn: Whether the agent already sent a non-filler
            message this turn.
        listen_enabled: Whether the builder left ``listen`` enabled.
    """

    bootstrap: "AgentBootstrap"
    memory_values: Mapping[str, Any]
    mcp_runtime: Optional["MCPRuntime"] = None
    active_target_id: Optional[str] = None
    settable_fields: Optional[Sequence[str]] = None
    settable_descriptions: Optional[Mapping[str, Optional[str]]] = None
    correctable_memory_items: Optional[Sequence["CorrectableMemoryItem"]] = None
    knowledge_available: bool = False
    knowledge_searched: bool = False
    pending_tool_confirmation: Optional["PendingToolConfirmation"] = None
    listen_requires_reply: bool = False
    is_voice: bool = False
    allowed_target_ids: Optional[Sequence[str]] = None
    paused_block_ids: Sequence[str] = ()
    extra_memory_fields: Optional[Mapping[str, "MemoryField"]] = None
    has_active_collect_step: bool = False
    collect_question_already_asked: bool = False
    engine_repeats_active_collect: bool = False
    agent_spoke_this_turn: bool = False
    listen_enabled: bool = True

    def knowledge_search_is_offered(self) -> bool:
        """Return whether ``search_knowledge`` is offered after constraints."""
        return knowledge_search_offered(
            self.bootstrap.agent.orchestrator.tool_constraints,
            self.knowledge_available,
        )
