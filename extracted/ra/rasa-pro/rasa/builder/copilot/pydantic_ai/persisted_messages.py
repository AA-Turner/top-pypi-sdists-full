"""Build persisted AG-UI messages from a completed pydantic-ai run.

Copilot v2 stores each turn as an ordered list of AG-UI Message rows so a
rehydrated thread reads exactly as it streamed. Rather than re-accumulate the
stream, this module reads pydantic-ai's own record of the run — the ordered
``ModelMessage`` parts on the run result — and maps them into AG-UI rows.
Because the parts already carry the real interleaving (reasoning, text, tool
calls, tool returns, more text, ...), stream order falls out for free.

Row rules (kept identical to what the client saw stream):
- Each ``ThinkingPart`` is its own reasoning row.
- Consecutive ``TextPart``s with no other part between them merge into one
  assistant text row, because the mapper keeps a single text section open
  across them and streams them as one message; anything else in between (a
  tool call, tool return, or reasoning) starts a fresh text row.
- Consecutive tool calls with no other part between them share one assistant
  row; text and tool calls never share a row.
- A tool return (a retried or failed call included) is its own ``tool`` row
  and ends any open tool-call grouping. Each custom event in a tool return's
  metadata follows it as a row whose role is the event's name, in the order the
  mapper streamed them.
- A successful Copilot skill load is one ``skill`` row (name, use case, version),
  matching the live ``skill_loaded`` event. The load's tool call, its result (the
  skill body), and any failed load are not persisted.

Text-only turns that never ran the agent (classifier-served replies, refused
runs) are built by :func:`rows_for_text_turn`, or by its halves — :func:`user_row`
and :func:`assistant_text_row` — for writers that persist a single row.

A turn the user stopped is saved as far as it got, then a :func:`run_stopped_row`.
A later turn that leaves the files of a stopped turn for the user to keep or
discard ends with a :func:`stop_decision_pending_row`.
"""

from __future__ import annotations

import uuid
from collections.abc import Collection, Sequence
from enum import Enum
from typing import Any

try:
    from pydantic_ai.messages import (
        LoadCapabilityReturnPart,
        ModelMessage,
        TextPart,
        ThinkingPart,
        ToolCallPart,
        ToolReturnPart,
    )
except ImportError as exc:
    raise ImportError(
        "pydantic-ai-slim is required for Copilot v2. "
        "Install with: pip install rasa-pro[copilot-v2]"
    ) from exc

from rasa.builder.copilot.pydantic_ai.custom_events import (
    custom_event,
    persisted_custom_event_row,
    tool_custom_events,
)
from rasa.builder.copilot.pydantic_ai.event_mapper import tool_result_content
from rasa.builder.copilot.pydantic_ai.skills import (
    LoadedSkillTracker,
    is_skill_load_part,
)
from rasa.builder.copilot.pydantic_ai.types import Message
from rasa.builder.copilot.skill_catalog import CopilotSkill

# Marker key on a persisted assistant row naming the response category that
# produced it (e.g. "greeting_detection", "guardrails_policy_violation").
# Contract mirrors the wire: marker present <=> the turn was served without an
# agent run, so a rehydrated thread renders the same variant the live stream
# produced. The host preflight persists its refused turns with this same key.
RESPONSE_CATEGORY_KEY = "responseCategory"

# The role of the row that closes a turn the user stopped.
RUN_STOPPED_ROLE = "run_stopped"
RUN_STOPPED_TEXT = "The user stopped this turn before it finished."
# The role of the row that closes a turn which left a stopped turn's files for
# the user to keep or discard.
STOP_DECISION_PENDING_ROLE = "stop_decision_pending"
STOP_DECISION_PENDING_TEXT = (
    "The user has not decided yet whether to keep a stopped turn's changes."
)


class UnresolvedStop(Enum):
    """What the last turn of a thread left open about a stopped turn."""

    STOPPED = "stopped"
    """The last turn was stopped by the user."""

    DECISION_PENDING = "decision_pending"
    """The last turn left a stopped turn's files for the user to keep or discard."""


