"""Read a conversation from an agent the model service runs, and render it.

The renderings are for Copilot's model: an overview with one block per turn,
and one turn in full with the commands and the LLM prompts the agent recorded.
Model service bots record both for every message.
"""

import json
from typing import Any, Dict, List, Tuple

from rasa.builder.copilot.deployment import ModelServiceAccess
from rasa.builder.copilot.mcp_server.tools.event_ledger import (
    split_into_turns,
    user_message_from_turn_events,
)
from rasa.builder.runtime.client import RuntimeClient
from rasa.builder.runtime.errors import InvalidRuntimeResponse
from rasa.shared.core.constants import ACTION_LISTEN_NAME
from rasa.shared.core.events import (
    ActionExecuted,
    BotUttered,
    Event,
    FlowCancelled,
    FlowCompleted,
    FlowInterrupted,
    FlowResumed,
    FlowStarted,
    SlotSet,
    UserUttered,
)
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.nlu.constants import (
    KEY_COMPONENT_NAME,
    KEY_LLM_RESPONSE_METADATA,
    KEY_PROMPT_NAME,
    KEY_SYSTEM_PROMPT,
    KEY_USER_PROMPT,
    PREDICTED_COMMANDS,
    PROMPTS,
)

# What one call returns at most, so a long conversation or a large prompt does
# not fill the model's context.
MAX_CONVERSATION_OUTPUT_CHARS = 30_000

_GET_TRACKER_OPERATION = "get_tracker"
_MAX_VALUE_CHARS = 200
_MAX_EVENT_CHARS = 2_000
_SECTION_SEPARATOR = "\n"
_FLOW_EVENTS = (FlowStarted, FlowInterrupted, FlowResumed, FlowCompleted, FlowCancelled)
_QUIET_ACTIONS = frozenset({ACTION_LISTEN_NAME})
_OMITTED_EVENT_KEYS = frozenset({"timestamp"})
# Metadata every event of a turn repeats: it says nothing about the turn and
# would fill the context.
_REPEATED_METADATA_KEYS = frozenset(
    {
        "assistant_id",
        "langfuse_trace_id",
        "langfuse_trace_url",
        "model_id",
        "model_name",
        "session_id",
    }
)
_OPENING_HEADER = "[T0] before the first user message"
_NO_PROMPTS = "No LLM prompts were recorded for this turn."
_EARLIER_TURNS_CUT = (
    "[{cut} of {total} turns left out, the earliest ones, to stay under "
    "{limit} characters. Pass turn=<number> to read one of them.]"
)
_TEXT_CUT = "[Cut: showing the first {shown} of {total} characters.]"


async def read_conversation(
    model_service: ModelServiceAccess,
    deployment_id: str,
    session_id: str,
    retries: bool = True,
) -> DialogueStateTracker:
    """Return the tracker of one conversation on a deployment.

    The tracker is rebuilt from the events alone. Without the agent's domain
    every slot is generic, which is enough to read what happened.

    Args:
        model_service: Where the model service is, and the caller's token.
        deployment_id: The deployment that holds the conversation.
        session_id: The conversation (sender) id.
        retries: Whether to retry a request that never reached the agent
            (busy or refused connection).

    Returns:
        The conversation's tracker.

    Raises:
        RuntimeClientError: If the agent cannot answer or its answer has no
            readable events.
        ValueError: If the deployment id is not one the model service accepts.
    """
    async with _runtime_client(model_service, retries) as client:
        payload = await client.deployment(deployment_id).get_tracker(session_id)
    events = payload.get("events")
    if not isinstance(events, list):
        raise InvalidRuntimeResponse(_GET_TRACKER_OPERATION)
    try:
        return DialogueStateTracker.from_dict(session_id, events)
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidRuntimeResponse(_GET_TRACKER_OPERATION) from exc


def _runtime_client(model_service: ModelServiceAccess, retries: bool) -> RuntimeClient:
    if retries:
        return RuntimeClient(model_service.url, model_service.authorization)
    return RuntimeClient(
        model_service.url, model_service.authorization, retry_delays_s=()
    )


def conversation_turns(tracker: DialogueStateTracker) -> List[Tuple[int, List[Event]]]:
    """Split the conversation into numbered turns, one per user message.

    Turn 0 holds what happened before the first user message. It is kept only
    when the agent said something then, such as a greeting.
    """
    return [
        (number, events)
        for number, events in split_into_turns(list(tracker.events))
        if number > 0 or any(isinstance(event, BotUttered) for event in events)
    ]


def format_turn_overview(tracker: DialogueStateTracker) -> str:
    """Render every turn briefly, without the recorded prompts.

    The earliest turns are left out when the text would pass the size cap, and
    the first line says so.

    Args:
        tracker: The conversation.

    Returns:
        One block per turn, or ``""`` when the conversation has no turns.
    """
    blocks = [
        _format_turn_summary(number, events)
        for number, events in conversation_turns(tracker)
    ]
    kept = _latest_blocks_within(blocks, MAX_CONVERSATION_OUTPUT_CHARS)
    if len(kept) < len(blocks):
        note = _EARLIER_TURNS_CUT.format(
            cut=len(blocks) - len(kept),
            total=len(blocks),
            limit=MAX_CONVERSATION_OUTPUT_CHARS,
        )
        kept = [note, *kept]
    return "\n".join(kept)


