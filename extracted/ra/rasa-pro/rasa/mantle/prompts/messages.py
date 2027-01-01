from __future__ import annotations

import json
import math
from enum import Enum
from typing import (
    Any,
    Dict,
    Final,
    List,
    Literal,
    NamedTuple,
    Optional,
    TypeAlias,
    TypedDict,
    TypeGuard,
)

from rasa.core.voice.event_composition.events.constants import (
    RESPONSE_EVENT_ID_METADATA_KEY,
    RESPONSE_UNHEARD_METADATA_KEY,
)
from rasa.mantle.content.button_taps import (
    UTTER_SET_MEMORY_BUTTON_SKIPPED,
    button_title_from_metadata,
    prompt_text_for_user_utterance,
)
from rasa.mantle.content.static_buttons import is_set_memory_payload
from rasa.mantle.hooks.constants import DISCARDED_EVENT_METADATA_KEY
from rasa.mantle.prompts.builtin_history import omit_successful_builtin_from_history
from rasa.mantle.skills.builtin_skill_ids import BUILTIN_BUTTON_SKIPPED
from rasa.mantle.skills.skill_command import parse_skill_trigger
from rasa.mantle.state.turn import IncomingTurn
from rasa.mantle.turn_context.response_metadata import UTTER_ACTION_METADATA_KEY
from rasa.shared.constants import ROLE_ASSISTANT, ROLE_SYSTEM, ROLE_TOOL, ROLE_USER
from rasa.shared.core.events import (
    BotUttered,
    Event,
    SkillActivated,
    SkillResumed,
    ToolExecuted,
    UserBargeIn,
    UserSilenceTimeout,
    UserUttered,
)
from rasa.shared.core.playback_marker import BARGE_IN_PLAYBACK_METADATA_KEY
from rasa.shared.core.trackers import DialogueStateTracker
from rasa.shared.providers.llm.llm_response import LLMToolCall
from rasa.shared.utils.llm import format_interrupted_response

KEY_ROLE: Final[Literal["role"]] = "role"
KEY_CONTENT: Final[Literal["content"]] = "content"
KEY_TOOL_CALLS: Final[Literal["tool_calls"]] = "tool_calls"
KEY_TOOL_CALL_ID: Final[Literal["tool_call_id"]] = "tool_call_id"

METADATA_TOOL_CALL_ID: Final = "tool_call_id"
METADATA_TOOL_BATCH_ID: Final = "tool_batch_id"
METADATA_TOOL_SOURCE: Final = "source"
METADATA_TOOL_SOURCE_EXECUTE_STEP: Final = "execute_step"

DEFAULT_MAX_UTTERANCES = 10
# Appended to a bot response the user never heard.
_NOT_HEARD_LABEL: Final = "[Not heard by the user.]"

ToolRunEvent: TypeAlias = ToolExecuted


class LlmMessage(TypedDict, total=False):
    """OpenAI-style chat message for LLM requests.

    ``role`` and ``content`` are present on every message.  Tool turns add the
    native OpenAI fields: an assistant message carrying ``tool_calls`` (content
    may be ``None``), followed by one ``role="tool"`` message per call carrying
    the matching ``tool_call_id``.
    """

    role: str
    content: Optional[str]
    tool_calls: List[Dict[str, Any]]
    tool_call_id: str


def llm_message(role: str, content: Optional[str]) -> LlmMessage:
    """Build one plain (role + content) chat message dict."""
    return {KEY_ROLE: role, KEY_CONTENT: content}


def assistant_tool_calls_message(tool_calls: List[LLMToolCall]) -> LlmMessage:
    """Build an assistant message carrying native ``tool_calls`` (no content).

    Each entry is the OpenAI tool-call shape — ``id``, ``type``, and a
    ``function`` whose ``arguments`` is a JSON **string** — so the ``id`` can be
    paired with the matching tool-result message.

    Runs on the prompt-build path (also during replay from the tracker), so
    ``arguments`` serialization must never raise: non-JSON-serializable values
    go through ``default=str`` with a ``str`` fallback, mirroring
    :func:`_tool_result_content`.
    """
    return {
        KEY_ROLE: ROLE_ASSISTANT,
        KEY_CONTENT: None,
        KEY_TOOL_CALLS: [
            {
                "id": tool_call.id,
                "type": "function",
                "function": {
                    "name": tool_call.tool_name,
                    "arguments": _dump_tool_args(tool_call.tool_args),
                },
            }
            for tool_call in tool_calls
        ],
    }