def user_row(text: str, plan_answers: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build the AG-UI row for one user turn — the shape every writer stores.

    ``plan_answers`` stay on the row, so a reload shows a questions card as
    answered.
    """
    row: dict[str, Any] = {"id": uuid.uuid4().hex, "role": "user", "content": text}
    if plan_answers is not None:
        row["plan_answers"] = plan_answers
    return row


def assistant_text_row(
    text: str,
    *,
    response_category: str,
    message_id: str | None = None,
) -> dict[str, Any]:
    """Build the AG-UI row for one assistant reply produced without an agent run.

    Args:
        text: The reply text as it was streamed.
        response_category: Category value stored under ``responseCategory``.
        message_id: The streamed ``messageId``, so the persisted row is the row
            the history endpoint returns for it. A fresh id is assigned when
            omitted.
    """
    return {
        "id": message_id or f"msg-{uuid.uuid4().hex}",
        "role": "assistant",
        "content": text,
        RESPONSE_CATEGORY_KEY: response_category,
    }


def rows_for_text_turn(
    *,
    user_text: str | None,
    assistant_text: str,
    response_category: str,
    assistant_message_id: str | None = None,
    plan_answers: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Build the AG-UI rows for a text-only turn that bypassed the agent loop.

    Matches the row shapes the ``after_run`` hook writes for agent turns, plus
    the ``responseCategory`` marker on the assistant row. Keyword-only: three
    parameters share the ``str`` type, so a positional swap would type-check.

    Args:
        user_text: The user turn to persist, or ``None`` to omit the user row
            (mirrors the hook, which only persists a trailing user message).
        assistant_text: The reply text as it was streamed.
        response_category: Category value stored under ``responseCategory``.
        assistant_message_id: The streamed ``messageId``, so the persisted row
            is the row the history endpoint returns for it. A fresh id is
            assigned when omitted.
        plan_answers: The request's questions card answers, kept on the
            user row.

    Returns:
        Ordered rows for :meth:`ThreadStore.append_messages`.
    """
    rows: list[dict[str, Any]] = []
    if user_text is not None:
        rows.append(user_row(user_text, plan_answers))
    rows.append(
        assistant_text_row(
            assistant_text,
            response_category=response_category,
            message_id=assistant_message_id,
        )
    )
    return rows


def run_stopped_row(run_id: str, agent_id: str) -> dict[str, Any]:
    """Build the custom event row that marks a turn as stopped by the user."""
    event = custom_event(RUN_STOPPED_ROLE, {}, agent_id=agent_id, text=RUN_STOPPED_TEXT)
    return persisted_custom_event_row(event, f"{RUN_STOPPED_ROLE}-{run_id}")


def stop_decision_pending_row(run_id: str, agent_id: str) -> dict[str, Any]:
    """Build the custom event row that marks a stopped turn's files as undecided."""
    event = custom_event(
        STOP_DECISION_PENDING_ROLE,
        {},
        agent_id=agent_id,
        text=STOP_DECISION_PENDING_TEXT,
    )
    return persisted_custom_event_row(event, f"{STOP_DECISION_PENDING_ROLE}-{run_id}")


def unresolved_stop_of(rows: Sequence[dict[str, Any]]) -> UnresolvedStop | None:
    """Return what the last turn in ``rows`` left open about a stopped turn.

    Args:
        rows: A thread's persisted rows, oldest first.

    Returns:
        :attr:`UnresolvedStop.STOPPED` when the last turn was stopped,
        :attr:`UnresolvedStop.DECISION_PENDING` when it left a stopped turn's
        files undecided, and ``None`` otherwise.
    """
    last_role = rows[-1].get("role") if rows else None
    if last_role == RUN_STOPPED_ROLE:
        return UnresolvedStop.STOPPED
    if last_role == STOP_DECISION_PENDING_ROLE:
        return UnresolvedStop.DECISION_PENDING
    return None


def trailing_user_text(messages: Sequence[Message]) -> str | None:
    """Return the trailing user message's text, or None when there is none.

    The shared trailing-user predicate: a turn persists a user row iff the
    request's final message is a user message. Used by the ``after_run`` hook,
    the preflight's refused turns, and classifier-served turns so the three
    writers can never drift apart.
    """
    if messages and messages[-1].role == "user":
        return messages[-1].content
    return None


def rows_from_run_messages(
    new_messages: Sequence[ModelMessage],
    skills: Sequence[CopilotSkill] = (),
    *,
    output_tool_names: Collection[str] = frozenset(),
) -> list[dict[str, Any]]:
    """Map a completed run's new messages to ordered AG-UI message rows.

    Walks every part of every message in order. User/system prompt parts are
    ignored here — the latest user message is persisted separately from the
    request so the stored turn is not polluted with the concatenated prompt.

    Args:
        new_messages: The run's own ordered record of the turn.
        skills: The run's Copilot skills, which give a ``skill`` row its use
            case and version.
        output_tool_names: The run's output tools. Their calls, results and
            failed calls are not persisted, because the run's custom event row
            stands in for them. Nor are the other tool calls of the response
            that ended the run, which never ran.
    """
    rows: list[dict[str, Any]] = []
    skill_loads = LoadedSkillTracker(skills)
    skipped_call_ids = _calls_skipped_by_output(new_messages, output_tool_names)
    for message in new_messages:
        for part in message.parts:
            if _is_output_tool_part(part, output_tool_names) or (
                getattr(part, "tool_call_id", None) in skipped_call_ids
            ):
                continue
            if is_skill_load_part(part):
                _append_skill_load(rows, part, skill_loads)
            else:
                _append_part(rows, part)
    return rows


def _calls_skipped_by_output(
    new_messages: Sequence[ModelMessage], output_tool_names: Collection[str]
) -> set[str]:
    """Return the ids of the tool calls that pydantic-ai skipped to end the run.

    With ``end_strategy="early"`` a successful output tool call ends the run,
    and the other calls of its response never run. A failed output call ends
    nothing, so the other calls of its response did run.
    """
    succeeded_output_ids = {
        part.tool_call_id
        for message in new_messages
        for part in message.parts
        if isinstance(part, ToolReturnPart)
        and part.outcome == "success"
        and part.tool_name in output_tool_names
    }
    skipped: set[str] = set()
    for message in new_messages:
        call_ids = {
            part.tool_call_id
            for part in message.parts
            if isinstance(part, ToolCallPart)
        }
        if call_ids & succeeded_output_ids:
            skipped |= call_ids
    return skipped


def _is_output_tool_part(part: object, output_tool_names: Collection[str]) -> bool:
    return (
        isinstance(part, (ToolCallPart, ToolReturnPart))
        and part.tool_name in output_tool_names
    )


def _append_part(rows: list[dict[str, Any]], part: object) -> None:
    """Append the AG-UI row(s) for one pydantic-ai message part, in place."""
    if isinstance(part, TextPart):
        _append_text(rows, part)
    elif isinstance(part, ThinkingPart):
        _append_thinking(rows, part)
    elif isinstance(part, ToolCallPart):
        _append_tool_call(rows, part)
    elif isinstance(part, ToolReturnPart):
        _append_tool_return(rows, part)
    # UserPromptPart, SystemPromptPart, InstructionPart, RetryFeedbackPart (a
    # model-level retry that answers no tool call, so is not part of the visible
    # turn), and any future part kinds carry nothing we persist and are skipped.


def _append_text(rows: list[dict[str, Any]], part: TextPart) -> None:
    if not part.content:
        return
    open_row = _open_text_row(rows)
    if open_row is not None:
        # The mapper streamed consecutive text parts as one open section (one
        # message), so persist them as one row by concatenating verbatim — no
        # separator, matching how the deltas were streamed.
        open_row["content"] += part.content
        return
    rows.append(
        {
            "id": part.id or f"msg-{uuid.uuid4().hex}",
            "role": "assistant",
            "content": part.content,
        }
    )


def _append_thinking(rows: list[dict[str, Any]], part: ThinkingPart) -> None:
    if not part.content and not part.signature:
        return
    row: dict[str, Any] = {
        "id": part.id or f"think-{uuid.uuid4().hex}",
        "role": "reasoning",
        "content": part.content or "",
    }
    if part.signature:
        row["encryptedValue"] = part.signature
    rows.append(row)


def _append_tool_call(rows: list[dict[str, Any]], part: ToolCallPart) -> None:
    tool_call = {
        "id": part.tool_call_id,
        "type": "function",
        "function": {
            "name": part.tool_name,
            "arguments": part.args_as_json_str(),
        },
    }
    open_row = _open_tool_call_row(rows)
    if open_row is not None:
        open_row["toolCalls"].append(tool_call)
    else:
        rows.append(
            {
                "id": f"msg-{uuid.uuid4().hex}",
                "role": "assistant",
                "content": "",
                "toolCalls": [tool_call],
            }
        )


def _append_tool_return(rows: list[dict[str, Any]], part: ToolReturnPart) -> None:
    rows.append(
        {
            "id": f"tool-result-{part.tool_call_id}",
            "role": "tool",
            "content": tool_result_content(part),
            "toolCallId": part.tool_call_id,
        }
    )
    rows.extend(
        persisted_custom_event_row(
            event, f"{event['name']}-{part.tool_call_id}-{index}"
        )
        for index, event in enumerate(tool_custom_events(part))
    )


def _append_skill_load(
    rows: list[dict[str, Any]], part: object, skill_loads: LoadedSkillTracker
) -> None:
    """Append the ``skill`` row for a successful skill load; skip its other parts."""
    skill = skill_loads.observe(part)
    if skill is None or not isinstance(part, LoadCapabilityReturnPart):
        return
    rows.append(
        {
            "id": f"skill-{part.tool_call_id}",
            "role": "skill",
            "name": skill.name,
            "useCase": skill.use_case.value,
            "version": skill.version,
        }
    )


def _open_tool_call_row(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the last row iff it is an appendable tool-call row, else None.

    Consecutive tool calls group into one assistant row; any other part in
    between (text, reasoning, a tool return) leaves a non-tool-call row last and
    forces the next tool call to open a fresh row.
    """
    if not rows:
        return None
    last = rows[-1]
    if last.get("role") == "assistant" and "toolCalls" in last:
        return last
    return None


def _open_text_row(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Return the last row iff it is an appendable assistant text row, else None.

    An assistant text row has no ``toolCalls``; a tool-call row (assistant +
    ``toolCalls``), a tool row, or a reasoning row in between leaves a non-text
    row last and forces the next text part to open a fresh row — mirroring the
    mapper, which closes the text section on a tool or reasoning event.
    """
    if not rows:
        return None
    last = rows[-1]
    if last.get("role") == "assistant" and "toolCalls" not in last:
        return last
    return None