def format_turn_in_full(events: List[Event], number: int) -> str:
    """Render one turn with every event, the commands and the recorded prompts.

    The LLM responses come before the prompt texts, so a cut at the size cap
    drops prompt text first.

    Args:
        events: The turn's events.
        number: The turn's number.

    Returns:
        The turn, cut at the size cap with a note saying how much was cut.
    """
    user_messages = [event for event in events if isinstance(event, UserUttered)]
    sections = [
        _format_turn_summary(number, events),
        "All events:",
        *(f"  {_format_event_in_full(event)}" for event in events),
        *_format_predicted_commands(user_messages),
        *_format_prompts(user_messages),
    ]
    return _cut(_SECTION_SEPARATOR.join(sections), MAX_CONVERSATION_OUTPUT_CHARS)


def _format_turn_summary(number: int, events: List[Event]) -> str:
    user_text = user_message_from_turn_events(events)
    header = f'[T{number}] user: "{user_text}"' if number else _OPENING_HEADER
    lines = [header]
    for event in events:
        lines.extend(f"  {line}" for line in _summary_lines(event))
    return "\n".join(lines)


def _summary_lines(event: Event) -> List[str]:
    if isinstance(event, UserUttered):
        return (
            [f"commands: {_format_commands(event.commands)}"] if event.commands else []
        )
    if isinstance(event, BotUttered):
        return [f'bot: "{event.text}"'] if event.text else []
    if isinstance(event, _FLOW_EVENTS):
        return [f"{event.type_name}: {event.flow_id}"]
    if isinstance(event, SlotSet):
        return [f"slot: {event.key} = {_short(event.value)}"]
    if isinstance(event, ActionExecuted) and event.action_name not in _QUIET_ACTIONS:
        return [f"action: {event.action_name}"]
    return []


def _format_event_in_full(event: Event) -> str:
    event_dict = event.as_dict()
    event_dict["metadata"] = {
        key: value
        for key, value in (event_dict.get("metadata") or {}).items()
        if key not in _REPEATED_METADATA_KEYS
    }
    serialized = {
        key: value
        for key, value in event_dict.items()
        if key not in _OMITTED_EVENT_KEYS and value not in (None, {}, [], "")
    }
    if isinstance(event, UserUttered):
        # Commands and prompts get their own sections below.
        serialized.pop("parse_data", None)
    return _short(serialized, _MAX_EVENT_CHARS)


def _format_predicted_commands(user_messages: List[UserUttered]) -> List[str]:
    lines = []
    for message in user_messages:
        predicted = _recorded(message, PREDICTED_COMMANDS)
        if not isinstance(predicted, dict):
            continue
        for component, commands in predicted.items():
            lines.append(f"  {component}: {_format_commands(commands)}")
    if not lines:
        return []
    return ["Commands each component predicted:", *lines]


def _format_prompts(user_messages: List[UserUttered]) -> List[str]:
    prompts = [
        prompt
        for message in user_messages
        for prompt in _recorded_list(message, PROMPTS)
        if isinstance(prompt, dict)
    ]
    if not prompts:
        return [_NO_PROMPTS]
    responses = [
        f"  #{index} {_prompt_label(prompt)}: "
        f"{_short(prompt.get(KEY_LLM_RESPONSE_METADATA), _MAX_EVENT_CHARS)}"
        for index, prompt in enumerate(prompts, start=1)
    ]
    texts = [
        _format_prompt_text(index, prompt)
        for index, prompt in enumerate(prompts, start=1)
    ]
    return ["LLM responses:", *responses, *texts]


def _recorded(message: UserUttered, key: str) -> Any:
    """Return what the agent recorded under ``key`` in the message's parse data."""
    parse_data: Dict[str, Any] = dict(message.parse_data)
    return parse_data.get(key)


def _recorded_list(message: UserUttered, key: str) -> List[Any]:
    recorded = _recorded(message, key)
    return recorded if isinstance(recorded, list) else []


def _format_prompt_text(index: int, prompt: Dict[str, Any]) -> str:
    parts = [f"Prompt #{index} {_prompt_label(prompt)}"]
    if prompt.get(KEY_SYSTEM_PROMPT):
        parts.append(f"System prompt:\n{prompt[KEY_SYSTEM_PROMPT]}")
    parts.append(f"User prompt:\n{prompt.get(KEY_USER_PROMPT, '')}")
    return "\n".join(parts)


def _prompt_label(prompt: Dict[str, Any]) -> str:
    return f"{prompt.get(KEY_COMPONENT_NAME)} / {prompt.get(KEY_PROMPT_NAME)}"


def _format_commands(commands: Any) -> str:
    if not isinstance(commands, list):
        return _short(commands)
    return "; ".join(_format_command(command) for command in commands)


def _format_command(command: Any) -> str:
    if not isinstance(command, dict):
        return _short(command)
    arguments = ", ".join(
        f"{key}={_short(value)}" for key, value in command.items() if key != "command"
    )
    return f"{command.get('command')}({arguments})"


def _short(value: Any, limit: int = _MAX_VALUE_CHARS) -> str:
    text = value if isinstance(value, str) else json.dumps(value, default=str)
    return text if len(text) <= limit else f"{text[:limit]}..."


def _latest_blocks_within(blocks: List[str], limit: int) -> List[str]:
    kept: List[str] = []
    size = 0
    for block in reversed(blocks):
        size += len(block) + 1
        if size > limit and kept:
            break
        kept.insert(0, block)
    return kept


def _cut(text: str, limit: int) -> str:
    if len(text) <= limit:
        return text
    note = _TEXT_CUT.format(shown=limit, total=len(text))
    return f"{text[:limit]}\n{note}"
