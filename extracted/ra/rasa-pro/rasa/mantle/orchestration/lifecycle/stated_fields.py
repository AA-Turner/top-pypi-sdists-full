"""Write the values an ``activate`` call carries for the skill it starts.

The skill executor decides whether the skill is starting fresh or resuming, resets
a fresh run itself, and then asks :class:`StatedFieldsWriter` to store the
bag. The writer does not reset, and it does not decide whether the skill may
run. A ``when`` trigger is evaluated only when the caller says the skill is
actually running.

:func:`hold_stated_fields` is the path for a skill that is not active yet.
It coerces the bag and returns the values to keep on the pending frame. It
does not write memory, so those values cannot satisfy a precondition.
:func:`coerce_stated_fields` is the same coerce without writing, for a skill
that is already running.
:func:`redact_pii_in_activate_arguments` and
:func:`redact_pii_in_set_memory_arguments` replace ``pii: true`` values in the
recorded ``activate`` and ``set_memory`` calls so ``ToolExecuted`` and trace
spans do not keep them.
:func:`redact_pii_in_execute_step_arguments` does the same for ordered-block
``execute_tool`` parameter maps replayed to the model.
"""

from __future__ import annotations

from enum import Enum
from typing import TYPE_CHECKING, Any, Callable, Literal, Mapping, Protocol

from pydantic import BaseModel, ConfigDict

from rasa.mantle.llm.tool_names import ACTIVATE_MEMORY_ITEMS, TOOL_SET_MEMORY
from rasa.mantle.memory.validation_tools import (
    snapshot_accessible_memory,
)
from rasa.mantle.orchestration.settable_write import (
    coerce_settable_value,
    write_settable_field,
)
from rasa.mantle.prompts.memory_lines import tool_result_value
from rasa.mantle.skills.catalog import (
    SkillCatalog,
    ask_before_filling_field_names,
    recordable_field_names,
)
from rasa.mantle.skills.skill import Skill
from rasa.mantle.state.provenance import ACTIVATE_WRITE_TOOL, iter_slot_writes
from rasa.utils.secret_redaction import REDACTED_VALUE

if TYPE_CHECKING:
    from rasa.mantle.memory.field import MemoryField
    from rasa.mantle.orchestration.settable_write import CallToolFunc
    from rasa.mantle.orchestration.verbatim_triggers import VerbatimTriggerEvaluator
    from rasa.mantle.state.tracker_handle import TrackerHandle


class FieldStart(Enum):
    """Whether stated fields are filled on a new run or a skill already on the stack."""

    FRESH = "fresh"
    RESUME = "resume"


FieldOutcomeKind = Literal["set", "already", "held", "refused", "not_set"]

# Model writes of an ask_before_filling field are refused until its question
# has been asked. Authored writes (a set_memory step, an initial value) do
# not go through this path.
ASK_BEFORE_QUESTION_REASON = "ask this question before filling it"


def field_outcome(
    name: str, kind: FieldOutcomeKind, detail: Any = "", *, pii: bool = False
) -> str:
    """Format one field's result for the model.

    ``kind`` is one of :data:`FieldOutcomeKind`.
    ``detail`` is the value for ``set``, ``already``, ``held`` and ``refused``,
    and the reason for ``not_set``. A *pii* value is shown as a placeholder.
    """
    if kind == "not_set":
        return f"{name}: not set: {detail}"
    shown = tool_result_value(detail, pii=pii)
    if kind == "set":
        return f"{name}: set to {shown}"
    if kind == "already":
        return f"{name}: already {shown}"
    if kind == "held":
        return f"{name}: held {shown} until the skill starts"
    return (
        f"{name}: not set: already set to {shown} "
        f"(call '{TOOL_SET_MEMORY}' to change a value captured earlier)"
    )


