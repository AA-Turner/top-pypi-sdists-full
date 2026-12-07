"""Workflow adapter for commands delivered while one Harness Turn is active."""

from collections.abc import Awaitable, Callable, Sequence
from collections.abc import Set as AbstractSet
from dataclasses import dataclass

from ...session.active_turn import (
    ActiveTurnCommandAdmission,
    ActiveTurnCommandCandidate,
    ActiveTurnCommandSource,
)
from ...session.commands import SessionCommandRejected
from .conditions import TemporalWorkflowConditionWaiter, WorkflowConditionWaiter


@dataclass(frozen=True, slots=True)
class WorkflowActiveTurnCommandBindings:
    """Product-owned event observation, mapping, and decision effects."""

    list_pending_events: Callable[[], Sequence[object]]
    event_to_command: Callable[[object, str | None], Awaitable[ActiveTurnCommandCandidate | None]]
    acknowledge_accepted_event: Callable[[object], Awaitable[None]]
    resolve_rejected_event: Callable[[object, SessionCommandRejected], Awaitable[None]]
    resolve_unmapped_event: Callable[[object], Awaitable[None]]


@dataclass(frozen=True, slots=True)
class _MappedWorkflowEvent:
    event: object
    candidate: ActiveTurnCommandCandidate | None


class WorkflowActiveTurnCommandSource(ActiveTurnCommandSource):
    """Observe ordered Workflow events without consuming them before acceptance."""

    def __init__(
        self,
        *,
        turn_id: str | None,
        bindings: WorkflowActiveTurnCommandBindings,
        condition_waiter: WorkflowConditionWaiter | None = None,
    ) -> None:
        self._turn_id = turn_id
        self._bindings = bindings
        self._condition_waiter = condition_waiter or TemporalWorkflowConditionWaiter()
        self._pending_events: dict[str, object] = {}
        self._mapped_events: dict[int, _MappedWorkflowEvent] = {}
        self._resolved_source_ids: set[str] = set()

    async def command_snapshot(self) -> Sequence[ActiveTurnCommandCandidate]:
        candidates: list[ActiveTurnCommandCandidate] = []
        for event in self._bindings.list_pending_events():
            candidate = await self._event_to_command(event)
            if candidate is None:
                continue
            self._pending_events[candidate.source_id] = event
            candidates.append(candidate)
        return candidates

    async def resolve_unmapped_events(self) -> None:
        """Resolve events that cannot target a Turn in this source context."""

        for event in self._bindings.list_pending_events():
            if await self._event_to_command(event) is not None:
                continue
            await self._bindings.resolve_unmapped_event(event)

    async def wait_for_command(
        self,
        admission: ActiveTurnCommandAdmission,
        *,
        awaiting_source_ids: AbstractSet[str],
    ) -> ActiveTurnCommandCandidate:
        while True:
            selected = await self._select(admission, awaiting_source_ids)
            if selected is not None:
                event, candidate = selected
                self._pending_events[candidate.source_id] = event
                return candidate
            await self._condition_waiter.wait_for_condition(
                lambda: any(
                    not self._has_mapped_event(event)
                    for event in self._bindings.list_pending_events()
                )
            )

    async def acknowledge(self, candidate: ActiveTurnCommandCandidate) -> None:
        if candidate.source_id in self._resolved_source_ids:
            return
        event = self._pending_events.get(candidate.source_id)
        if event is None:
            raise ValueError(f"Workflow command candidate {candidate.source_id!r} was not observed")
        await self._bindings.acknowledge_accepted_event(event)
        self._pending_events.pop(candidate.source_id, None)
        self._resolved_source_ids.add(candidate.source_id)

    async def reject(
        self,
        candidate: ActiveTurnCommandCandidate,
        result: SessionCommandRejected,
    ) -> None:
        if candidate.source_id in self._resolved_source_ids:
            return
        event = self._pending_events.get(candidate.source_id)
        if event is None:
            raise ValueError(f"Workflow command candidate {candidate.source_id!r} was not observed")
        await self._bindings.resolve_rejected_event(event, result)
        self._pending_events.pop(candidate.source_id, None)
        self._resolved_source_ids.add(candidate.source_id)

    async def _select(
        self,
        admission: ActiveTurnCommandAdmission,
        awaiting_source_ids: AbstractSet[str],
    ) -> tuple[object, ActiveTurnCommandCandidate] | None:
        for candidate in await self.command_snapshot():
            if candidate.source_id in self._resolved_source_ids:
                continue
            if candidate.source_id in awaiting_source_ids:
                continue
            if not admission.accepts(candidate.command):
                continue
            return self._pending_events[candidate.source_id], candidate
        return None

    async def _event_to_command(self, event: object) -> ActiveTurnCommandCandidate | None:
        key = id(event)
        mapped_event = self._mapped_events.get(key)
        if mapped_event is not None and mapped_event.event is event:
            return mapped_event.candidate
        candidate = await self._bindings.event_to_command(event, self._turn_id)
        self._mapped_events[key] = _MappedWorkflowEvent(event=event, candidate=candidate)
        return candidate

    def _has_mapped_event(self, event: object) -> bool:
        mapped_event = self._mapped_events.get(id(event))
        return mapped_event is not None and mapped_event.event is event


__all__ = [
    "WorkflowActiveTurnCommandBindings",
    "WorkflowActiveTurnCommandSource",
]
