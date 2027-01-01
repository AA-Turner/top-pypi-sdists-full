"""Correction executor: dispatch + replay drivers for cross-phase corrections.

Owns the *apply + replay* half of the mechanism (the discovery half lives in
:mod:`.discovery`, and putting a cleared same-value back lives in
:mod:`.restore`). Extracted from ``SkillExecutor`` so all correction logic
lives together; it depends on a few executor collaborators (the tool registry, a
tool-invoke callable, and the active-collect-step resolver), injected at
construction to avoid a back-reference to ``SkillExecutor``.
"""

from __future__ import annotations

from typing import (
    TYPE_CHECKING,
    Any,
    Awaitable,
    Callable,
    Dict,
    List,
    Mapping,
    Optional,
    Protocol,
    Sequence,
    Tuple,
)

import structlog

from rasa.agents.schemas.agent_tool_schema import AgentToolSchema
from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
    SkillStackFrame,
)
from rasa.mantle.memory.coercion import (
    fit_to_field_type,
    is_non_finite_float,
    value_as_stored,
)
from rasa.mantle.memory.correctable import CorrectableMemoryItem
from rasa.mantle.memory.manager import (
    PENDING_TOOL_CONFIRMATION_ENTRY,
    SYSTEM_NAMESPACE,
)
from rasa.mantle.memory.validation_tools import is_memory_validation_tool
from rasa.mantle.orchestration.settable_write import write_settable_field
from rasa.mantle.orchestration.tool_calls.builtin.correction.coercion import (
    coerce_to_field_type,
    reinvoke_arguments,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.discovery import (
    find_correctable_fields,
    is_autonomous_skill,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.replay import (
    build_rewound_stack,
    independent_collects_to_keep,
    memory_items_to_clear_for_correction_rewind,
    reconstruct_stack_for_reentry,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.restore import (
    current_memory_value,
)
from rasa.mantle.orchestration.tool_calls.builtin.correction.restore import (
    restore_reaffirmed_field as _restore_reaffirmed_field,
)
from rasa.mantle.prompts.memory_lines import tool_result_value
from rasa.mantle.skills.skill_utils import CORRECTION_REWIND_METADATA_KEY
from rasa.mantle.skills.stack_frame_helpers import (
    catalog_step_id,
    target_id_for_frame,
)
from rasa.mantle.state.provenance import (
    WriteProvenance,
    latest_provenance_for_slot,
    provenance_for_slot_by_frame,
)
from rasa.mantle.state.repair_metadata import CorrectionMetadata
from rasa.shared.core.events import (
    DialogueStackUpdated,
    Event,
    MemoryCleared,
    create_memory_write_event,
    is_memory_write_event,
)

if TYPE_CHECKING:
    from rasa.dialogue_understanding.stack.frames.dialogue_stack_frame import (
        DialogueStackFrame,
    )
    from rasa.mantle.skills.catalog import SkillCatalog
    from rasa.mantle.skills.steps import CollectStep
    from rasa.mantle.state.tracker_handle import TrackerHandle
    from rasa.mantle.tools.mcp_runtime import MCPRuntime

structlogger = structlog.get_logger()

# Armed yes/no payload. The rewind clear must leave it in place: dropping it is
# decided afterwards, once the executor knows which frames were rewound.
_PENDING_CONFIRMATION_MEMORY_KEY = (
    f"{SYSTEM_NAMESPACE}.{PENDING_TOOL_CONFIRMATION_ENTRY}"
)


def _schema_lists_entry(schema: AgentToolSchema, entry_name: str) -> bool:
    """Return whether *schema* declares *entry_name* as a parameter."""
    properties = schema.parameters.get("properties") or {}
    return isinstance(properties, dict) and entry_name in properties


def _rewind_skill_ids(stack: Any, frame_ids: set[str]) -> list[str]:
    """Return the skills of *frame_ids* on *stack*, in stack order."""
    skill_ids: list[str] = []
    for frame in getattr(stack, "frames", ()):
        if getattr(frame, "frame_id", None) not in frame_ids:
            continue
        skill_id = getattr(frame, "skill_id", None)
        if isinstance(skill_id, str) and skill_id not in skill_ids:
            skill_ids.append(skill_id)
    return skill_ids


def _mark_correction_rewind(events: List[Event], skill_ids: list[str]) -> None:
    """Stamp stack updates so later ask scans ignore the pre-rewind question.

    The stamp lists the skills whose frames were repositioned. A paused
    skill that was not rewound keeps the ask it already delivered. The
    active step after a rewind is the corrected field, not the later
    ``ask_before_filling`` collect, so a re-ask flag on the live step would
    miss it.
    """
    if not skill_ids:
        return
    for event in events:
        if not isinstance(event, DialogueStackUpdated):
            continue
        metadata = dict(event.metadata or {})
        metadata[CORRECTION_REWIND_METADATA_KEY] = list(skill_ids)
        event.metadata = metadata


def _memory_preserved_on_rewind(
    memory_key: str, written_by_apply: set[str]
) -> set[str]:
    """Return memory keys a correction replay must not clear.

    The corrected value and the apply step's fresh writes stay. The armed
    confirmation stays too, so the dispatcher can read it after the replay
    and decide whether the correction invalidated it.
    """
    return {memory_key, _PENDING_CONFIRMATION_MEMORY_KEY} | written_by_apply


# Signature of the executor's registered-tool invoker
# (``SkillExecutor.call_tool_func``).
CallToolFunc = Callable[
    [
        Optional[Callable[..., Any]],
        str,
        Dict[str, Any],
        "TrackerHandle",
        Optional[str],
    ],
    Awaitable[str],
]
# Signature of the active-collect-step resolver
# (``SkillExecutor.active_collect_step``).
ActiveCollectStep = Callable[["TrackerHandle"], Optional["CollectStep"]]
# Signatures of the settable-field resolvers on ``SkillExecutor``
# (``settable_fields_for_turn`` and ``_settable_fields_for_scope``).
SettableFieldsForTurn = Callable[
    ["TrackerHandle"], Tuple[List[str], Dict[str, Optional[str]]]
]


class SettableFieldsForScope(Protocol):
    """``SkillExecutor._settable_fields_for_scope`` as injected here."""

    def __call__(
        self,
        tracker_handle: "TrackerHandle",
        skill_id: str,
        target_id: str,
        *,
        overwrite_ok_field: Optional[str],
        blocked: Optional[frozenset[str]] = None,
    ) -> Tuple[List[str], Dict[str, Optional[str]]]:
        """Return settable entry names and descriptions for one skill scope."""


def _button_key_written_this_turn() -> Optional[str]:
    """Return the memory key a ``set:`` tap stored on this turn, if any.

    The key lives on the incoming turn, not on the write event, so discovery
    cannot see it from the tracker alone. Outside a turn there is nothing to
    exclude.
    """
    try:
        # Local import: turn context pulls the prompt stack, which imports this
        # package while it is still loading.
        from rasa.mantle.turn_context import current_turn_context

        key = current_turn_context().turn.set_memory_button_written_key
    except LookupError:
        return None
    return key or None


def _correction_trigger_ids(
    frame: SkillStackFrame | OrderedBlockStackFrame,
) -> Tuple[str, str]:
    """Return activation unit id and catalog step id for correction metadata."""
    return target_id_for_frame(frame), catalog_step_id(frame)


class CorrectionExecutor:
    """Applies one ``set_memory`` revision and drives the post-correction replay.

    The revision step of a ``set_memory`` call lives here too: matching the
    argument to an earlier value, rewinding, and putting back same-value memory
    items the rewind cleared. The caller writes the remaining unset memory items.
    """

    def __init__(
        self,
        skill_catalog: "SkillCatalog",
        tool_funcs: Mapping[str, Mapping[str, Callable[..., Any]]],
        call_tool_func: CallToolFunc,
        active_collect_step: ActiveCollectStep,
        settable_fields_for_turn: SettableFieldsForTurn,
        settable_fields_for_scope: SettableFieldsForScope,
        mcp_runtime: Optional["MCPRuntime"] = None,
    ) -> None:
        """Store the catalog, tool functions, and lookups a revision replays with."""
        self._skill_catalog = skill_catalog
        self._tool_funcs = tool_funcs
        self._call_tool_func = call_tool_func
        self._active_collect_step = active_collect_step
        self._settable_fields_for_turn = settable_fields_for_turn
        self._settable_fields_for_scope = settable_fields_for_scope
        self._mcp_runtime = mcp_runtime

    def find_correctable_memory_items(
        self, tracker_handle: "TrackerHandle"
    ) -> List[CorrectableMemoryItem]:
        """Return the memory items eligible for cross-phase correction this turn.

        Binds ``find_correctable_fields`` to this executor's catalog and the
        active collect step, so the
        orchestrator can list the same earlier values on ``set_memory`` that
        dispatch will accept as a revision.
        """
        return find_correctable_fields(
            tracker_handle,
            self._skill_catalog,
            active_collect_step=self._active_collect_step(tracker_handle),
            excluded_memory_key=_button_key_written_this_turn(),
        )

    async def dispatch(
        self,
        tool_args: Dict[str, Any],
        tracker_handle: "TrackerHandle",
        *,
        correctable_memory_items: Optional[Sequence[CorrectableMemoryItem]] = None,
    ) -> str:
        """Apply the revision a ``{"memory_key", "value"}`` pair names.

        Looks up *memory_key* among the correctable items, then applies the
        revision through :meth:`revise`. ``set_memory`` calls :meth:`revise`
        directly with the item it already matched.

        * Validates that *memory_key* is currently correctable (else surfaces why).
        * Coerces the new value to the field's declared type.
        * If a builder tool produced the value and its schema lists the field,
          **re-invokes that producer** with the changed argument so the tool's
          own validation runs — a rejecting producer leaves the old value in
          place (validate-before-write) and its error is surfaced to the LLM.
        * If that schema does not list the field, or nothing produced the
          value, writes the corrected value directly. The producing tool is
          not called.
        * Replay rewinds to the corrected step. The next advance runs the
          steps up to a waiting execute step and asks that confirmation again.
        * A waiting confirmation on a rewound frame, or one whose arguments
          include the corrected field, is dropped. The result tells the model
          to call a dropped tool again when the walk will not ask it.

        After a successful apply, this method replays from the corrected value:
        it either rewinds the active skill or re-enters a finished sub-skill,
        clears downstream values, and records where the turn should resume.

        A producer that rejects the new value returns before replay.
        """
        memory_key = str(tool_args.get("memory_key", ""))
        new_value = tool_args["value"]

        correctable = list(
            correctable_memory_items
            if correctable_memory_items is not None
            else self.find_correctable_memory_items(tracker_handle)
        )
        target = next(
            (item for item in correctable if item.memory_key == memory_key), None
        )
        if target is None:
            correctable_names = (
                ", ".join(item.memory_key for item in correctable) or "none"
            )
            structlogger.warning(
                "mantle.skill_executor.dispatch.correct.not_correctable",
                memory_key=memory_key,
            )
            return (
                f"Cannot correct '{memory_key}': it is not a correctable memory item "
                f"right now. You cannot set that value directly. "
                f"Correctable memory items: {correctable_names}."
            )

        return await self.revise(target, new_value, tracker_handle)

    async def revise(
        self,
        target: CorrectableMemoryItem,
        new_value: Any,
        tracker_handle: "TrackerHandle",
    ) -> str:
        """Apply one revision to *target* and replay from it.

        Returns the outcome text for the model. The rules are those on
        :meth:`dispatch`.
        """
        memory_key = target.memory_key
        structlogger.debug(
            "mantle.skill_executor.dispatch.correct.target",
            field=target.memory_key,
            requires_reentry=target.requires_reentry,
            frame_id=target.frame_id,
            step_id=target.step_id,
        )

        coerced_value = coerce_to_field_type(new_value, target.field)
        if coerced_value is None:
            return f"not set: '{target.entry_name}' requires a non-null value"
        if target.field.type == "float" and is_non_finite_float(coerced_value):
            return f"Cannot correct '{memory_key}': value must be a finite number."

        # A correction that matches the stored value is a no-op — e.g. the user
        # says "actually Sapphire" when the card is already Sapphire, or the LLM
        # picks the current value by mistake. Skip both apply and replay (nothing
        # to rewind) and tell the LLM the value already stands.
        previous_value = current_memory_value(target, tracker_handle)
        proposed_value = value_as_stored(coerced_value, target.field)
        if previous_value == proposed_value:
            structlogger.debug(
                "mantle.skill_executor.dispatch.correct.noop",
                field=target.memory_key,
            )
            shown = tool_result_value(proposed_value, pii=target.field.pii)
            return (
                f"'{target.entry_name}' is already set to {shown}; "
                "no correction needed."
            )

        # Anchor the rewind at where the original value was produced — captured
        # before applying so the re-invoke's own (later) write does not move it.
        # For a cross-skill re-entry the value was produced by the (now completed)
        # sub-skill frame; a still-live ancestor may have re-stamped the same slot
        # later, so anchor on and re-invoke the sub-skill's *own* original write
        # rather than the latest one (which would place the anchor too late and
        # pick the wrong producer).
        original = None
        if target.requires_reentry:
            original = provenance_for_slot_by_frame(
                tracker_handle.tracker.events, target.memory_key, target.frame_id
            )
        if original is None:
            original = latest_provenance_for_slot(
                tracker_handle.tracker.events, target.memory_key
            )
        anchor_position = original.position if original is not None else None

        # Boundary into the event log so we can tell which slots the apply step
        # (re-invoking the producer) just wrote — those must survive the
        # post-rewind clearing even though they land after the anchor.
        apply_boundary = len(tracker_handle.tracker.events)
        # Stamp correction metadata from the active frame when present.
        # ``recording_correction`` only tags if the apply actually changed memory.
        trigger_frame = tracker_handle.active_frame
        if trigger_frame is not None:
            target_id, step_id = _correction_trigger_ids(trigger_frame)
            correction = CorrectionMetadata(
                target_id=target_id,
                step_id=step_id,
                skill_id=trigger_frame.skill_id,
            )
            with tracker_handle.recording_correction(
                memory_key=target.memory_key, correction=correction
            ):
                result = await self._apply_correction(
                    target, coerced_value, original, tracker_handle
                )
        else:
            result = await self._apply_correction(
                target, coerced_value, original, tracker_handle
            )

        # Drive replay only when the apply actually changed the stored value.
        # A producer that rejected the new value (validate-before-write) leaves
        # the old state unchanged, so there is nothing to rewind — surface its
        # error untouched. Compare against the *previous* value rather than the
        # requested one so a producer that normalizes the input (e.g. casing or
        # whitespace) still counts as a change and triggers replay.
        if current_memory_value(target, tracker_handle) == previous_value:
            return result

        # Where the target was when the user made the correction. The re-walk must
        # return here before the "correction in progress" prompt notice clears
        # (the producer re-invoke above never changes the stack, so the active
        # frame still reflects the correction point).
        resume_point = (
            (trigger_frame.frame_id, _correction_trigger_ids(trigger_frame)[1])
            if trigger_frame is not None
            else None
        )

        # Slots the apply step (re-invoking the producer) just wrote — they land
        # after the anchor but are the corrected producer's fresh output (e.g.
        # a re-derived summary/confirmation), so they must survive the post-rewind
        # clearing on *both* replay paths, not only re-entry.
        written_by_apply = {
            event.key
            for event in list(tracker_handle.tracker.events)[apply_boundary:]
            if is_memory_write_event(event)
        }

        if target.requires_reentry:
            rewound_frame_ids = self._replay_reentry(
                target,
                anchor_position,
                written_by_apply,
                tracker_handle,
                resume_point,
                original=original,
            )
        else:
            rewound_frame_ids = self._replay_after_correction(
                target,
                anchor_position,
                written_by_apply,
                tracker_handle,
                resume_point,
                original=original,
            )
        reask_tool = self._drop_stale_confirmation(
            tracker_handle,
            skill_id=target.skill_id,
            rewound_frame_ids=rewound_frame_ids,
        )
        if reask_tool is None:
            return result
        return (
            f"{result} The confirmation for {reask_tool} was dropped. "
            f"Call {reask_tool} again so the user can confirm the corrected value."
        )

    @staticmethod
    def _drop_stale_confirmation(
        tracker_handle: "TrackerHandle",
        *,
        skill_id: str,
        rewound_frame_ids: set[str],
    ) -> Optional[str]:
        """Drop a waiting confirmation the correction has invalidated.

        A confirmation is stale when its frame was rewound, because the
        re-walk re-evaluates its gate, or when a revision on the pausing skill
        may change what the tool would run (an argument, or memory the tool
        reads via ``context.memory`` under another name). A revision on another
        skill leaves the pause alone.

        An execute-step pause on a rewound frame is asked again by the walk
        when it reaches that step, so nothing is returned for it. Any other
        dropped call is not re-armed by the walk. When the pause is dropped
        because this skill revised a field, the tool name is returned so the
        model calls it again with the corrected state.

        Returns:
            The tool the model must call again, or ``None``.
        """
        pending = tracker_handle.pending_tool_confirmation
        if pending is None:
            return None
        on_rewound_frame = (
            pending.frame_id is not None and pending.frame_id in rewound_frame_ids
        )
        same_skill_revision = pending.skill_id == skill_id
        if not on_rewound_frame and not same_skill_revision:
            return None
        tracker_handle.clear_pending_tool_confirmation()
        structlogger.debug(
            "mantle.skill_executor.dispatch.correct.confirmation_dropped",
            tool_name=pending.tool_name,
            rewound=on_rewound_frame,
            same_skill=same_skill_revision,
        )
        if on_rewound_frame and pending.execute_step_id is not None:
            return None
        return pending.tool_name if same_skill_revision else None

    def _corrected_reply(
        self, target: CorrectableMemoryItem, tracker_handle: "TrackerHandle"
    ) -> str:
        """Name the value now in memory, which a validation tool may have rewritten."""
        stored = current_memory_value(target, tracker_handle)
        shown = tool_result_value(stored, pii=target.field.pii)
        return f"Corrected {target.entry_name} to {shown}."

    async def _apply_correction(
        self,
        target: CorrectableMemoryItem,
        coerced_value: Any,
        provenance: Optional[WriteProvenance],
        tracker_handle: "TrackerHandle",
    ) -> str:
        """Apply the corrected value: re-invoke the producer, else set directly.

        If a builder tool wrote the value and its schema lists that field,
        re-invokes the tool with the changed argument so its own checks run (a
        rejecting tool keeps the old value). A tool whose schema does not list
        the field did not take the value as an input, so the correction is
        stored directly and that tool is not called. A missing schema refuses
        the correction rather than storing it unvalidated. Values not produced
        by a tool (collect-owned) are written through the schema-scoped memory
        path. Returns the LLM-facing result string.
        """
        if provenance is not None and provenance.produced_by_tool:
            # Memory validation tools stamp provenance when they rewrite the field
            # (e.g. canonicalising a label). They only accept ``context`` — never
            # re-invoke them with the corrected value as a kwarg. Apply via the
            # settable-write path so the value is written and the tool re-runs
            # with empty args, as on the original ``set_memory`` write.
            if is_memory_validation_tool(provenance.tool):
                write_result = await write_settable_field(
                    tracker_handle,
                    target.skill_id,
                    target.entry_name,
                    coerced_value,
                    self._tool_funcs,
                    self._call_tool_func,
                )
                if write_result.ok:
                    return self._corrected_reply(target, tracker_handle)
                reason = write_result.error or "write rejected"
                return f"Could not correct '{target.memory_key}': {reason}"

            producer = self._tool_funcs.get(target.skill_id, {}).get(provenance.tool)
            schema = self._producer_schema(target.skill_id, provenance.tool, producer)
            if schema is None:
                # The value was produced by a builder tool, but that tool is not
                # registered for this skill (inconsistent model state). Writing
                # the value directly would bypass the tool's checks and could
                # persist a value it would have rejected.
                structlogger.warning(
                    "mantle.skill_executor.dispatch.correct.producer_missing",
                    field=target.memory_key,
                    producer=provenance.tool,
                    skill_id=target.skill_id,
                )
                return (
                    f"Cannot correct '{target.memory_key}': the tool that "
                    f"produced it ({provenance.tool}) is unavailable, so the "
                    "change can't be validated."
                )
            if not _schema_lists_entry(schema, target.entry_name):
                return await self._store_corrected_value(
                    target, coerced_value, tracker_handle
                )

            new_args = reinvoke_arguments(
                provenance.arguments, target.entry_name, coerced_value
            )
            structlogger.debug(
                "mantle.skill_executor.dispatch.correct.reinvoke",
                field=target.memory_key,
                producer=provenance.tool,
            )
            return await self._call_tool_func(
                producer,
                provenance.tool,
                new_args,
                tracker_handle,
                target.skill_id,
            )

        return await self._store_corrected_value(target, coerced_value, tracker_handle)

    async def _store_corrected_value(
        self,
        target: CorrectableMemoryItem,
        coerced_value: Any,
        tracker_handle: "TrackerHandle",
    ) -> str:
        """Write a corrected value through the schema-scoped memory path.

        Runs an optional memory validation tool after the write. A rejecting
        tool rolls the write back; the returned string is what the model sees.
        A value that does not fit the field's type is refused before the write.
        """
        value, reason = fit_to_field_type(coerced_value, target.field)
        if reason is not None:
            structlogger.warning(
                "mantle.skill_executor.dispatch.correct.value_rejected",
                field=target.memory_key,
            )
            return f"Cannot correct '{target.memory_key}': value {reason}."
        write_result = await write_settable_field(
            tracker_handle,
            target.skill_id,
            target.entry_name,
            value,
            self._tool_funcs,
            self._call_tool_func,
        )
        if write_result.ok:
            return self._corrected_reply(target, tracker_handle)

        reason = write_result.error or "write rejected"
        if write_result.memory_validation_failed:
            structlogger.warning(
                "mantle.skill_executor.dispatch.correct.memory_validation_failed",
                field=target.memory_key,
                reason=reason,
            )
            return (
                f"Correction rejected: memory validation tool failed for "
                f"{target.entry_name}: {reason}"
            )

        structlogger.warning(
            "mantle.skill_executor.dispatch.correct.denied",
            field=target.memory_key,
            reason=reason,
        )
        return reason

    async def restore_reaffirmed_field(
        self,
        item: CorrectableMemoryItem,
        reaffirmed_value: Any,
        tracker_handle: "TrackerHandle",
    ) -> tuple[str, bool]:
        """Put back a same-value memory item a post-revision rewind cleared.

        Tool-produced values are re-derived by re-invoking the original producer
        with arguments refreshed from memory. A producer that requires
        confirmation is not run: the item stays unset and the result tells the
        model to call that tool again. Collect-owned and direct writes use the
        normal settable write path with *reaffirmed_value*. The model may
        repeat a bool as text (``"yes"``); the value stored is the coerced one,
        so a bool slot stays a bool.
        """
        return await _restore_reaffirmed_field(
            item,
            reaffirmed_value,
            tracker_handle,
            skill_catalog=self._skill_catalog,
            tool_funcs=self._tool_funcs,
            call_tool_func=self._call_tool_func,
            mcp_runtime=self._mcp_runtime,
        )

    def _producer_schema(
        self,
        skill_id: str,
        tool_name: str,
        tool_func: Optional[Callable[..., Any]],
    ) -> Optional[AgentToolSchema]:
        """Return the producer schema, or ``None`` when the tool is unknown."""
        # Local import: custom_tool_schemas reaches this module through correction's
        # package init, so a module-level import is circular.
        from rasa.mantle.llm.custom_tool_schemas import resolve_builder_tool_schema

        return resolve_builder_tool_schema(
            skill_id=skill_id,
            tool_name=tool_name,
            tool_func=tool_func,
            mcp_runtime=self._mcp_runtime,
        )

    def clear_note_if_caught_up(
        self, tracker_handle: "TrackerHandle", frame: "DialogueStackFrame"
    ) -> None:
        """Drop the post-correction re-walk notice once the target catches up.

        A correction records the step the user was on when they revised a value
        (:meth:`TrackerHandle.set_correction_resume_point`). The prompt notice
        that warns the LLM about cleared memory stays until the re-walk returns
        to that step — or until the owning frame completes and leaves the stack,
        since a corrected value can reroute the target so the exact step is never
        revisited. Called at the top of every ``advance_steps`` iteration so the
        marker clears the moment the target reaches the trigger step again.
        """
        resume = tracker_handle.correction_resume_point
        if resume is None:
            return
        resume_frame_id = resume.get("frame_id")
        resume_step_id = resume.get("step_id")
        if resume_frame_id is None or resume_step_id is None:
            # Malformed / legacy resume marker (corrupted tracker, manual edit).
            # Clear it rather than raising a KeyError on the advance_steps hot path.
            tracker_handle.clear_correction_resume_point()
            return
        current_step = getattr(frame, "step_id", None)
        reached = frame.frame_id == resume_frame_id and (
            current_step == resume_step_id if current_step is not None else True
        )
        frame_gone = resume_frame_id not in self._stack_path_frame_ids(tracker_handle)
        if reached or frame_gone:
            tracker_handle.clear_correction_resume_point()

    @staticmethod
    def _stack_path_frame_ids(tracker_handle: "TrackerHandle") -> set[str]:
        """Return the frame ids of the skill and block frames on the stack."""
        return {frame.frame_id for frame in tracker_handle.skill_and_block_frames()}

    def _replay_after_correction(
        self,
        target: CorrectableMemoryItem,
        anchor_position: Optional[int],
        written_by_apply: set[str],
        tracker_handle: "TrackerHandle",
        resume_point: Optional[Tuple[str, str]] = None,
        *,
        original: Optional[WriteProvenance] = None,
    ) -> set[str]:
        """Rewind + clear-after-rewind so the corrected target re-walks forward.

        Guided/hybrid only: reposition the owning frame to the corrected step
        and clear the stale derived state that frame produced after the rewind
        anchor. The next ``advance_steps`` re-walks from there: cleared collects
        are asked again, steps before a confirmation run again, and that
        confirmation is asked when the walk reaches it. Autonomous frames are
        handed back to the LLM unchanged (the value is already applied); the LLM
        re-derives the remaining state conversationally.

        *written_by_apply* are the slots the producer re-invoke just wrote (the
        corrected value plus any side effects it recomputes, e.g. a shipping
        summary or confirmation flag). They land after the anchor but are the
        fresh, corrected output, so they are preserved rather than cleared —
        mirroring the re-entry path.

        Returns:
            The ids of the frames that were rewound, empty when nothing was.
        """
        if target.frame_id not in self._stack_path_frame_ids(tracker_handle):
            return set()
        resolved_target = self._skill_catalog.resolve_activation_target(
            target.target_id
        )
        if resolved_target is None or is_autonomous_skill(
            resolved_target, self._skill_catalog
        ):
            return set()

        keep_memory = _memory_preserved_on_rewind(
            target.memory_key, written_by_apply
        ) | independent_collects_to_keep(
            tracker_handle,
            self._skill_catalog,
            target,
            anchor_position=anchor_position,
        )
        events: List[Event] = [
            create_memory_write_event(memory_key)
            for memory_key in memory_items_to_clear_for_correction_rewind(
                tracker_handle,
                target,
                {target.frame_id},
                keep_memory,
                anchor_position=anchor_position,
                original=original,
                steps=resolved_target.steps,
            )
        ]

        new_stack = build_rewound_stack(tracker_handle, target.frame_id, target.step_id)
        if new_stack is not None:
            events.extend(tracker_handle.create_stack_update_events(new_stack))

        if events:
            _mark_correction_rewind(
                events,
                _rewind_skill_ids(new_stack, {target.frame_id}) or [target.skill_id],
            )
            structlogger.debug(
                "mantle.skill_executor.dispatch.correct.rewind",
                frame_id=target.frame_id,
                step_id=target.step_id,
                event_count=len(events),
            )
            tracker_handle.apply_events(events)
            if resume_point is not None and any(
                is_memory_write_event(event) for event in events
            ):
                tracker_handle.set_correction_resume_point(*resume_point)
        return {target.frame_id} if new_stack is not None else set()

    def _replay_reentry(
        self,
        target: CorrectableMemoryItem,
        anchor_position: Optional[int],
        written_by_apply: set[str],
        tracker_handle: "TrackerHandle",
        resume_point: Optional[Tuple[str, str]] = None,
        *,
        original: Optional[WriteProvenance] = None,
    ) -> set[str]:
        """Re-enter a completed sub-skill so the corrected value drives again.

        Cross-skill path: reconstruct the stack from history so the popped
        sub-skill frame is live again at its owning collect step (and its
        ancestor is rewound to the call-return step), then clear the now-stale
        downstream state produced by the rewound chain after the correction
        anchor. The next ``advance_steps`` re-walks — the re-asked collect
        skips because the value is already corrected, the sub-skill completes,
        and the ancestor runs its steps again, recomputes eligibility / derived
        state for the new value, and asks a waiting confirmation again.

        *written_by_apply* are the slots the producer re-invoke just wrote; they
        are preserved even though they land after the anchor.

        Returns:
            The ids of the frames in the rewound chain, empty when no history
            allows the sub-skill to be re-entered.
        """
        new_stack = reconstruct_stack_for_reentry(
            tracker_handle, target.frame_id, target.step_id
        )
        if new_stack is None:
            return set()

        # The rewound chain is every frame in the reconstructed stack: the
        # re-entered sub-skill plus the ancestor(s) repositioned to their
        # call-return step. State they produced after the anchor is stale.
        chain = {
            frame.frame_id
            for frame in new_stack.frames
            if getattr(frame, "frame_id", None) is not None
        }

        keep_memory = _memory_preserved_on_rewind(
            target.memory_key, written_by_apply
        ) | independent_collects_to_keep(
            tracker_handle,
            self._skill_catalog,
            target,
            anchor_position=anchor_position,
        )
        resolved = self._skill_catalog.resolve_activation_target(target.target_id)
        events: List[Event] = [
            create_memory_write_event(memory_key)
            for memory_key in memory_items_to_clear_for_correction_rewind(
                tracker_handle,
                target,
                chain,
                keep_memory,
                anchor_position=anchor_position,
                original=original,
                steps=resolved.steps if resolved is not None else (),
            )
        ]

        events.extend(tracker_handle.create_stack_update_events(new_stack))

        if events:
            _mark_correction_rewind(events, _rewind_skill_ids(new_stack, chain))
            structlogger.debug(
                "mantle.skill_executor.dispatch.correct.reentry",
                frame_id=target.frame_id,
                step_id=target.step_id,
                chain=sorted(chain),
                cleared=[
                    event.key for event in events if isinstance(event, MemoryCleared)
                ],
                event_count=len(events),
            )
            tracker_handle.apply_events(events)
            if resume_point is not None and any(
                is_memory_write_event(event) for event in events
            ):
                tracker_handle.set_correction_resume_point(*resume_point)
        return chain