def _stated_entry(
    skill: Skill,
    name: Any,
    value: Any,
    *,
    blocked: frozenset[str] = frozenset(),
) -> tuple[MemoryField | None, Any, str | None]:
    """Return the field, the value in its type, and why the value is refused.

    A name that is not a recordable field of *skill* is refused before its value
    is looked at, so the field is ``None`` for it. *blocked* names are
    ``ask_before_filling`` fields whose question has not been asked yet.
    """
    if not isinstance(name, str) or name not in recordable_field_names(skill):
        return None, value, "not a field of this skill"
    field = skill.memory.definition.all_fields().get(name)
    if name in blocked:
        return field, value, ASK_BEFORE_QUESTION_REASON
    stored, reason = coerce_settable_value(field, value)
    return field, stored, reason


class StatedFieldsResult(BaseModel):
    """Values a stated-fields call can keep, and the note for the model."""

    model_config = ConfigDict(frozen=True)

    values: dict[str, Any] = {}
    note: str | None = None


def hold_stated_fields(
    skill: Skill,
    fields: Any,
    existing: Mapping[str, Any] | None = None,
) -> StatedFieldsResult:
    """Coerce *fields* onto the hold for a skill that is not active yet.

    A value that is not one of the skill's fields, or that fails its type or
    allowed set, is left out. Repeating a value already on the hold reports
    ``already`` and does not replace it. Nothing is written to memory.
    """
    current = dict(existing or {})
    if not isinstance(fields, dict) or not fields:
        return StatedFieldsResult(values=current)
    notes: list[str] = []
    blocked = ask_before_filling_field_names(skill)
    for field_name, value in fields.items():
        field, coerced, reason = _stated_entry(
            skill, field_name, value, blocked=blocked
        )
        if field is not None and field.pii:
            notes.append(
                field_outcome(
                    field_name,
                    "not_set",
                    "a private value is not kept before the skill starts; "
                    "ask for it once the skill is running",
                )
            )
            continue
        if reason is not None:
            notes.append(field_outcome(str(field_name), "not_set", reason))
            continue
        if field_name in current and current[field_name] == coerced:
            notes.append(field_outcome(field_name, "already", coerced))
            continue
        current[field_name] = coerced
        notes.append(field_outcome(field_name, "held", coerced))
    if not notes:
        return StatedFieldsResult(values=current)
    return StatedFieldsResult(values=current, note="; ".join(notes))


def coerce_stated_fields(
    skill: Skill,
    fields: Mapping[str, Any],
    *,
    blocked: frozenset[str] | None = None,
) -> StatedFieldsResult:
    """Return coerced values that this skill can store, plus drop notes.

    Invalid or ineligible values are left out. Nothing is written. *blocked*
    names are ``ask_before_filling`` fields whose question has not been asked.
    """
    coerced: dict[str, Any] = {}
    if not fields:
        return StatedFieldsResult()
    notes: list[str] = []
    blocked_fields = blocked or frozenset()
    for field_name, value in fields.items():
        _, stored, reason = _stated_entry(
            skill, field_name, value, blocked=blocked_fields
        )
        if reason is not None:
            notes.append(field_outcome(str(field_name), "not_set", reason))
            continue
        coerced[field_name] = stored
    return StatedFieldsResult(values=coerced, note="; ".join(notes) if notes else None)


def stated_memory_bag(arguments: Mapping[str, Any]) -> Any:
    """Return the ``memory_items`` bag on an ``activate`` or ``enter`` call.

    ``activate`` lists that argument. ``enter`` does not, and still records
    the object when the model sends one. An empty bag is returned as empty.
    """
    return arguments.get(ACTIVATE_MEMORY_ITEMS)


