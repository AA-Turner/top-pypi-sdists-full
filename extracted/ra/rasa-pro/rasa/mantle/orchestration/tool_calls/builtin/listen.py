"""Definition and no-op handler of the built-in ``listen`` tool."""

from __future__ import annotations

from collections.abc import Sequence

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.mantle.llm.tool_names import TOOL_LISTEN
from rasa.mantle.orchestration.dispatch_result import DispatchResult, dispatch_success
from rasa.mantle.orchestration.tool_calls.builtin.definition import BuiltinTool
from rasa.mantle.orchestration.tool_calls.offer_context import ToolOfferContext

_LISTEN_TEXT = (
    "End the turn without another message when your messages this turn "
    "already say everything. Call it with no text and no other tool."
)
_LISTEN_VOICE = (
    'Wait without another message: the user\'s answer is cut off ("and", '
    '"uh", part of a number, too short), they asked for a moment ("one '
    'sec"), or your messages this turn already say everything. Do not record '
    'a partial answer. Not for a complete message, "thanks" included, nor '
    "when the user is waiting on you. Call it with no text at all, not even "
    "an acknowledgement, and no other tool."
)
LISTEN_ACKNOWLEDGEMENT_ARG = "acknowledgement"
_LISTEN_TEXT_WITH_REPLY = (
    "Use only when the user asks for a moment before answering the current "
    'question ("hold on", "let me check"). The acknowledgement is sent as '
    "your message and the question is not repeated. Call no other tool with "
    "it."
)
_LISTEN_ACKNOWLEDGEMENT_DESCRIPTION = (
    'One short acknowledgement for the user, for example "Sure, take your '
    'time." Do not repeat or rephrase the question.'
)


def offers_listen_with_reply(tools: Sequence[AgentToolSchema]) -> bool:
    """Whether *tools* offer the reply-only ``listen`` with an acknowledgement."""
    return any(
        tool.name == TOOL_LISTEN
        and LISTEN_ACKNOWLEDGEMENT_ARG in tool.parameters.get("properties", {})
        for tool in tools
    )


def collect_allows_listen(context: ToolOfferContext) -> bool:
    """Whether the active collect step, if any, permits a silent wait.

    Allowed only on a voice channel, and only when both hold:

    * the step's question was asked in an earlier turn, and
    * the agent has said nothing yet this turn, so the question is still
      the last thing the user heard.

    On text the user already sent a finished message, so a silent wait
    would look like a hang. When no collect step is active, the channel
    does not matter.

    The second check matters when another skill or handler takes over, sends
    a message, and hands back to the same collect step within one turn.
    """
    if not context.has_active_collect_step:
        return True
    if not context.is_voice:
        return False
    return context.collect_question_already_asked and not context.agent_spoke_this_turn


def silent_listen_available(context: ToolOfferContext) -> bool:
    """Whether this LLM call may wait silently via ``listen``.

    On text only once the agent has sent a message this turn (fillers do
    not count), so it can end the turn instead of repeating itself. False
    when the builder turned ``listen`` off, while a pending confirmation or
    post-search answer owns the call, and on a collect step unless the
    channel is voice and the question was already asked.

    The checks follow the same order as the orchestrator's fact gathering,
    which skips later executor reads once an earlier gate has already failed.
    """
    return (
        (context.is_voice or context.agent_spoke_this_turn)
        and context.listen_enabled
        and not context.knowledge_searched
        and context.pending_tool_confirmation is None
        and collect_allows_listen(context)
    )


def listen_offered(context: ToolOfferContext) -> bool:
    """Return whether ``listen`` is offered on this model call.

    ``listen_requires_reply`` is computed by the orchestrator, because that
    flag also drives the turn loop. A silent wait is decided here from the
    executor facts on the context. ``listen_enabled`` withholds both paths,
    and so do a post-search answer and a pending confirmation.
    """
    return (
        context.listen_enabled
        and (context.listen_requires_reply or silent_listen_available(context))
        and not context.knowledge_searched
        and context.pending_tool_confirmation is None
    )


def build_listen_schema(context: ToolOfferContext) -> AgentToolSchema | None:
    """Return the ``listen`` schema when the tool is offered.

    The model calls this to end the turn without a user-facing message.
    Offered on main LLM calls except on a text collect step, a voice collect
    step whose question has not been asked yet, post-search answer calls, and
    pending tool confirmation. With ``context.listen_requires_reply``, it is
    offered on a text collect whose authored question was already asked, and
    takes a required
    ``acknowledgement`` the engine sends as the agent's message. Models fill
    a required argument more reliably than they write text beside a call.
    Otherwise it has no parameters. Mixed with other tools, the engine
    ignores this call. Mixed with text, it is not dispatched either, but it
    stops the engine from repeating an open collect after that text.
    """
    if not listen_offered(context):
        return None
    if context.listen_requires_reply:
        return AgentToolSchema(
            name=TOOL_LISTEN,
            description=_LISTEN_TEXT_WITH_REPLY,
            parameters={
                "type": "object",
                "properties": {
                    LISTEN_ACKNOWLEDGEMENT_ARG: {
                        "type": "string",
                        "description": _LISTEN_ACKNOWLEDGEMENT_DESCRIPTION,
                    }
                },
                "required": [LISTEN_ACKNOWLEDGEMENT_ARG],
            },
            strict=False,
        )
    return AgentToolSchema(
        name=TOOL_LISTEN,
        description=_LISTEN_VOICE if context.is_voice else _LISTEN_TEXT,
        parameters={"type": "object", "properties": {}, "required": []},
        strict=False,
    )


class ListenHandler:
    """Handle ``listen``: the orchestrator ends the turn; the stack is unchanged."""

    def dispatch(self) -> DispatchResult:
        """Return a successful no-op so the orchestrator can wait."""
        return dispatch_success(None)


LISTEN_TOOL = BuiltinTool(
    name=TOOL_LISTEN,
    build_schema=build_listen_schema,
    offered=listen_offered,
)