def _dump_tool_args(tool_args: Any) -> str:
    """JSON-encode tool-call arguments without ever raising.

    Arguments are normally LLM-parsed JSON (already serializable); this guards
    the rare non-serializable value so prompt construction can't crash.
    """
    try:
        return json.dumps(tool_args, default=str)
    except (TypeError, ValueError):
        return str(tool_args)


def tool_result_message(tool_call_id: str, content: str) -> LlmMessage:
    """Build a ``role="tool"`` result message paired to *tool_call_id*."""
    return {KEY_ROLE: ROLE_TOOL, KEY_TOOL_CALL_ID: tool_call_id, KEY_CONTENT: content}


def is_discarded_utterance(event: Event) -> bool:
    """Return whether *event* was marked discarded by a text hook."""
    return (event.metadata or {}).get(DISCARDED_EVENT_METADATA_KEY) is True


def utterance_content(event: Event) -> Optional[str]:
    """Return display text for a user or bot utterance, or None to skip."""
    if is_discarded_utterance(event):
        return None
    if isinstance(event, UserUttered):
        rendered = prompt_text_for_user_utterance(
            event.text or "", event.metadata or {}
        )
        return rendered or None
    if isinstance(event, BotUttered):
        return event.text or None
    return None


def _silence_timeout_content(event: UserSilenceTimeout) -> Optional[str]:
    """Describe a valid recorded silence timeout for the LLM."""
    timeout = event.timeout
    if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
        return None

    timeout_seconds = float(timeout)
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        return None

    return f"The user was silent for more than {timeout_seconds:g} seconds."


def is_tool_run_event(event: Event) -> TypeGuard[ToolRunEvent]:
    """Return whether an event records a tool run."""
    return isinstance(event, ToolExecuted)


def serialize_tool_result_value(tool_name: str, value: Any) -> str:
    """Coerce a tool result into the string form stored on the tracker / prompt.

    Serialization must never raise: non-JSON-serializable values (e.g. datetime,
    Decimal, custom types) go through ``default=str``, with a ``str`` fallback
    for anything json still refuses (e.g. circular structures).
    """
    if value is None:
        return f"{tool_name}: done"
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, default=str)
    except (TypeError, ValueError):
        return str(value)


def _tool_result_content(event: ToolRunEvent) -> str:
    """Return the tool-result string stored at dispatch time.

    Results are normally already normalized to strings at dispatch; this only
    guards the rare non-string payload.
    """
    return serialize_tool_result_value(event.tool_name, event.result)


def _replay_metadata(event: ToolRunEvent) -> Optional[tuple[str, str]]:
    """Return ``(tool_call_id, tool_batch_id)`` when replay metadata is present."""
    metadata = event.metadata or {}
    tool_call_id = metadata.get(METADATA_TOOL_CALL_ID)
    tool_batch_id = metadata.get(METADATA_TOOL_BATCH_ID)
    if not tool_call_id or not tool_batch_id:
        return None
    return str(tool_call_id), str(tool_batch_id)


def _flush_tool_batch(
    batch: List[ToolRunEvent],
    messages: List[LlmMessage],
) -> None:
    """Append assistant tool-call header and tool results for *batch*."""
    if not batch:
        return

    replay_ids = [_replay_metadata(event) for event in batch]
    tool_calls = [
        LLMToolCall(
            id=replay_id[0],
            tool_name=event.tool_name,
            tool_args=dict(event.arguments),
        )
        for event, replay_id in zip(batch, replay_ids)
        if replay_id is not None
    ]
    # Callers only buffer events with replay metadata, so this is normally
    # non-empty; guard anyway so a metadata-less batch can't emit an empty
    # assistant tool-call header.
    if not tool_calls:
        return
    # Append one message with the assistant tool-call header.
    messages.append(assistant_tool_calls_message(tool_calls))

    # Append one message with the tool result for each event in the batch.
    for event, replay_id in zip(batch, replay_ids):
        if replay_id is not None:
            messages.append(
                tool_result_message(replay_id[0], _tool_result_content(event))
            )


