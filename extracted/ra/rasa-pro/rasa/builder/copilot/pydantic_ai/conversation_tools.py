"""The native tools that talk to the agent and read its conversations.

``get_conversation`` reads the user's own conversation in Studio's preview, or
one Copilot started, from the deployment that holds it. ``send_message`` sends
user messages to the deployment this chat's agent runs on, only ever in a
conversation Copilot started, so the user's preview chat never changes under
them. Their output skips the guardrails check: it is the user's own agent and
conversation.
"""

from __future__ import annotations

import re
import time
import uuid
from typing import List, Optional, Tuple

import structlog
from pydantic_ai import Agent, RunContext

from rasa.builder.copilot.constants import (
    COPILOT_SESSION_PREFIX,
    TOOL_GET_CONVERSATION,
    TOOL_SEND_MESSAGE,
)
from rasa.builder.copilot.conversations import (
    conversation_turns,
    format_turn_in_full,
    format_turn_overview,
    read_conversation,
)
from rasa.builder.copilot.deployment import ModelServiceAccess, deployed_commit
from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
from rasa.builder.copilot.pydantic_ai.status_tools import (
    NOT_AVAILABLE,
    pick_chat_deployment,
)
from rasa.builder.runtime.agent_messages import send_user_message
from rasa.builder.runtime.client import RuntimeClient
from rasa.builder.runtime.errors import (
    DeploymentNotFound,
    RuntimeAuthError,
    RuntimeClientError,
    RuntimeUnavailable,
)
from rasa.builder.runtime.models import DeploymentSummary
from rasa.shared.core.events import Event
from rasa.shared.core.trackers import DialogueStateTracker

structlogger = structlog.get_logger()

_GET_CONVERSATION_DESCRIPTION = (
    "Read a conversation with the user's agent from the deployment that ran it. "
    "Without session_id it reads the user's own conversation in Studio's "
    "preview; pass the session_id of a conversation you started to read that "
    "one. Without turn it lists every turn: the user's message, the commands, "
    "flows, slots, actions and the agent's replies. With turn it shows that one "
    "turn in full: every event and, where the agent records them, the commands "
    "each component predicted and the LLM prompts and responses. Call it when "
    "the user asks why the agent did "
    "something, before you change the project to fix it."
)

NO_STUDIO_SESSION = (
    "Studio did not send its preview conversation with this message, so there "
    "is none to read. Ask the user to chat with the agent in Studio's preview "
    "first."
)
NO_STUDIO_DEPLOYMENT = (
    "Studio did not say which deployment its preview runs on, so its "
    "conversation cannot be read."
)
EMPTY_CONVERSATION = (
    "Conversation '{session_id}' on deployment '{deployment_id}' has no "
    "messages. A deployment keeps its conversations only while it runs, so a "
    "conversation held by an older deployment is gone."
)
NO_SUCH_TURN = (
    "The conversation has no turn {turn}. Its turns are numbered {first} to {last}."
)
_HEADER = "Conversation '{session_id}' on deployment '{deployment_id}', {count} turns."
_AUTH_REJECTED = (
    "The model service did not accept the Studio session, so the conversation "
    "cannot be read. Ask the user to reload Studio."
)
_NOT_RUNNING = (
    "Deployment '{deployment_id}' is not running, so its conversations are gone."
)
_UNAVAILABLE = "The model service cannot be reached right now. Try again later."
_UNREADABLE = "The conversation could not be read: {error}"


# At most this many messages per call, and no new message once this many
# seconds have passed: the call must end within the tool timeout.
MAX_MESSAGES_PER_CALL = 20
SEND_MESSAGE_BUDGET_S = 30.0

_SEND_MESSAGE_DESCRIPTION = (
    "Send user messages to the user's agent, in order, and return its reply to "
    "each. Leave session_id out to start a new conversation; pass back the "
    "session_id it returns to continue that one. It never writes into the "
    "user's own preview conversation. To replay the user's conversation, read "
    f"it with {TOOL_GET_CONVERSATION} and send its user messages up to the turn "
    "that went wrong in one call. It talks to the deployment this chat's agent "
    "runs on and names the commit that answered, so you can tell a replay "
    "against the old agent from one against your fix. Read a reply's commands "
    f"and events with {TOOL_GET_CONVERSATION}."
)
_COPILOT_SESSION_ID_PATTERN = re.compile(
    rf"{re.escape(COPILOT_SESSION_PREFIX)}[A-Za-z0-9._~:@+-]{{1,200}}"
)
_SESSION_ID_PART_LENGTH = 8
NO_MESSAGES = "Pass at least one message to send."
TOO_MANY_MESSAGES = (
    f"Pass at most {MAX_MESSAGES_PER_CALL} messages per call; send the rest "
    "with another call and the same session_id."
)
NOT_A_COPILOT_SESSION = (
    f"{TOOL_SEND_MESSAGE} only talks in conversations you started, whose ids start "
    f"with '{COPILOT_SESSION_PREFIX}'. It never writes into the user's own "
    "conversation. Leave session_id out to start a new one."
)
_SENT_HEADER = "Conversation '{session_id}' on deployment '{deployment_id}' ({commit})."
_SENT_FOOTER = (
    "Continue it with session_id='{session_id}'. Read a turn in full with "
    f"{TOOL_GET_CONVERSATION}(session_id='{{session_id}}', turn=<number>)."
)
_OUT_OF_TIME = (
    "Stopped after {sent} of {total} messages to stay within the time limit. "
    "Send the rest in another call with the same session_id."
)
_NOT_DELIVERED = "Message {number} was not delivered: {reason}"
_SEND_AUTH_REJECTED = (
    "The model service did not accept the Studio session, so no message was "
    "sent. Ask the user to reload Studio."
)
_NO_ANSWER = "the agent did not answer, or the connection failed."