def redact_pii_in_activate_arguments(
    skill: Skill | None,
    arguments: Mapping[str, Any],
) -> dict[str, Any]:
    """Replace ``pii: true`` values in an ``activate`` argument bag.

    The hold never stores those values, but ``ToolExecuted`` would otherwise
    keep the plaintext the model passed in ``memory_items``.

    Args:
        skill: Owning skill for the activate ``target_id``, or ``None``.
        arguments: Raw activate arguments from the tool call.

    Returns:
        A shallow copy of *arguments* with private field values replaced.
        The bag is dropped when *skill* is missing, because there is then
        no schema to tell which values are private.
    """
    recorded = dict(arguments)
    if skill is None:
        recorded.pop(ACTIVATE_MEMORY_ITEMS, None)
        return recorded
    bag = recorded.get(ACTIVATE_MEMORY_ITEMS)
    if not isinstance(bag, dict):
        return recorded
    declared = skill.memory.definition.all_fields()
    redacted: dict[str, Any] = {}
    changed = False
    for name, value in bag.items():
        field = declared.get(name) if isinstance(name, str) else None
        if field is not None and field.pii:
            redacted[name] = REDACTED_VALUE
            changed = True
        else:
            redacted[name] = value
    if changed:
        recorded[ACTIVATE_MEMORY_ITEMS] = redacted
    return recorded


def redact_pii_in_set_memory_arguments(
    catalog: SkillCatalog,
    scope_skill_id: str | None,
    arguments: Mapping[str, Any],
) -> dict[str, Any]:
    """Replace ``pii: true`` values in a recorded ``set_memory`` call.

    A bare name belongs to *scope_skill_id*, the skill active when the call
    started. A qualified ``<skill_id>.<item>`` name belongs to that skill: a
    paused task's item, which resumes the task.

    Returns:
        A shallow copy of *arguments* with private values replaced.
    """
    recorded = dict(arguments)
    for name in arguments:
        if not isinstance(name, str):
            continue
        skill_id, _, item = name.partition(".")
        if not item:
            skill_id, item = scope_skill_id or "", name
        skill = catalog.skill_by_id(skill_id) if skill_id else None
        field = skill.memory.definition.all_fields().get(item) if skill else None
        if field is not None and field.pii:
            recorded[name] = REDACTED_VALUE
    return recorded


def _latest_provenance_slots(events: Any) -> dict[str, Any]:
    """Return the latest provenance for each slot that has one."""
    found: dict[str, Any] = {}
    for event, provenance in iter_slot_writes(events):
        if provenance is not None:
            found[event.key] = provenance
    return found


class CorrectionDispatch(Protocol):
    """The correction call a changed stated value on a resume is routed through.

    Declared here rather than importing the correction executor, which lives in
    the tool-call layer above this module.
    """

    async def dispatch(
        self, tool_args: dict[str, Any], tracker_handle: TrackerHandle
    ) -> str:
        """Apply the changed value as a correction and return its result text."""
        ...