def _retained_utterance_window(
    events: List[Event], max_utterances: int
) -> Optional[tuple[int, set[int]]]:
    """Return the tail-walk start index and the ids of the retained utterances.

    History is capped to the last *max_utterances* user/bot utterances. The walk
    normally starts at that window's first retained utterance, but when the cap
    lands on a ``BotUttered`` the start is snapped back to the user message that
    opened its turn: otherwise that turn's tool-run events (which sit
    between the user message and the bot reply) would fall below the start and
    their tool replay would be lost. The snapped-past user text of *older* turns
    stays trimmed (its id is not in the returned set), but when the snapped-to
    message is the current turn's user line (no later user message) it is
    retained so it renders before its own within-turn tool replay instead of
    being appended after it. Returns ``None`` when the tracker holds no
    utterances yet.
    """
    utterance_events = [
        event
        for event in events
        if isinstance(event, (UserUttered, BotUttered))
        and not is_discarded_utterance(event)
    ]
    if not utterance_events:
        return None
    retained_utterances = utterance_events[-max_utterances:]
    retained_utterance_ids = {id(event) for event in retained_utterances}
    start_idx = next(
        i for i, event in enumerate(events) if id(event) == id(retained_utterances[0])
    )
    # Snap back to the turn's opening user message so within-turn tool events are
    # not split off when the window begins on a bot reply.
    for i in range(start_idx, -1, -1):
        if isinstance(events[i], UserUttered):
            start_idx = i
            # If this opening user message is the current turn's (nothing after
            # it is a user message), keep its text so it precedes its own tool
            # replay rather than being tacked on at the tail.
            if not any(isinstance(e, UserUttered) for e in events[i + 1 :]):
                retained_utterance_ids.add(id(events[i]))
            break
    return start_idx, retained_utterance_ids


# TODO (VO-942): Make utterance append outcomes explicit.
# https://rasahq.atlassian.net/browse/VO-942
class _UtteranceAppendOutcome(Enum):
    """The result of rendering one tracker utterance into LLM history."""

    SKIPPED = "skipped"
    APPENDED_USER = "appended_user"
    APPENDED_AGENT = "appended_agent"


class _UtteranceAppendResult(NamedTuple):
    """The result of rendering one tracker utterance into LLM history."""

    outcome: _UtteranceAppendOutcome
    user_text: Optional[str] = None


def _user_event_ids_closed_by_skip_notice(events: List[Event]) -> set[int]:
    """Return ``set:`` taps whose turn ended as a skipped button.

    Those taps did not write. Later history keeps the notice and omits the
    button title, so a refusal is not also a user answer. The notice already
    names the label. An agent line before the notice, such as a session-start
    greeting, does not make the tap an answer.

    The skill's activation closes the tap, because a builder's override can speak
    a differently named reply or none at all. The reply name still closes it for
    trackers recorded before the skill ran.
    """
    hidden: set[int] = set()
    pending_id: Optional[int] = None
    for event in events:
        if isinstance(event, UserUttered):
            pending_id = id(event) if is_set_memory_payload(event.text or "") else None
            continue
        if pending_id is None:
            continue
        if isinstance(event, SkillActivated):
            if event.skill_id == BUILTIN_BUTTON_SKIPPED:
                hidden.add(pending_id)
                pending_id = None
            continue
        if not isinstance(event, BotUttered):
            continue
        action = (event.metadata or {}).get(UTTER_ACTION_METADATA_KEY)
        if action == UTTER_SET_MEMORY_BUTTON_SKIPPED:
            hidden.add(pending_id)
            pending_id = None
    return hidden