class _ConversationUnavailable(Exception):
    """The conversation cannot be read; the message is for the model."""


def register_conversation_tools(agent: Agent[CopilotRunContext, str]) -> None:
    """Register the native ``get_conversation`` and ``send_message`` tools."""

    @agent.tool(name=TOOL_GET_CONVERSATION, description=_GET_CONVERSATION_DESCRIPTION)
    async def get_conversation(
        ctx: RunContext[CopilotRunContext],
        session_id: Optional[str] = None,
        turn: Optional[int] = None,
    ) -> str:
        """Read a conversation with the agent.

        Args:
            ctx: The run context.
            session_id: The conversation to read. Leave it out for the user's
                own conversation in Studio's preview.
            turn: The number of one turn to show in full, with every event.
                Leave it out to list every turn.
        """
        try:
            return await _read(ctx.deps, session_id, turn)
        except _ConversationUnavailable as exc:
            return str(exc)

    @agent.tool(name=TOOL_SEND_MESSAGE, description=_SEND_MESSAGE_DESCRIPTION)
    async def send_message(
        ctx: RunContext[CopilotRunContext],
        messages: List[str],
        session_id: Optional[str] = None,
    ) -> str:
        """Send user messages to the agent and return its replies.

        Args:
            ctx: The run context.
            messages: The user messages to send, in order.
            session_id: A conversation you started, to continue it. Leave it
                out to start a new one.
        """
        try:
            return await _send(ctx.deps, messages, session_id)
        except _ConversationUnavailable as exc:
            return str(exc)


async def _read(
    deps: CopilotRunContext, session_id: Optional[str], turn: Optional[int]
) -> str:
    """Return the conversation rendered for the model."""
    session_id = session_id or deps.request.session_id
    if not session_id:
        raise _ConversationUnavailable(NO_STUDIO_SESSION)
    if deps.model_service is None:
        raise _ConversationUnavailable(NOT_AVAILABLE)
    deployment_id = await _deployment_holding(deps, session_id)
    tracker = await _read_tracker(deps.model_service, deployment_id, session_id)
    turns = conversation_turns(tracker)
    structlogger.info(
        "copilot.conversation_tools.read",
        deployment_id=deployment_id,
        turn_count=len(turns),
        turn=turn,
    )
    if not turns:
        return EMPTY_CONVERSATION.format(
            session_id=session_id, deployment_id=deployment_id
        )
    header = _HEADER.format(
        session_id=session_id, deployment_id=deployment_id, count=len(turns)
    )
    if turn is None:
        return f"{header}\n{format_turn_overview(tracker)}"
    return f"{header}\n{format_turn_in_full(_events_of_turn(turns, turn), turn)}"


async def _deployment_holding(deps: CopilotRunContext, session_id: str) -> str:
    """Return the deployment that holds ``session_id``.

    A conversation Copilot started is on the deployment this chat's agent runs
    on; any other is Studio's preview conversation, on Studio's deployment.
    """
    if not session_id.startswith(COPILOT_SESSION_PREFIX):
        if deps.remote_eval is None:
            raise _ConversationUnavailable(NO_STUDIO_DEPLOYMENT)
        return deps.remote_eval.deployment_id
    picked = await pick_chat_deployment(deps)
    if isinstance(picked, str):
        raise _ConversationUnavailable(picked)
    return picked.deployment_id


async def _read_tracker(
    model_service: ModelServiceAccess, deployment_id: str, session_id: str
) -> DialogueStateTracker:
    """Read the tracker, turning a failure into a message for the model."""
    try:
        return await read_conversation(model_service, deployment_id, session_id)
    except (RuntimeClientError, ValueError) as exc:
        structlogger.info(
            "copilot.conversation_tools.read_failed",
            deployment_id=deployment_id,
            error_type=type(exc).__name__,
        )
        raise _ConversationUnavailable(_failure_message(exc, deployment_id)) from exc


