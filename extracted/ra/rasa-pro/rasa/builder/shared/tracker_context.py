import json
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from rasa.builder.copilot.constants import ROLE_ASSISTANT, ROLE_USER
from rasa.shared.core.constants import (
    DEFAULT_SLOT_NAMES,
    MANTLE_SESSION_START_METADATA_SLOT,
)
from rasa.shared.core.events import (
    ActionExecuted,
    BotUttered,
    FlowCompleted,
    FlowStarted,
    MemoryCleared,
    MemorySet,
    OrderedBlockCancelled,
    OrderedBlockCompleted,
    OrderedBlockEntered,
    OrderedBlockInterrupted,
    OrderedBlockResumed,
    SkillActivated,
    SkillCancelled,
    SkillCompleted,
    SkillInterrupted,
    SkillResumed,
    SlotSet,
    ToolExecuted,
    UserUttered,
    is_memory_write_event,
)
from rasa.shared.core.trackers import DialogueStateTracker

# The engine key is not in DEFAULT_SLOT_NAMES (that set is the domain slots).
_SLOTS_OMITTED_FROM_CONTEXT = DEFAULT_SLOT_NAMES | {MANTLE_SESSION_START_METADATA_SLOT}

# A tool's arguments or result can be large (a list of transactions, a fetched
# page). This much is enough to diagnose a call without crowding the prompt.
TOOL_VALUE_MAX_CHARS = 500
TRUNCATION_MARKER = "... (truncated)"


def _truncated_tool_value(value: Any) -> Any:
    """Return *value*, or its text cut to the limit when it is longer.

    A string is cut as it is; any other value is cut as its JSON text.
    """
    text = (
        value
        if isinstance(value, str)
        else json.dumps(value, ensure_ascii=False, default=str)
    )
    if len(text) <= TOOL_VALUE_MAX_CHARS:
        return value
    return text[:TOOL_VALUE_MAX_CHARS] + TRUNCATION_MARKER


def _truncated_tool_arguments(arguments: Any) -> Any:
    """Return *arguments* with each value cut on its own.

    Every argument name stays visible even when one value is long.
    """
    if not isinstance(arguments, dict):
        return _truncated_tool_value(arguments)
    return {name: _truncated_tool_value(value) for name, value in arguments.items()}


def _tool_call_data(event: ToolExecuted) -> Dict[str, Any]:
    """Summarize a tool call: what was called, with what, and how it ended."""
    data: Dict[str, Any] = {
        "tool_name": event.tool_name,
        "arguments": _truncated_tool_arguments(event.arguments),
        "source": event.source,
        "is_error": event.is_error,
    }
    if event.mcp_server is not None:
        data["mcp_server"] = event.mcp_server
    # Without a message to extract, the orchestrator records the whole result
    # as the error message, so the result is left out to avoid sending it twice.
    if event.result is not None and event.result != event.error_message:
        data["result"] = _truncated_tool_value(event.result)
    if event.error_message is not None:
        data["error_message"] = _truncated_tool_value(event.error_message)
    if event.is_hint is not None:
        data["is_hint"] = event.is_hint
    return data


class AssistantMessage(BaseModel):
    text: str


class UserMessage(BaseModel):
    text: str
    predicted_commands: List[str] = Field(default_factory=list)


class TrackerEvent(BaseModel):
    event: str
    data: Dict[str, Any] = Field(default_factory=dict)


class AssistantConversationTurn(BaseModel):
    user_message: Optional[UserMessage] = None
    assistant_messages: List[AssistantMessage] = Field(default_factory=list)
    context_events: List[TrackerEvent] = Field(default_factory=list)


class CurrentState(BaseModel):
    latest_message: Optional[str] = None
    active_flow: Optional[str] = None
    flow_stack: Optional[List[Dict[str, Any]]] = None
    slots: Optional[Dict[str, Any]] = None
    latest_action: Optional[str] = None
    followup_action: Optional[str] = None