def _skill_command_button_titles(events: List[Event]) -> dict[int, Optional[str]]:
    """Map ``/<skill_id>`` messages that started or resumed that skill to a title.

    The value is the sanitized button title, or ``None`` when the channel sent
    none. A command that ran nothing is not in the map: it stays as typed text,
    because the model saw and answered it.
    """
    titles: dict[int, Optional[str]] = {}
    pending: Optional[tuple[UserUttered, str]] = None
    for event in events:
        if isinstance(event, UserUttered):
            skill_id = parse_skill_trigger(event.text or "")
            pending = None if skill_id is None else (event, skill_id)
            continue
        if (
            pending is not None
            and isinstance(event, (SkillActivated, SkillResumed))
            and event.skill_id == pending[1]
        ):
            user_command = pending[0]
            titles[id(user_command)] = button_title_from_metadata(
                user_command.metadata or {}
            )
            pending = None
    return titles


def _is_in_history_window(
    event: Event,
    retained_utterance_ids: set[int],
    hidden_user_event_ids: set[int],
) -> bool:
    """Return whether *event* is a retained utterance that is not hidden."""
    return (
        id(event) in retained_utterance_ids and id(event) not in hidden_user_event_ids
    )


def _tool_indices_before_bot_reply(
    events: List[Event],
    start_idx: int,
    retained_utterance_ids: set[int],
    hidden_user_event_ids: set[int],
) -> set[int]:
    """Return indices of tool events followed by a bot reply before the next user.

    Dropping a tool event removes the only thing between the user message before
    it and the next one. When a bot reply sits in between, the history still
    alternates; without one, two user messages would be adjacent.
    """
    indices: set[int] = set()
    next_is_bot_reply = False
    for index in range(len(events) - 1, start_idx - 1, -1):
        event = events[index]
        if isinstance(event, (UserUttered, BotUttered)):
            if (
                _is_in_history_window(
                    event, retained_utterance_ids, hidden_user_event_ids
                )
                and utterance_content(event) is not None
            ):
                next_is_bot_reply = isinstance(event, BotUttered)
        elif is_tool_run_event(event) and next_is_bot_reply:
            indices.add(index)
    return indices


def _append_utterance_message(
    event: Event,
    retained_utterance_ids: set[int],
    messages: List[LlmMessage],
    *,
    hidden_user_event_ids: set[int],
    user_text_override: Optional[str] = None,
    delivery_annotation: Optional[str] = None,
    interrupted_by: Optional[UserBargeIn] = None,
) -> _UtteranceAppendResult:
    """Append an in-window utterance and return the resulting history outcome.

    Utterances older than the window and empty utterances are skipped. The user
    text lets the caller avoid adding the current user turn twice.
    *user_text_override* replaces a user line's text, such as a skill command
    shown as its button title. A barge-in that cut this response off replaces
    its text with the words the user heard.
    """
    if not _is_in_history_window(event, retained_utterance_ids, hidden_user_event_ids):
        return _UtteranceAppendResult(_UtteranceAppendOutcome.SKIPPED)
    content = user_text_override or utterance_content(event)
    if content is None:
        return _UtteranceAppendResult(_UtteranceAppendOutcome.SKIPPED)
    if isinstance(event, UserUttered):
        messages.append(llm_message(ROLE_USER, content))
        return _UtteranceAppendResult(_UtteranceAppendOutcome.APPENDED_USER, content)
    if interrupted_by is not None:
        content = format_interrupted_response(content, interrupted_by)
    elif delivery_annotation is not None:
        content = f"{content} {delivery_annotation}"
    messages.append(llm_message(ROLE_ASSISTANT, content))
    return _UtteranceAppendResult(_UtteranceAppendOutcome.APPENDED_AGENT)


class _VoiceDeliveryAnnotations(NamedTuple):
    """Prompt labels for agent responses the user did not fully hear."""

    suffixes: Dict[int, str]
    interrupted_by: Dict[int, UserBargeIn]


