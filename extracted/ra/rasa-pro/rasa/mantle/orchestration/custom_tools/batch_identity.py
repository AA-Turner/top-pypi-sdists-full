"""Identity of one dispatched tool batch, for the no-progress repeat stop.

Call ids and argument-key order are not part of the identity. A value that
cannot be canonicalised makes the batch incomparable, so the turn does not
treat it as a repeat.
"""

from __future__ import annotations

import json
from typing import Any, Mapping, Optional, Sequence

from pydantic import BaseModel, ConfigDict

from rasa.mantle.llm.tool_names import TOOL_LISTEN
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.providers.llm.llm_response import LLMToolCall

OUTCOME_ENGINE_REFUSAL = "engine_refusal"
"""Previous batch was refused before the tool did its work."""

OUTCOME_SUCCESS_NOOP = "success_noop"
"""Previous batch ran, succeeded, and left skill state unchanged."""

OUTCOME_RAN = "ran"
"""A dispatched batch in which every call succeeded.

Not stored. ``stopping_outcome`` records ``success_noop`` only when the
progress snapshot is also unchanged.
"""


class StoppingToolBatch(BaseModel):
    """The previous dispatched batch that can stop an identical follow-up."""

    model_config = ConfigDict(frozen=True)

    request_key: tuple[tuple[str, str], ...]
    outcome: str
    progress_key: str


class PreviousToolBatch:
    """Turn-local holder for the previous batch, when that batch can stop a repeat.

    Lives for one ``_iterate_turn`` call. A new user message starts a new
    holder, so the same request is allowed again on the next message.
    """

    def __init__(self) -> None:
        """Start with no previous batch."""
        self.stopping: Optional[StoppingToolBatch] = None


def tool_batch_key(
    tool_calls: Sequence[LLMToolCall],
) -> Optional[tuple[tuple[str, str], ...]]:
    """Return a comparable key for *tool_calls*, or ``None`` when incomparable.

    ``listen`` is ignored. Missing arguments match ``{}``. Tool order and
    argument-key order do not matter. Two copies of one tool stay two copies.
    The string ``"1"`` and the number ``1`` do not match. A value
    ``json.dumps`` cannot encode makes the whole batch incomparable.
    """
    calls = [call for call in tool_calls if call.tool_name != TOOL_LISTEN]
    if not calls:
        return None
    parts: list[tuple[str, str]] = []
    for call in calls:
        encoded = _canonical_args(call.tool_args or {})
        if encoded is None:
            return None
        parts.append((call.tool_name, encoded))
    parts.sort()
    return tuple(parts)


def _canonical_args(tool_args: Any) -> Optional[str]:
    """Return a stable encoding of *tool_args*, or ``None`` if it cannot."""
    try:
        return json.dumps(tool_args, sort_keys=True)
    except (TypeError, ValueError):
        return None


def _encoded_stack_frame(frame: tuple[Any, ...]) -> list[Any]:
    """Encode one frame as id, type, and step id.

    A missing step id is ``None``, so a two-element signature still compares.
    """
    frame_id = frame[0]
    frame_type = frame[1] if len(frame) > 1 else None
    step_id = frame[2] if len(frame) > 2 else None
    return [
        frame_id,
        None if frame_type is None else str(frame_type),
        None if step_id is None else str(step_id),
    ]


def progress_key_for_turn(
    tracker_handle: TrackerHandle,
    memory_values: Mapping[str, Any],
    stack: Sequence[tuple[Any, ...]],
) -> Optional[str]:
    """Return a comparable snapshot of skill progress, or ``None``.

    Stack place (frame id, type, and step id), active-scope memory, and the
    pending confirmation identity are the progress that makes a repeated
    request worth running. A value that cannot be encoded means the snapshot
    changed: the caller must not treat this turn as stuck. Confirmation
    wording and tool-call metadata are left out; they are not a change in
    what the tool would do.
    """
    pending = tracker_handle.pending_tool_confirmation_for_active_frame()
    if pending is None:
        pending_part: Any = None
    else:
        encoded_args = _canonical_args(pending.tool_args or {})
        if encoded_args is None:
            return None
        pending_part = [
            pending.tool_name,
            pending.skill_id,
            pending.frame_id,
            pending.execute_step_id,
            encoded_args,
        ]
    encoded_stack = [_encoded_stack_frame(frame) for frame in stack]
    return _canonical_args(
        {
            "stack": encoded_stack,
            "memory": dict(memory_values),
            "pending": pending_part,
        }
    )


def matching_stopping_batch(
    tool_calls: Sequence[LLMToolCall],
    previous_batch: Optional[PreviousToolBatch],
    progress_key: Optional[str],
) -> Optional[StoppingToolBatch]:
    """Return the stopping batch when *tool_calls* repeat it without new progress.

    Returns ``None`` when no batch is stopping, the progress snapshot differs
    or cannot be compared, or the request key differs or cannot be
    canonicalised.
    """
    if previous_batch is None or previous_batch.stopping is None:
        return None
    stopping = previous_batch.stopping
    if stopping.outcome not in (OUTCOME_ENGINE_REFUSAL, OUTCOME_SUCCESS_NOOP):
        return None
    if progress_key is None or progress_key != stopping.progress_key:
        return None
    key = tool_batch_key(tool_calls)
    if key is None or key != stopping.request_key:
        return None
    return stopping


def remember_dispatched_batch(
    previous_batch: Optional[PreviousToolBatch],
    tool_calls: Sequence[LLMToolCall],
    batch_outcome: Optional[str],
    progress_key: Optional[str],
) -> None:
    """Replace the stopping batch with this dispatch, or clear it.

    An incomparable request or progress snapshot clears the holder, so the
    next step is not treated as a repeat.
    """
    if previous_batch is None:
        return
    key = tool_batch_key(tool_calls)
    if (
        batch_outcome in (OUTCOME_ENGINE_REFUSAL, OUTCOME_SUCCESS_NOOP)
        and key is not None
        and progress_key is not None
    ):
        previous_batch.stopping = StoppingToolBatch(
            request_key=key,
            outcome=batch_outcome,
            progress_key=progress_key,
        )
        return
    previous_batch.stopping = None


def stopping_outcome(
    batch_outcome: Optional[str],
    progress_before: Optional[str],
    progress_after: Optional[str],
) -> Optional[str]:
    """Return the stopping outcome when this batch made no progress.

    ``engine_refusal`` stays ``engine_refusal``. ``ran`` becomes
    ``success_noop``. A progress change, an incomparable snapshot, or any
    other dispatch outcome returns ``None``.
    """
    if (
        progress_before is None
        or progress_after is None
        or progress_before != progress_after
    ):
        return None
    if batch_outcome == OUTCOME_ENGINE_REFUSAL:
        return OUTCOME_ENGINE_REFUSAL
    if batch_outcome == OUTCOME_RAN:
        return OUTCOME_SUCCESS_NOOP
    return None