class TrackerContext(BaseModel):
    conversation_turns: List[AssistantConversationTurn]
    current_state: CurrentState

    def to_openai_format(self) -> List[Dict[str, Any]]:
        """Convert the TrackerContext to a format suitable for OpenAI.

        Returns:
            A list of user and assistant messages in the format suitable for OpenAI.
        """
        messages: List[Dict[str, Any]] = []
        for turn in self.conversation_turns:
            if turn.user_message:
                messages.append({"role": ROLE_USER, "content": turn.user_message.text})
            for message in turn.assistant_messages:
                messages.append({"role": ROLE_ASSISTANT, "content": message.text})
        return messages

    @property
    def formatted_conversation_turns(self) -> List[Dict[str, Any]]:
        """Conversation turns in a structured format (USER / ASSISTANT / other events).

        Same data as conversation_turns but as a dict with key
        "conversation_history" and turns that clearly separate user message,
        assistant messages, and other tracker events.

        Example:
            [
                {
                    "turn_id": 1,
                    "USER": {
                        "text": "I want to transfer money",
                        "predicted_commands": ["start flow", "set slot", ...]
                    },
                    "ASSISTANT": [
                        {"text": "How much would you like to transfer?"}
                    ],
                    "other_tracker_events": [
                        {
                            "event": "action_executed",
                            "data": {"action_name": "action_ask_amount"}
                        },
                        {
                            "event": "slot_set",
                            "data": {
                                "slot_name": "amount_of_money",
                                "slot_value": 100,
                            },
                        }
                    ]
                }
            ]


        Returns:
            Dict with "conversation_history" key and list of turn dicts.
        """
        turn_id_key = "turn_id"
        user_turn_key = "USER"
        assistant_turn_key = "ASSISTANT"
        other_events_key = "other_tracker_events"
        formatted_turns: List[Dict[str, Any]] = []

        for turn_idx, turn in enumerate(self.conversation_turns, 1):
            turn_data: Dict[str, Any] = {turn_id_key: turn_idx}

            if turn.user_message:
                turn_data[user_turn_key] = turn.user_message.model_dump()

            if turn.assistant_messages:
                turn_data[assistant_turn_key] = [
                    assistant_message.model_dump()
                    for assistant_message in turn.assistant_messages
                ]

            if turn.context_events:
                turn_data[other_events_key] = [
                    event.model_dump() for event in turn.context_events
                ]

            formatted_turns.append(turn_data)

        return formatted_turns

    @classmethod
    def from_tracker(
        cls, tracker: Optional[DialogueStateTracker], max_turns: int = 10
    ) -> Optional["TrackerContext"]:
        """Convert a tracker to a TrackerContext."""
        if not tracker or not tracker.events:
            return None

        conversation_turns = cls._build_conversation_turns(tracker)
        conversation_turns = conversation_turns[-max_turns:]
        current_state = cls._build_current_state(tracker)

        return cls(
            conversation_turns=conversation_turns,
            current_state=current_state,
        )

    @staticmethod
    def _append_turn_if_nonempty(
        conversation_turns: List[AssistantConversationTurn],
        user_message: Optional[UserMessage],
        assistant_messages: List[AssistantMessage],
        context_events: List[TrackerEvent],
    ) -> None:
        if not (user_message or assistant_messages or context_events):
            return
        conversation_turns.append(
            AssistantConversationTurn(
                user_message=user_message,
                assistant_messages=assistant_messages,
                context_events=context_events,
            )
        )

    @classmethod
    def _append_context_event_if_any(
        cls,
        event: Any,
        current_context_events: List[TrackerEvent],
    ) -> None:
        context_event = cls._process_tracker_event(event)
        if context_event:
            current_context_events.append(context_event)

    @classmethod
    def _user_message_from_uttered(cls, event: UserUttered) -> UserMessage:
        predicted_commands = (
            [command.get("command") for command in event.commands]
            if event.commands
            else []
        )
        return UserMessage(
            text=event.text or "",
            predicted_commands=predicted_commands,
        )

    @classmethod
    def _build_conversation_turns(
        cls, tracker: DialogueStateTracker
    ) -> List[AssistantConversationTurn]:
        """Build conversation turns from tracker events."""
        conversation_turns: List[AssistantConversationTurn] = []
        current_user_message: Optional[UserMessage] = None
        current_assistant_messages: List[AssistantMessage] = []
        current_context_events: List[TrackerEvent] = []

        for event in tracker.applied_events():
            if isinstance(event, UserUttered):
                cls._append_turn_if_nonempty(
                    conversation_turns,
                    current_user_message,
                    current_assistant_messages,
                    current_context_events,
                )
                current_assistant_messages = []
                current_context_events = []
                current_user_message = cls._user_message_from_uttered(event)

            elif isinstance(event, BotUttered):
                current_assistant_messages.append(
                    AssistantMessage(text=event.text or "")
                )

            else:
                cls._append_context_event_if_any(event, current_context_events)

        if current_user_message or current_assistant_messages:
            conversation_turns.append(
                AssistantConversationTurn(
                    user_message=current_user_message,
                    assistant_messages=current_assistant_messages,
                    context_events=current_context_events,
                )
            )

        return conversation_turns

    @staticmethod
    def _process_tracker_event(event: Any) -> Optional[TrackerEvent]:
        if isinstance(event, ActionExecuted):
            return TrackerEvent(
                event=ActionExecuted.type_name,
                data={"action_name": event.action_name, "confidence": event.confidence},
            )

        elif (
            is_memory_write_event(event)
            and event.key not in _SLOTS_OMITTED_FROM_CONTEXT
        ):
            if isinstance(event, SlotSet):
                return TrackerEvent(
                    event=SlotSet.type_name,
                    data={"slot_name": event.key, "slot_value": event.value},
                )
            if isinstance(event, MemoryCleared):
                return TrackerEvent(
                    event=MemoryCleared.type_name,
                    data={"key": event.key},
                )
            return TrackerEvent(
                event=MemorySet.type_name,
                data={"key": event.key, "value": event.value},
            )

        elif isinstance(event, FlowStarted):
            return TrackerEvent(
                event=FlowStarted.type_name,
                data={"flow_id": event.flow_id},
            )

        elif isinstance(event, FlowCompleted):
            return TrackerEvent(
                event=FlowCompleted.type_name,
                data={"flow_id": event.flow_id},
            )

        elif isinstance(event, (SkillActivated, SkillCompleted)):
            return TrackerEvent(
                event=event.type_name,
                data={"skill_id": event.skill_id},
            )

        elif isinstance(event, (SkillCancelled, SkillInterrupted, SkillResumed)):
            return TrackerEvent(
                event=event.type_name,
                data={"skill_id": event.skill_id, "step_id": event.step_id},
            )

        elif isinstance(event, OrderedBlockEntered):
            return TrackerEvent(
                event=event.type_name,
                data={"skill_id": event.skill_id, "block_id": event.block_id},
            )

        elif isinstance(
            event,
            (
                OrderedBlockCompleted,
                OrderedBlockCancelled,
                OrderedBlockInterrupted,
                OrderedBlockResumed,
            ),
        ):
            return TrackerEvent(
                event=event.type_name,
                data={
                    "skill_id": event.skill_id,
                    "block_id": event.block_id,
                    "step_id": event.step_id,
                },
            )

        elif isinstance(event, ToolExecuted):
            return TrackerEvent(
                event=ToolExecuted.type_name, data=_tool_call_data(event)
            )
        else:
            return None

    @classmethod
    def _build_current_state(cls, tracker: DialogueStateTracker) -> CurrentState:
        """Build the current state from the tracker."""
        latest_message = tracker.latest_message.text if tracker.latest_message else None
        latest_action = (
            tracker.latest_action.get("action_name") if tracker.latest_action else None
        )
        followup_action = tracker.followup_action
        flow_stack = tracker.stack.as_dict() if tracker.stack else None
        slots = cls._extract_non_default_slots(tracker)
        active_flow = tracker.active_flow

        return CurrentState(
            latest_message=latest_message,
            active_flow=active_flow,
            flow_stack=flow_stack,
            latest_action=latest_action,
            followup_action=followup_action,
            slots=slots,
        )

    @classmethod
    def _extract_non_default_slots(
        cls, tracker: DialogueStateTracker
    ) -> Optional[Dict[str, Any]]:
        """Extract non-default slot values from the tracker."""
        if not tracker.slots:
            return None

        return {
            k: str(v.value)
            for k, v in tracker.slots.items()
            if v is not None and k not in _SLOTS_OMITTED_FROM_CONTEXT
        }