def _voice_delivery_annotations(events: List[Event]) -> _VoiceDeliveryAnnotations:
    """Label agent responses the user did not fully hear, keyed by ``id(event)``.

    A ``UserBargeIn`` cuts off the response it names, or the latest response
    since the user last spoke when it names none (native playback reports no
    markers). The cut-off response is rewritten from the barge-in's playback
    markers, including the last word the user heard. Responses saved after the
    cut-off one never played: they waited behind it in the channel, or were
    saved while output was muted.
    """
    suffixes: Dict[int, str] = {}
    interrupted_by: Dict[int, UserBargeIn] = {}
    responses: List[BotUttered] = []
    for event in events:
        if isinstance(event, BotUttered):
            responses.append(event)
            if event.metadata.get(RESPONSE_UNHEARD_METADATA_KEY):
                suffixes[id(event)] = _NOT_HEARD_LABEL
        elif isinstance(event, UserUttered):
            responses = []
        elif isinstance(event, UserBargeIn):
            cut_off = _cut_off_index(event, responses)
            if cut_off is not None:
                response = responses[cut_off]
                interrupted_by[id(response)] = event
                suffixes.pop(id(response), None)
                for later in responses[cut_off + 1 :]:
                    suffixes[id(later)] = _NOT_HEARD_LABEL
                    interrupted_by.pop(id(later), None)
    return _VoiceDeliveryAnnotations(suffixes, interrupted_by)


def _cut_off_index(barge_in: UserBargeIn, responses: List[BotUttered]) -> Optional[int]:
    """Position in *responses* of the one *barge_in* cut off, if it is there."""
    playback = barge_in.metadata.get(BARGE_IN_PLAYBACK_METADATA_KEY) or {}
    response_event_id = playback.get(RESPONSE_EVENT_ID_METADATA_KEY)
    if response_event_id is None:
        return len(responses) - 1 if responses else None
    ids = [response.event_id for response in responses]
    return ids.index(response_event_id) if response_event_id in ids else None


class _ToolBatchAccumulator:
    """Group consecutive tool-run events sharing one ``tool_batch_id``.

    A single LLM response can dispatch several tool calls; they share a batch id
    and must render as one assistant tool-call header plus one tool-result
    message each. Events are buffered until the batch id changes or an utterance
    boundary forces a :meth:`flush`.
    """

    def __init__(self, messages: List[LlmMessage]) -> None:
        self._messages = messages
        self._batch: List[ToolRunEvent] = []
        self._batch_id: Optional[str] = None

    def add(self, event: ToolRunEvent, batch_id: str) -> None:
        """Buffer *event*, flushing first when it starts a new batch."""
        if self._batch and self._batch_id != batch_id:
            self.flush()
        self._batch_id = batch_id
        self._batch.append(event)

    def flush(self) -> None:
        """Render the buffered batch (if any) and reset the buffer."""
        _flush_tool_batch(self._batch, self._messages)
        self._batch = []
        self._batch_id = None


class ConversationMessages(NamedTuple):
    """LLM history built from the tracker, plus insert metadata for this turn.

    ``user_insert_at`` is the message index where the current user line belongs
    when it was omitted from history (or removed by
    :func:`omit_trailing_user_text`) — before same-turn tool replay.
    """

    messages: List[LlmMessage]
    latest_user_text: Optional[str]
    user_insert_at: Optional[int]


