from collections.abc import Iterable

from mistralai.vibe_agents.session_workflow import task_protocol

type ReplayEntry = (
    task_protocol.MessageHistoryEntry | task_protocol.TaskCallHistoryEntry | task_protocol.TaskResultHistoryEntry
)

_ASK_USER_QUESTION = "ask_user_question"
_CALLBACK_RESULT = "callback_result"
# Mistral's API accepts only 9-character alphanumeric tool call ids.
_TOOL_CALL_ID_LENGTH = 9


def model_conversation(entries: Iterable[task_protocol.HistoryEntry]) -> list[ReplayEntry]:
    """Reshape stored history into the conversation the model saw, in that order.

    The result holds only messages, model tool calls and the results that answer them. Each
    provider converts it to its own message shape.
    """

    conversation = _conversation_with_answered_questions(entries)
    in_model_order = _steers_after_their_tool_round(conversation)
    return _drop_unpaired_tool_entries(in_model_order)


def _conversation_with_answered_questions(entries: Iterable[task_protocol.HistoryEntry]) -> list[ReplayEntry]:
    # Keeps messages, model tool calls and their results. The model's tool call id for a question
    # is not stored, only the callback UUID and the answer row under it, so an answered question
    # replays as a tool call and its result where the answer was stored. Other callback rows and
    # every other entry kind are dropped.
    conversation: list[ReplayEntry] = []
    asked: dict[str, task_protocol.CallbackTaskCallHistoryEntryPayload] = {}
    for entry in entries:
        if isinstance(entry, task_protocol.MessageHistoryEntry):
            conversation.append(entry)
            continue
        if isinstance(entry, task_protocol.TaskCallHistoryEntry):
            payload = entry.payload
            if isinstance(payload, task_protocol.TaskCallHistoryEntryPayload):
                conversation.append(entry)
                continue
            if (
                isinstance(payload, task_protocol.CallbackTaskCallHistoryEntryPayload)
                and payload.name == _ASK_USER_QUESTION
            ):
                asked[str(payload.id)] = payload
            continue
        if not isinstance(entry, task_protocol.TaskResultHistoryEntry):
            continue
        if entry.payload.name != _CALLBACK_RESULT:
            conversation.append(entry)
            continue
        question = asked.pop(entry.payload.id, None)
        if question is not None:
            conversation.extend(_question_tool_round(question, answer=entry))
    return conversation


def _question_tool_round(
    question: task_protocol.CallbackTaskCallHistoryEntryPayload, *, answer: task_protocol.TaskResultHistoryEntry
) -> list[ReplayEntry]:
    tool_call_id = question.id.hex[:_TOOL_CALL_ID_LENGTH]
    state = answer.payload.state
    return [
        task_protocol.TaskCallHistoryEntry(
            payload=task_protocol.TaskCallHistoryEntryPayload(id=tool_call_id, name=question.name, input=question.input)
        ),
        task_protocol.TaskResultHistoryEntry(
            payload=task_protocol.TaskResultHistoryEntryPayload(
                id=tool_call_id,
                name=question.name,
                state=state.model_copy(update={"id": tool_call_id}) if state is not None else None,
            )
        ),
    ]


def _steers_after_their_tool_round(entries: list[ReplayEntry]) -> list[ReplayEntry]:
    # A steer is stored when sent, but the model gets it only after its tool round's results.
    # A held steer is released after the round's last result. If a call never gets a result, the
    # steer is released before the next message or tool call.
    ordered: list[ReplayEntry] = []
    held: list[ReplayEntry] = []
    open_calls: list[str] = []
    for entry in entries:
        if isinstance(entry, task_protocol.TaskCallHistoryEntry):
            if held:
                ordered.extend(held)
                held.clear()
                open_calls.clear()
            open_calls.append(str(entry.payload.id))
            ordered.append(entry)
            continue
        if isinstance(entry, task_protocol.TaskResultHistoryEntry):
            ordered.append(entry)
            if entry.payload.id in open_calls:
                open_calls.remove(entry.payload.id)
            if held and not open_calls:
                ordered.extend(held)
                held.clear()
            continue
        if _is_user_message(entry) and open_calls:
            held.append(entry)
            continue
        ordered.extend(held)
        held.clear()
        open_calls.clear()
        ordered.append(entry)
    ordered.extend(held)
    return ordered


def _drop_unpaired_tool_entries(entries: list[ReplayEntry]) -> list[ReplayEntry]:
    # Providers reject a call left open and a result that answers no earlier call. A result pairs
    # with the nearest earlier open call of its id, because ids repeat. Some OpenAI-compatible
    # parsers reuse call_0 in every response, and a retried step reuses its id.
    open_calls: dict[str, list[int]] = {}
    paired: set[int] = set()
    for position, entry in enumerate(entries):
        if isinstance(entry, task_protocol.TaskCallHistoryEntry):
            open_calls.setdefault(str(entry.payload.id), []).append(position)
            continue
        if not isinstance(entry, task_protocol.TaskResultHistoryEntry):
            continue
        waiting = open_calls.get(entry.payload.id)
        if waiting:
            paired.update((waiting.pop(), position))
    return [
        entry
        for position, entry in enumerate(entries)
        if isinstance(entry, task_protocol.MessageHistoryEntry) or position in paired
    ]


def _is_user_message(entry: ReplayEntry) -> bool:
    return isinstance(entry, task_protocol.MessageHistoryEntry) and entry.payload.role == "user"
