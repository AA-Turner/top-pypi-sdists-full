"""In-memory active-Turn command delivery for local hosts and tests."""

import asyncio
from collections.abc import Iterable, Sequence
from collections.abc import Set as AbstractSet

from ...session.active_turn import (
    ActiveTurnCommandAdmission,
    ActiveTurnCommandCandidate,
    ActiveTurnCommandSource,
)
from ...session.commands import SessionCommandRejected


class InMemoryActiveTurnCommandSource(ActiveTurnCommandSource):
    """Observe commands without consuming them before durable acceptance."""

    def __init__(
        self,
        candidates: Iterable[ActiveTurnCommandCandidate] = (),
    ) -> None:
        self._candidates = list(candidates)
        self._acknowledged: list[ActiveTurnCommandCandidate] = []
        self._rejected: list[tuple[ActiveTurnCommandCandidate, SessionCommandRejected]] = []
        self._changed = asyncio.Event()
        self._acknowledged_changed = asyncio.Event()

    @property
    def acknowledged(self) -> list[ActiveTurnCommandCandidate]:
        return list(self._acknowledged)

    async def command_snapshot(self) -> Sequence[ActiveTurnCommandCandidate]:
        return list(self._candidates)

    @property
    def rejected(
        self,
    ) -> list[tuple[ActiveTurnCommandCandidate, SessionCommandRejected]]:
        return list(self._rejected)

    async def resolve_unmapped_events(self) -> None:
        return None

    def enqueue(self, candidate: ActiveTurnCommandCandidate) -> None:
        if any(existing.source_id == candidate.source_id for existing in self._candidates):
            raise ValueError(f"active-Turn command source already contains {candidate.source_id!r}")
        if any(existing.source_id == candidate.source_id for existing in self._acknowledged):
            raise ValueError(
                f"active-Turn command source already acknowledged {candidate.source_id!r}"
            )
        if any(existing.source_id == candidate.source_id for existing, _ in self._rejected):
            raise ValueError(f"active-Turn command source already rejected {candidate.source_id!r}")
        self._candidates.append(candidate)
        self._changed.set()

    async def wait_for_command(
        self,
        admission: ActiveTurnCommandAdmission,
        *,
        awaiting_source_ids: AbstractSet[str],
    ) -> ActiveTurnCommandCandidate:
        while True:
            self._changed.clear()
            candidate = _find_first_admissible_candidate(
                self._candidates, admission, awaiting_source_ids
            )
            if candidate is not None:
                return candidate
            await self._changed.wait()

    async def acknowledge(self, candidate: ActiveTurnCommandCandidate) -> None:
        if candidate in self._acknowledged:
            return
        try:
            self._candidates.remove(candidate)
        except ValueError as error:
            raise ValueError(
                f"active-Turn command candidate {candidate.source_id!r} is not pending"
            ) from error
        self._acknowledged.append(candidate)
        self._changed.set()
        self._acknowledged_changed.set()

    async def reject(
        self,
        candidate: ActiveTurnCommandCandidate,
        result: SessionCommandRejected,
    ) -> None:
        if any(existing == candidate for existing, _ in self._rejected):
            return
        try:
            self._candidates.remove(candidate)
        except ValueError as error:
            raise ValueError(
                f"active-Turn command candidate {candidate.source_id!r} is not pending"
            ) from error
        self._rejected.append((candidate, result))
        self._changed.set()

    async def wait_until_acknowledged(self, source_id: str) -> None:
        while not any(candidate.source_id == source_id for candidate in self._acknowledged):
            self._acknowledged_changed.clear()
            if any(candidate.source_id == source_id for candidate in self._acknowledged):
                return
            await self._acknowledged_changed.wait()


def _find_first_admissible_candidate(
    candidates: Iterable[ActiveTurnCommandCandidate],
    admission: ActiveTurnCommandAdmission,
    awaiting_source_ids: AbstractSet[str],
) -> ActiveTurnCommandCandidate | None:
    for candidate in candidates:
        if candidate.source_id in awaiting_source_ids:
            continue
        if not admission.accepts(candidate.command):
            continue
        return candidate
    return None


__all__ = ["InMemoryActiveTurnCommandSource"]