def conversation_messages_from_tracker(
    tracker: Optional[DialogueStateTracker],
    *,
    max_utterances: int = DEFAULT_MAX_UTTERANCES,
) -> ConversationMessages:
    """Build LLM messages from recent tracker utterances and tool executions.

    Caps history by the last *max_utterances* user/bot utterance events, then
    walks tracker events from that window's first utterance through the tail.
    Tool-run events with replay metadata are grouped by
    ``tool_batch_id`` and emitted as native OpenAI tool-call + tool-result
    pairs. Events missing metadata are skipped.

    Example (two turns, one tool call on turn 1)::

        user: "List my claims"
        assistant: tool_calls=[list_claims]
        tool: '[{"claim_ref": "CLM3101"}]'
        assistant: "I found one claim."
        user: "Tell me more about CLM3101"

    When the current turn's ``UserUttered`` is skipped (e.g. a ``set:`` tap
    with no title), ``user_insert_at`` is the message index where that user
    line belongs — before same-turn tool replay — so
    :func:`append_current_user_message` can insert ``llm_user_message`` there.
    """
    empty = ConversationMessages([], None, None)
    if tracker is None:
        return empty

    events = list(tracker.events)
    delivery = _voice_delivery_annotations(events)
    window = _retained_utterance_window(events, max_utterances)
    if window is None:
        return empty
    start_idx, retained_utterance_ids = window

    messages: List[LlmMessage] = []
    latest_user_text: Optional[str] = None
    user_insert_at: Optional[int] = None
    last_user_event = next(
        (event for event in reversed(events) if isinstance(event, UserUttered)),
        None,
    )
    tool_batch = _ToolBatchAccumulator(messages)
    command_titles = _skill_command_button_titles(events)
    # On its own turn a command is a trigger, not a request, so the model sees
    # neither the command nor its title. Later turns keep the title as context.
    hidden_user_event_ids = _user_event_ids_closed_by_skip_notice(events) | {
        event_id
        for event_id, title in command_titles.items()
        if title is None or event_id == id(last_user_event)
    }
    # Tools after the latest user utterance belong to the turn still in
    # progress. Dropping them would hide results the model has not answered yet.
    # Scan from the end: the latest user turn is almost always near the tail.
    last_user_index = -1
    for index in range(len(events) - 1, -1, -1):
        event = events[index]
        if isinstance(event, UserUttered) and not is_discarded_utterance(event):
            last_user_index = index
            break

    bot_reply_closed_tools = _tool_indices_before_bot_reply(
        events, start_idx, retained_utterance_ids, hidden_user_event_ids
    )

    # Walk from the window start through the tail so within-turn tool events
    # (dispatched after the current user message) are included.
    for index, event in enumerate(events[start_idx:], start=start_idx):
        if isinstance(event, (UserUttered, BotUttered)):
            # An utterance boundary ends any in-progress tool batch.
            tool_batch.flush()
            append_result = _append_utterance_message(
                event,
                retained_utterance_ids,
                messages,
                hidden_user_event_ids=hidden_user_event_ids,
                user_text_override=command_titles.get(id(event)),
                delivery_annotation=delivery.suffixes.get(id(event)),
                interrupted_by=delivery.interrupted_by.get(id(event)),
            )
            if (
                event is last_user_event
                and append_result.outcome is _UtteranceAppendOutcome.SKIPPED
            ):
                user_insert_at = len(messages)
            if append_result.outcome is _UtteranceAppendOutcome.APPENDED_USER:
                latest_user_text = append_result.user_text
            continue

        if isinstance(event, UserBargeIn):
            continue

        if isinstance(event, UserSilenceTimeout):
            tool_batch.flush()
            content = _silence_timeout_content(event)
            if content is not None:
                messages.append(llm_message(ROLE_SYSTEM, content))
            continue

        if not is_tool_run_event(event):
            continue
        replay_ids = _replay_metadata(event)
        if replay_ids is None:
            continue
        if (
            index < last_user_index
            and index in bot_reply_closed_tools
            and omit_successful_builtin_from_history(
                event.tool_name, event.is_error, event.is_hint
            )
        ):
            continue
        _, event_batch_id = replay_ids
        tool_batch.add(event, event_batch_id)

    tool_batch.flush()
    return ConversationMessages(messages, latest_user_text, user_insert_at)


