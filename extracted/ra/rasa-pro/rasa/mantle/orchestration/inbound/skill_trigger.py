"""Start a skill when the user message is exactly ``/<folder id>``.

The id is case-sensitive. A message with more words after the id is not a
command, and the text is routed unchanged. A command that names a skill the
router cannot start is left unchanged.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import structlog

from rasa.mantle.builtin_skills import BUILTIN_UNSUPPORTED_REQUEST_HANDLER
from rasa.mantle.orchestration.custom_tools.payload import is_engine_refusal
from rasa.mantle.orchestration.dispatch_result import STATUS_HINT
from rasa.mantle.skills.skill_command import parse_skill_trigger
from rasa.mantle.skills.skill_utils import lifecycle_skill_id_for_frame
from rasa.mantle.state.turn import IncomingTurn

if TYPE_CHECKING:
    from rasa.mantle.orchestration.skill_executor import SkillExecutor
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.state.tracker_handle import TrackerHandle

structlogger = structlog.get_logger()

_NOT_ROUTABLE = "not_routable"
_ENGINE_REFUSAL = "engine_refusal"
_ACTIVATION_FAILED = "activation_failed"


async def apply_inbound_skill_trigger(
    *,
    tracker_handle: TrackerHandle,
    turn: IncomingTurn,
    skill_executor: SkillExecutor,
    skill_catalog: SkillCatalog,
) -> IncomingTurn:
    """Start a routable skill when *turn* is a ``/<skill_id>`` command.

    Voice turns are never commands. A caller cannot speak a leading slash, so
    the transcript stays ordinary speech.

    A successful start suppresses the command so the skill loop does not
    treat it as a user request. A hint suppresses the command too, and this
    turn's prompt gets the hint text so the model still sees the guidance.
    The same suppression applies when a
    routable folder id is already the active skill, including while one of
    its blocks is the live frame: the stack is left as it is. If that frame
    is still waiting on a collect field, this turn's prompt gets the same
    field note ``activate`` would attach, so the model still sees the open
    question. An ``llm_invokable: false`` or unavailable skill is left as typed
    text even when it is already active. Engine-managed lifecycle skills are
    left as typed text too, except allowlisted ids such as
    ``builtin_session_start``.
    Extra words are not a command, so the turn is unchanged. A command the
    catalog will not start, or an activation error, is logged and left as
    typed text. The same applies while the unsupported-request decline is
    the active skill: ``activate`` is refused then, so the command stays
    typed text.

    A routable command is never the answer to a parked collect. A collect
    that resumes during this turn is asked again instead of being handed to
    the model.

    Args:
        tracker_handle: Live tracker for this turn.
        turn: Inbound user turn. Callers pass user-message turns only.
        skill_executor: Executor whose ``activate`` path starts the skill.
        skill_catalog: Catalog that decides which folder ids are routable.

    Returns:
        The turn to run. A start sets ``suppress_llm_user_message``. A hint
        does the same and sets ``llm_user_message`` to the hint text. A
        continue sets ``suppress_llm_user_message``, and sets
        ``llm_user_message`` to the open collect note when one exists.
    """
    if turn.is_voice:
        return turn
    skill_id = parse_skill_trigger(turn.text)
    if skill_id is None:
        return turn

    memory_values = skill_executor.current_memory_values(tracker_handle)
    if not skill_catalog.can_start_from_command(skill_id, dict(memory_values)):
        _log_not_started(skill_id, _NOT_ROUTABLE)
        return turn

    skill_executor.note_skill_command()
    if skill_id == tracker_handle.active_skill_id:
        structlogger.info("mantle.skill_trigger.continued", skill_id=skill_id)
        # The command is not the answer to an open collect. The field note
        # activate attaches is the stand-in, so the model still sees the
        # question. No note means the current user line stays omitted.
        update: dict[str, str | bool] = {"suppress_llm_user_message": True}
        collect_note = skill_executor.open_collect_continue_note(tracker_handle)
        if collect_note is not None:
            update["llm_user_message"] = collect_note
        return turn.model_copy(update=update)

    if _decline_skill_is_active(skill_catalog, tracker_handle):
        _log_not_started(skill_id, _ENGINE_REFUSAL)
        return turn

    result = await skill_executor.dispatch_activate(
        {"target_id": skill_id},
        tracker_handle,
        dict(memory_values),
    )
    if result.is_error:
        reason = (
            _ENGINE_REFUSAL if is_engine_refusal(result.content) else _ACTIVATION_FAILED
        )
        _log_not_started(skill_id, reason)
        return turn

    started: dict[str, str | bool] = {"suppress_llm_user_message": True}
    if result.status == STATUS_HINT and result.content:
        started["llm_user_message"] = result.content
    structlogger.info("mantle.skill_trigger.started", skill_id=skill_id)
    return turn.model_copy(update=started)


def _decline_skill_is_active(
    skill_catalog: SkillCatalog,
    tracker_handle: TrackerHandle,
) -> bool:
    """Return whether the unsupported-request decline is the active skill.

    ``dispatch_tool_call`` refuses ``activate`` in that state. A typed command
    uses the same refusal, so it does not start another skill during the decline.
    """
    return (
        lifecycle_skill_id_for_frame(skill_catalog, tracker_handle.active_frame)
        == BUILTIN_UNSUPPORTED_REQUEST_HANDLER
    )


def _log_not_started(skill_id: str, reason: str) -> None:
    """Log why a skill command did not start.

    A token that failed the catalog check is user text, so the line carries
    only the reason. A failed activation is logged with the id, since the
    catalog has already accepted it.
    """
    if reason == _NOT_ROUTABLE:
        structlogger.info("mantle.skill_trigger.not_started", reason=reason)
        return
    structlogger.info(
        "mantle.skill_trigger.not_started",
        skill_id=skill_id,
        reason=reason,
    )