def _failure_message(exc: Exception, deployment_id: str) -> str:
    """Return what to tell the model; runtime error messages carry no credential."""
    if isinstance(exc, RuntimeAuthError):
        return _AUTH_REJECTED
    if isinstance(exc, DeploymentNotFound):
        return _NOT_RUNNING.format(deployment_id=deployment_id)
    if isinstance(exc, RuntimeUnavailable):
        return _UNAVAILABLE
    return _UNREADABLE.format(error=exc)


def _events_of_turn(turns: List[Tuple[int, List[Event]]], turn: int) -> List[Event]:
    for number, events in turns:
        if number == turn:
            return events
    raise _ConversationUnavailable(
        NO_SUCH_TURN.format(turn=turn, first=turns[0][0], last=turns[-1][0])
    )


async def _send(
    deps: CopilotRunContext, messages: List[str], session_id: Optional[str]
) -> str:
    """Send ``messages`` in a Copilot conversation and render the replies."""
    _check_send_request(messages, session_id)
    if deps.model_service is None:
        raise _ConversationUnavailable(NOT_AVAILABLE)
    picked = await pick_chat_deployment(deps)
    if isinstance(picked, str):
        raise _ConversationUnavailable(picked)
    session_id = session_id or _new_copilot_session_id(deps.request.thread_id)
    replies, stop_note = await _exchange(
        deps.model_service, picked.deployment_id, session_id, messages
    )
    structlogger.info(
        "copilot.conversation_tools.sent",
        deployment_id=picked.deployment_id,
        message_count=len(messages),
        sent_count=len(replies),
    )
    return _format_exchange(picked, session_id, messages, replies, stop_note)


def _check_send_request(messages: List[str], session_id: Optional[str]) -> None:
    if not messages:
        raise _ConversationUnavailable(NO_MESSAGES)
    if len(messages) > MAX_MESSAGES_PER_CALL:
        raise _ConversationUnavailable(TOO_MANY_MESSAGES)
    if session_id is not None and not _COPILOT_SESSION_ID_PATTERN.fullmatch(session_id):
        raise _ConversationUnavailable(NOT_A_COPILOT_SESSION)


def _new_copilot_session_id(thread_id: str) -> str:
    """Return ``copilot-<thread>-<random>``: whose chat started it, and unique."""
    thread_part = re.sub(r"[^A-Za-z0-9]", "", thread_id)[:_SESSION_ID_PART_LENGTH]
    random_part = uuid.uuid4().hex[:_SESSION_ID_PART_LENGTH]
    return f"{COPILOT_SESSION_PREFIX}{thread_part or 'chat'}-{random_part}"


async def _exchange(
    model_service: ModelServiceAccess,
    deployment_id: str,
    session_id: str,
    messages: List[str],
) -> Tuple[List[List[str]], Optional[str]]:
    """Send the messages one by one; return each reply and why it stopped early.

    A message is sent once: a retry after the agent got it would send it twice.
    """
    replies: List[List[str]] = []
    started = time.monotonic()
    async with RuntimeClient(model_service.url, model_service.authorization) as client:
        agent = client.deployment(deployment_id)
        for text in messages:
            if replies and time.monotonic() - started > SEND_MESSAGE_BUDGET_S:
                return replies, _OUT_OF_TIME.format(
                    sent=len(replies), total=len(messages)
                )
            try:
                reply = await send_user_message(agent, session_id, text)
            except RuntimeAuthError as exc:
                raise _ConversationUnavailable(_SEND_AUTH_REJECTED) from exc
            except RuntimeError as exc:
                return replies, _NOT_DELIVERED.format(
                    number=len(replies) + 1, reason=_delivery_failure(exc)
                )
            replies.append(reply.texts)
    return replies, None


def _delivery_failure(exc: RuntimeError) -> str:
    """Return why a message was not delivered; runtime errors carry no credential."""
    cause = exc.__cause__
    if isinstance(cause, RuntimeClientError):
        return str(cause)
    return _NO_ANSWER


def _format_exchange(
    deployment: DeploymentSummary,
    session_id: str,
    messages: List[str],
    replies: List[List[str]],
    stop_note: Optional[str],
) -> str:
    commit = deployment.commit or deployed_commit(deployment.deployment_id)
    lines = [
        _SENT_HEADER.format(
            session_id=session_id,
            deployment_id=deployment.deployment_id,
            commit=f"commit {commit}" if commit else "commit unknown",
        )
    ]
    for number, (text, reply) in enumerate(zip(messages, replies), start=1):
        lines.append(f'{number}. user: "{text}"')
        lines.extend(f'   agent: "{part}"' for part in reply)
        if not reply:
            lines.append("   agent: (no reply)")
    if stop_note:
        lines.append(stop_note)
    lines.append(_SENT_FOOTER.format(session_id=session_id))
    return "\n".join(lines)