def omit_trailing_user_text(
    history: ConversationMessages,
    user_text_to_omit: str,
) -> ConversationMessages:
    """Drop the latest user history line when it equals *user_text_to_omit*.

    Used so text already recorded as ``UserUttered`` but suppressed for this turn
    is not replayed into the prompt. The caller passes the prompt form of that
    turn: plain text unchanged, or the button title for a ``set:`` tap.

    On omit, ``user_insert_at`` is the index where the line sat so a replacement
    can be inserted there before same-turn tool replay.
    """
    if not user_text_to_omit or history.latest_user_text != user_text_to_omit:
        return history
    messages = history.messages
    for index in range(len(messages) - 1, -1, -1):
        message = messages[index]
        if message.get(KEY_ROLE) != ROLE_USER:
            continue
        if message.get(KEY_CONTENT) != user_text_to_omit:
            continue
        kept = [*messages[:index], *messages[index + 1 :]]
        new_latest: Optional[str] = None
        for prior in reversed(kept):
            if prior.get(KEY_ROLE) != ROLE_USER:
                continue
            content = prior.get(KEY_CONTENT)
            if isinstance(content, str):
                new_latest = content
            break
        return ConversationMessages(kept, new_latest, index)
    return history


def set_memory_button_stored_instruction(memory_key: str) -> str:
    """Return the engine note that a button tap already stored *memory_key*."""
    return (
        f"The button tap already stored `{memory_key}`. "
        f"Do not call `set_memory` for `{memory_key}`."
    )


def _start_of_trailing_tool_replay(
    prompt_messages: List[LlmMessage],
) -> Optional[int]:
    """Return the start index of a trailing tool-replay block, if any.

    Same-turn tool calls sit after the current user utterance in the tracker.
    When the current user line must be (re)inserted into the prompt, it belongs
    immediately before that replay — not after it. Trailing assistant text after
    the tools (a same-turn bot reply) stays after the insert point.
    """
    index = len(prompt_messages)
    while index > 0:
        message = prompt_messages[index - 1]
        role = message.get(KEY_ROLE)
        if role == ROLE_SYSTEM:
            index -= 1
            continue
        if role == ROLE_ASSISTANT and not message.get(KEY_TOOL_CALLS):
            index -= 1
            continue
        break
    after_trailing_content = index
    while index > 0:
        message = prompt_messages[index - 1]
        role = message.get(KEY_ROLE)
        if role == ROLE_TOOL:
            index -= 1
            continue
        if role == ROLE_ASSISTANT and message.get(KEY_TOOL_CALLS):
            index -= 1
            continue
        break
    if index == after_trailing_content:
        return None
    return index


def insert_messages_before_trailing_tool_replay(
    messages: List[LlmMessage],
    to_insert: List[LlmMessage],
) -> List[LlmMessage]:
    """Insert *to_insert* before trailing same-turn tool replay, else append.

    Turn-scoped system notes (skipped-collect, canned-utter, button-stored)
    must not land after tools that already ran this turn — models treat the
    newest lines as the latest request.
    """
    if not to_insert:
        return messages
    insert_at = _start_of_trailing_tool_replay(messages)
    if insert_at is None:
        return [*messages, *to_insert]
    return [*messages[:insert_at], *to_insert, *messages[insert_at:]]


def append_current_user_message(
    messages: List[LlmMessage],
    turn: IncomingTurn,
    *,
    current_turn_user_already_present: bool = False,
    insert_at: Optional[int] = None,
) -> List[LlmMessage]:
    """Insert the current user turn when it is not already in the prompt.

    *current_turn_user_already_present* is set by the caller when this turn's
    user line is already in *messages* (do not use string equality against an
    earlier user line that happens to share the same words).

    *insert_at* places the line before same-turn tool replay (and any bot reply
    after those tools). When omitted, falls back to detecting a trailing tool
    block, then appends at the end if none is found.
    """
    if turn.suppress_llm_user_message:
        user_text_for_prompt = turn.llm_user_message
    else:
        user_text_for_prompt = turn.text
    if not user_text_for_prompt:
        return messages
    if current_turn_user_already_present:
        return messages
    user_message = llm_message(ROLE_USER, user_text_for_prompt)
    if insert_at is None:
        return insert_messages_before_trailing_tool_replay(messages, [user_message])
    return [
        *messages[:insert_at],
        user_message,
        *messages[insert_at:],
    ]
