"""Decide which ``ask_before_filling`` memory items are still unanswered.

The skill executor activates skills and delivers responses. This object owns
the collect-step window, the scan for a confirming write, and the per-turn
cache of memory items that tool gates must treat as unset.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Callable, Optional

from pydantic import BaseModel, ConfigDict

from rasa.dialogue_understanding.stack.frames.mantle_stack_frames import (
    OrderedBlockStackFrame,
)
from rasa.mantle.content.responses import ResponseRegistry
from rasa.mantle.orchestration.turn_result import ResolvedUtterance
from rasa.mantle.skills.cancel_events import authored_block_id_for_frame
from rasa.mantle.skills.catalog import SkillCatalog, ask_before_filling_field_names
from rasa.mantle.skills.skill import OrderedBlock, Skill
from rasa.mantle.skills.skill_utils import (
    StackReplayCache,
    authored_collect_ask_was_delivered,
    collect_step_scan_start,
    find_activation_index,
    find_collect_ask_index,
    post_ask_answer_confirmed,
)
from rasa.mantle.skills.steps import CollectStep
from rasa.mantle.state.tracker_handle import TrackerHandle

if TYPE_CHECKING:
    from rasa.mantle.memory.manager import MemoryManager

from rasa.shared.core.events import BotUttered

ResolveResponseName = Callable[[str, TrackerHandle], ResolvedUtterance]
ActiveCollectStep = Callable[[TrackerHandle], Optional[CollectStep]]


class CollectAskWindow(BaseModel):
    """Activation, step-entry, and ask indices for one collect ask search."""

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    activation_index: Optional[int]
    scan_start: Optional[int]
    ask_index: Optional[int]
    events: list


class AskBeforeFilling:
    """Per-turn view of ``ask_before_filling`` memory items."""

    def __init__(
        self,
        skill_catalog: SkillCatalog,
        response_registry: ResponseRegistry,
        *,
        resolve_response_name: ResolveResponseName,
        active_collect_step: ActiveCollectStep,
    ) -> None:
        self._skill_catalog = skill_catalog
        self._response_registry = response_registry
        self._resolve_response_name = resolve_response_name
        self._active_collect_step = active_collect_step
        self._stack_replay = StackReplayCache()
        # Memory reads call the unconfirmed check many times per turn, and each
        # call scans the tracker. The tracker is append-only, so while its event
        # count and the active collect are unchanged, the last result still holds.
        self._unconfirmed_cache: tuple[tuple[Any, ...], frozenset[str]] | None = None

    def begin_user_turn(self) -> None:
        """Drop the stack replay so this turn cannot reuse an earlier tracker's id."""
        self._stack_replay.clear()

    def authored_ask_was_delivered(
        self,
        step: CollectStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Return whether this activation already delivered *step*'s ask."""
        if step.utterance is None:
            return False
        resolved = self._resolve_response_name(step.utterance, tracker_handle)
        events = list(getattr(tracker_handle.tracker, "events", None) or [])
        skill_id, _ = tracker_handle.memory.resolve_scope(frame)
        return authored_collect_ask_was_delivered(
            events,
            step.utterance,
            resolved.text,
            skill_id=skill_id,
            block_id=self._block_id(frame),
            frame_id=frame.frame_id,
            step_id=step.id,
            replay=self._stack_replay,
            tracker_id=id(tracker_handle.tracker),
        )

    def collect_window(
        self,
        tracker_handle: TrackerHandle,
        frame: OrderedBlockStackFrame,
        *,
        skill_id: str,
        ask_text: Optional[str],
        response_name: Optional[str],
        step_id: Optional[str] = None,
    ) -> CollectAskWindow:
        """Return the activation, step-entry, and ask indices for this collect.

        *step_id* defaults to the active step. ``scan_start`` is ``None`` when
        stack history shows that step was not entered. ``ask_index`` is
        ``None`` when *response_name* and *ask_text* are both unset, or when
        no matching ask sits in the window.
        """
        events = list(getattr(tracker_handle.tracker, "events", None) or [])
        block_id = self._block_id(frame)
        activation_index = find_activation_index(
            events, skill_id=skill_id, block_id=block_id
        )
        scan_start = self.step_scan_start(
            tracker_handle,
            events,
            skill_id=skill_id,
            block_id=block_id,
            frame_id=frame.frame_id,
            step_id=frame.step_id if step_id is None else step_id,
            activation_index=activation_index,
            activation_resolved=True,
        )
        ask_index = None
        if scan_start is not None and (
            response_name is not None or ask_text is not None
        ):
            ask_index = find_collect_ask_index(
                events,
                ask_text,
                start_index=scan_start,
                response_name=response_name,
            )
        return CollectAskWindow(
            activation_index=activation_index,
            scan_start=scan_start,
            ask_index=ask_index,
            events=events,
        )

    def blocked_names(
        self, skill: Skill, tracker_handle: TrackerHandle
    ) -> frozenset[str]:
        """Return ``ask_before_filling`` memory items the model may not write yet.

        A memory item stays blocked until the active step collects it and its
        question has been delivered. A step with no utterance has no authored
        question, so the memory item opens once the model has replied since
        that collect step became active. A collect of the same memory item that
        does not set ``ask_before_filling`` opens it at that step. While the
        skill is not the active frame, every such memory item stays blocked.
        """
        blocked = ask_before_filling_field_names(skill)
        if not blocked:
            return blocked
        frame = tracker_handle.active_frame
        if not isinstance(frame, OrderedBlockStackFrame):
            return blocked
        active_skill_id, _ = tracker_handle.memory.resolve_scope(frame)
        if active_skill_id != skill.id:
            return blocked
        step = self._active_collect_step(tracker_handle)
        if step is None or step.collect not in blocked:
            return blocked
        if self._may_answer(step, frame, tracker_handle):
            return blocked - {step.collect}
        return blocked

    def name_at_active_step(self, tracker_handle: TrackerHandle) -> Optional[str]:
        """Return the active ``ask_before_filling`` memory item, if any.

        An ``ask_before_filling`` collect step is always asked when reached, even
        when its value is already set, so its memory item may overwrite an
        existing value once ``settable_fields_for_turn`` offers it. Returns the
        collect entry name when the active step is such a step, otherwise
        ``None``.
        """
        step = self._active_collect_step(tracker_handle)
        if step is not None and step.ask_before_filling:
            return step.collect
        return None

    def unconfirmed_names(self, tracker_handle: TrackerHandle) -> frozenset[str]:
        """Return unanswered ``ask_before_filling`` memory items in the active block.

        Names are the fully-qualified keys ``current_memory_entries`` uses.
        Every such collect in the active ordered block is checked, not only
        the step the frame is on. A stored value that was not written after
        that memory item's own question is not yet the user's answer, so this
        block's gates and branches treat it as unset. Other blocks of the
        skill, and the skill's prose, see the stored value, including an
        initial value that has not been asked about yet. Collect progression
        and confirm-rephrase still read the raw value via ``memory.get``.
        """
        frame = tracker_handle.active_frame
        if not isinstance(frame, OrderedBlockStackFrame):
            return frozenset()
        memory = tracker_handle.memory
        skill_id, _ = memory.resolve_scope(frame)
        skill = self._skill_catalog.skill_by_id(skill_id)
        if skill is None:
            return frozenset()
        steps = _collects(skill, frame.block_id)
        if not steps:
            return frozenset()
        events = list(getattr(tracker_handle.tracker, "events", None) or [])
        values: list[tuple[str, Any]] = []
        for step in steps:
            entry = memory.get(skill_id, step.collect)
            values.append((step.collect, None if entry is None else entry.value))
        cache_key = (
            id(tracker_handle.tracker),
            len(events),
            frame.frame_id,
            frame.step_id,
            tuple(values),
        )
        cached = self._unconfirmed_cache
        if cached is not None and cached[0] == cache_key:
            return cached[1]
        unconfirmed: set[str] = set()
        for step, (_, value) in zip(steps, values):
            if value is None:
                continue
            try:
                memory_key = memory.resolve(skill_id, step.collect)
            except ValueError:
                continue
            scan_start, events = self._post_ask_write_scan_start(
                tracker_handle, frame, step, skill_id
            )
            confirmed = scan_start is not None and post_ask_answer_confirmed(
                events[scan_start:], memory_key
            )
            if not confirmed:
                unconfirmed.add(memory_key)
        result = frozenset(unconfirmed)
        self._unconfirmed_cache = (cache_key, result)
        return result

    def _may_answer(
        self,
        step: CollectStep,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Return whether the model may write *step*'s memory item now.

        A step that does not set ``ask_before_filling`` is an ordinary collect.
        An authored question accepts the answer only after it has been
        delivered for this step. A step with no utterance is asked by the
        model, so it accepts the answer only after the model has replied
        since this collect step became active.
        """
        if not step.ask_before_filling:
            return True
        if step.utterance is not None:
            return self.authored_ask_was_delivered(step, frame, tracker_handle)
        return self._model_reply_since_collect_step(frame, tracker_handle)

    def _model_reply_since_collect_step(
        self,
        frame: OrderedBlockStackFrame,
        tracker_handle: TrackerHandle,
    ) -> bool:
        """Return whether a ``BotUttered`` follows this collect step becoming active."""
        skill_id, _ = tracker_handle.memory.resolve_scope(frame)
        window = self.collect_window(
            tracker_handle,
            frame,
            skill_id=skill_id,
            ask_text=None,
            response_name=None,
        )
        if window.scan_start is None:
            return False
        return any(
            isinstance(event, BotUttered)
            for event in window.events[window.scan_start :]
        )

    def _post_ask_write_scan_start(
        self,
        tracker_handle: TrackerHandle,
        frame: OrderedBlockStackFrame,
        step: CollectStep,
        skill_id: str,
    ) -> tuple[Optional[int], list]:
        """Return ``(scan_start, events)`` after this collect's ask.

        *scan_start* is the index from which callers look for a confirming
        ``MemorySet``. It is ``None`` when this step was not entered, when an
        authored ask is missing from that step's window, or when a step with
        no utterance has not yet been followed by a ``BotUttered``. The memory
        item stays unconfirmed in those cases.

        Variant selection reads raw memory. It must not call
        ``resolve_response_name`` or ``current_memory_values``, which depend on
        :meth:`unconfirmed_names`.
        """
        if step.utterance is None:
            window = self.collect_window(
                tracker_handle,
                frame,
                skill_id=skill_id,
                ask_text=None,
                response_name=None,
                step_id=step.id,
            )
            if window.scan_start is None:
                return None, window.events
            for index in range(window.scan_start, len(window.events)):
                if isinstance(window.events[index], BotUttered):
                    return index + 1, window.events
            return None, window.events
        raw_values = tracker_handle.memory.condition_values(skill_id)
        definition = self._response_registry.select_variant(step.utterance, raw_values)
        window = self.collect_window(
            tracker_handle,
            frame,
            skill_id=skill_id,
            ask_text=None if definition is None else definition.text,
            response_name=step.utterance,
            step_id=step.id,
        )
        if window.ask_index is None:
            return None, window.events
        return window.ask_index + 1, window.events

    def step_scan_start(
        self,
        tracker_handle: TrackerHandle,
        events_list: list,
        *,
        skill_id: str,
        block_id: Optional[str],
        frame_id: str,
        step_id: str,
        activation_index: Optional[int] = None,
        activation_resolved: bool = False,
    ) -> Optional[int]:
        """Return where this collect step's ask search starts.

        Reuses the stacks already replayed for this tracker log.
        """
        return collect_step_scan_start(
            events_list,
            skill_id=skill_id,
            block_id=block_id,
            frame_id=frame_id,
            step_id=step_id,
            activation_index=activation_index,
            activation_resolved=activation_resolved,
            replay=self._stack_replay,
            tracker_id=id(tracker_handle.tracker),
        )

    def _block_id(self, frame: OrderedBlockStackFrame) -> Optional[str]:
        return authored_block_id_for_frame(self._skill_catalog, frame)


def _collects(skill: Skill, block_id: str) -> list[CollectStep]:
    """Return ``ask_before_filling`` collects in *skill*'s *block_id* block."""
    steps: list[CollectStep] = []
    for block in skill.body:
        if not isinstance(block, OrderedBlock) or block.block_id != block_id:
            continue
        for step in block.steps:
            if isinstance(step, CollectStep) and step.ask_before_filling:
                steps.append(step)
    return steps


def answer_recorded_since_question(
    tracker_handle: TrackerHandle,
    memory: MemoryManager,
    skill_id: str,
    entry_name: str,
    ask_text: str,
    *,
    response_name: Optional[str] = None,
    events_list: Optional[list] = None,
    ask_index: Optional[int] = None,
    ask_scan_start: int = 0,
) -> bool:
    """True when *entry_name*'s slot was written after the most recent ask.

    Used to decide whether an ``ask_before_filling`` collect step may
    advance. ``advance_steps`` runs before the LLM processes the user's
    reply, so at that point the slot may still hold a stale value from an
    earlier step or an ``initial_value``. Advancing on that would treat the
    pre-existing value as the answer and drop a contradicting reply the LLM
    has not yet recorded. This confirms the answer to *this* ask was
    actually written (a memory write for the field after the ask utterance
    in *this* activation — see :func:`find_activation_index`).

    Any post-ask memory write for the field counts — provenance is not
    checked. In normal operation ``set_memory`` is expected to be the writer
    after the user replies; deterministic writes (``SetMemoryStep``, tools)
    between the ask and ``set_memory`` could advance the step before the
    LLM records a contradicting reply.

    The ask utterance matches verbatim *ask_text* or, when *response_name*
    is set, ``BotUttered.metadata[utter_action]`` (rephrased delivery).

    When *events_list* is omitted, tracker history is materialized. When
    *ask_index* is omitted, the most recent matching ``BotUttered`` is
    searched in *events_list* from *ask_scan_start* (``0`` when
    *events_list* was omitted), using the same rules as
    :func:`find_collect_ask_index`. Callers that scope the search
    (activation-scoped collect steps in
    :meth:`CollectStepHandler.handle_collect`) should pass *ask_scan_start*
    together with a precomputed *ask_index* when available.

    Trackers without an event history (some test fakes) report ``False``.
    """
    try:
        slot_name = memory.resolve(skill_id, entry_name)
    except ValueError:
        return False

    if events_list is None:
        events = getattr(tracker_handle.tracker, "events", None)
        if not events:
            return False
        events_list = list(events)
    if ask_index is None:
        ask_index = find_collect_ask_index(
            events_list,
            ask_text,
            start_index=ask_scan_start,
            response_name=response_name,
        )
    if ask_index is None:
        return False

    return post_ask_answer_confirmed(events_list[ask_index + 1 :], slot_name)
