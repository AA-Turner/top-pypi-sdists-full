"""When the model may answer the resume question for a paused task.

``builtin_continue_interrupted`` asks whether to go back to a paused task and
records the answer in ``wants_to_resume``. The model may also set it from a
message that already decided about the paused task ("let's go back to X"),
without the question being asked. This module decides when that prefill is
withheld, so the question is asked instead.
"""

from __future__ import annotations

from typing import Optional

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    MantleStackFrameType,
)
from rasa.mantle.builtin_skills import BUILTIN_CONTINUE_INTERRUPTED
from rasa.mantle.llm.tool_names import (
    FRAMEWORK_TOOL_NAMES,
    canonical_tool_name,
)
from rasa.mantle.memory.manager import SYSTEM_NAMESPACE
from rasa.mantle.memory.validation_tools import (
    is_memory_validation_tool,
)
from rasa.mantle.state.tracker_handle import TrackerHandle
from rasa.shared.core.events import (
    MemoryCleared,
    MemorySet,
    SkillActivated,
    SkillInterrupted,
    ToolExecuted,
    UserUttered,
)


def wants_to_resume_withheld(tracker_handle: TrackerHandle) -> bool:
    """Check whether ``wants_to_resume`` must not be set from this message."""
    return user_message_paused_task(tracker_handle) or (
        user_message_did_other_task_work(tracker_handle)
    )


def user_message_paused_task(tracker_handle: TrackerHandle) -> bool:
    """Check whether the latest user message is what paused a task.

    A task paused after the latest ``UserUttered`` was parked by that very
    message, for example a side skill. A pause before it
    means the side topic was already running when the customer spoke.
    """
    events = getattr(tracker_handle.tracker, "events", None) or ()
    for event in reversed(events):
        if isinstance(event, UserUttered):
            return False
        if isinstance(event, SkillInterrupted):
            return True
    return False


# Memory the engine writes on its own in a resume turn: system bookkeeping and
# the continue skill's own fields (e.g. the paused-task label).
_ENGINE_MEMORY_PREFIXES = (
    f"{SYSTEM_NAMESPACE}.",
    f"{BUILTIN_CONTINUE_INTERRUPTED}.",
)


def user_message_did_other_task_work(tracker_handle: TrackerHandle) -> bool:
    """Check whether the latest user message already did work for another task.

    Only the message that led to the resume question counts: work done between
    the latest ``UserUttered`` and the activation of
    ``builtin_continue_interrupted`` in the same turn. A memory write (a set or
    a clear) or a non-engine tool call there means the message answered the
    side topic's own question (e.g. "yes, block it"). Failed tool calls count
    too.

    Not counted:

    * engine tools such as ``complete`` or ``set_memory``, which also run on a
      plain "thanks, let's go back";
    * engine bookkeeping writes and writes to the paused task, which are about
      that task, not the side topic;
    * memory validation tools (``run_after_setting_<field>``), which run after
      a write: the write itself decides, and a rejected write still leaves
      its rollback write behind;
    * anything after the resume question was asked, including a reply to it
      that also asks something else.
    """
    events = getattr(tracker_handle.tracker, "events", None) or ()
    skipped_prefixes: tuple[str, ...] = _ENGINE_MEMORY_PREFIXES
    paused_prefix = _paused_task_memory_prefix(tracker_handle)
    if paused_prefix is not None:
        skipped_prefixes = (*skipped_prefixes, paused_prefix)

    before_resume_question = False
    for event in reversed(events):
        if isinstance(event, UserUttered):
            return False
        if not before_resume_question:
            before_resume_question = (
                isinstance(event, SkillActivated)
                and event.skill_id == BUILTIN_CONTINUE_INTERRUPTED
            )
            continue
        if isinstance(event, (MemorySet, MemoryCleared)) and not event.key.startswith(
            skipped_prefixes
        ):
            return True
        if isinstance(event, ToolExecuted) and not _is_engine_or_validation_tool(event):
            return True
    return False


def _is_engine_or_validation_tool(event: ToolExecuted) -> bool:
    """Check whether a tool call is an engine tool or a memory validation tool.

    Only local calls can be either. An MCP tool may still be named like a
    retired engine tool (``set_fields``), so its name is taken as is.
    """
    if event.source != "local":
        return event.tool_name in FRAMEWORK_TOOL_NAMES
    if is_memory_validation_tool(event.tool_name):
        return True
    return canonical_tool_name(event.tool_name) in FRAMEWORK_TOOL_NAMES


def _paused_task_memory_prefix(tracker_handle: TrackerHandle) -> Optional[str]:
    """Return the memory key prefix of the task the resume question is about."""
    for frame in reversed(tracker_handle.stack.frames):
        if getattr(frame, "frame_type", None) == MantleStackFrameType.INTERRUPT:
            skill_id = getattr(frame, "skill_id", None)
            return f"{skill_id}." if skill_id else None
    return None