class StatedFieldsWriter:
    """Store an ``activate`` bag onto one skill.

    A fresh run treats a schema default as unset, and refuses to overwrite a
    value that is already something else. A resume sends a changed value
    through correction. A default nobody's write provenance covers is unset
    on a resume too, so it can be filled with a plain write.
    """

    def __init__(
        self,
        *,
        correction: CorrectionDispatch,
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        call_tool_func: CallToolFunc,
        trigger_evaluator: VerbatimTriggerEvaluator,
        blocked_fields: Callable[[Skill, TrackerHandle], frozenset[str]] | None = None,
    ) -> None:
        self._correction = correction
        self._tool_funcs = tool_funcs
        self._call_tool_func = call_tool_func
        self._trigger_evaluator = trigger_evaluator
        self._blocked_fields = blocked_fields or (
            lambda _skill, _tracker_handle: frozenset()
        )

    async def write(
        self,
        fields: Any,
        tracker_handle: TrackerHandle,
        *,
        skill: Skill,
        start: FieldStart,
        run_triggers: bool,
    ) -> str | None:
        """Write *fields* onto *skill* and return the note for the model."""
        if not isinstance(fields, dict) or not fields:
            return None
        memory = tracker_handle.memory
        target_id = skill.id
        memory_values_before = snapshot_accessible_memory(memory, skill.id)
        stated_slots = (
            _latest_provenance_slots(tracker_handle.tracker.events)
            if start is FieldStart.RESUME
            else {}
        )
        results: list[str] = []
        any_written = False
        blocked = self._blocked_fields(skill, tracker_handle)
        for field_name, value in fields.items():
            field, value, reason = _stated_entry(
                skill, field_name, value, blocked=blocked
            )
            if reason is not None:
                results.append(field_outcome(str(field_name), "not_set", reason))
                continue
            pii = field is not None and field.pii
            existing = _memory_entry_or_none(memory, skill.id, field_name)
            if (
                existing is not None
                and existing.value is not None
                and not _is_unstated_default(
                    field,
                    existing.value,
                    start=start,
                    slot_name=memory.resolve(skill.id, field_name),
                    stated_slots=stated_slots,
                    skill_id=skill.id,
                    frames=tracker_handle.stack.frames,
                )
            ):
                if existing.value == value:
                    results.append(field_outcome(field_name, "already", value, pii=pii))
                elif start is FieldStart.FRESH:
                    results.append(
                        field_outcome(field_name, "refused", existing.value, pii=pii)
                    )
                else:
                    results.append(
                        await self._correction.dispatch(
                            {
                                "memory_key": memory.resolve(skill.id, field_name),
                                "value": value,
                            },
                            tracker_handle,
                        )
                    )
                continue
            # Mark activate-bag writes so correction can align clear scope to
            # the owning collect. Keep stack step on the live frame.
            with tracker_handle.recording_write(tool=ACTIVATE_WRITE_TOOL, arguments={}):
                write_result = await write_settable_field(
                    tracker_handle,
                    skill.id,
                    field_name,
                    value,
                    self._tool_funcs,
                    self._call_tool_func,
                )
            if write_result.ok:
                results.append(field_outcome(field_name, "set", value, pii=pii))
                any_written = True
            else:
                detail = write_result.error or "write rejected"
                if write_result.memory_validation_failed:
                    detail = f"memory validation tool failed: {detail}"
                results.append(field_outcome(field_name, "not_set", detail))
        if any_written and run_triggers:
            self._trigger_evaluator.evaluate_when_triggers(
                skill.id,
                target_id,
                tracker_handle,
                memory_values_before=memory_values_before,
            )
        if not results:
            return None
        return "; ".join(results)

    def evaluate_when_triggers_for_run(
        self, skill: Skill, tracker_handle: TrackerHandle
    ) -> None:
        """Fire every ``when:`` that matches and has not fired on this frame.

        A promoted skill defers this until its held values are written, so
        facts the resolver stored and the held values are judged together.
        """
        self._trigger_evaluator.evaluate_when_triggers(
            skill.id, skill.id, tracker_handle
        )


def _is_unstated_default(
    field: Any,
    stored_value: Any,
    *,
    start: FieldStart,
    slot_name: str,
    stated_slots: Mapping[str, Any],
    skill_id: str,
    frames: Any,
) -> bool:
    """Return whether *stored_value* is the schema default nobody stated.

    A fresh run has just reset, so a default there was never stated. On a
    resume, a reset writes the default before the skill's frame exists, so
    that stamp does not count: the default is stated only when a frame of
    this skill that is still on the stack produced it.
    """
    if field is None or stored_value != field.initial_value:
        return False
    if start is FieldStart.FRESH:
        return True
    return not _default_was_stated(stated_slots.get(slot_name), skill_id, frames)


def _default_was_stated(provenance: Any, skill_id: str, frames: Any) -> bool:
    """Return whether *provenance* is a write this skill's live frame made."""
    frame_id = getattr(provenance, "frame_id", None)
    if provenance is None or not frame_id or provenance.skill_id != skill_id:
        return False
    return any(getattr(frame, "frame_id", None) == frame_id for frame in frames)


def _memory_entry_or_none(memory: Any, skill_id: str, field_name: str) -> Any:
    """Return a memory entry, or ``None`` when the entry is undeclared."""
    try:
        return memory.get(skill_id, field_name)
    except ValueError:
        return None
