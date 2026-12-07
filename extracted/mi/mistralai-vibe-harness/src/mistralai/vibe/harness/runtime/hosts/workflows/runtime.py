"""Commit acknowledgement and determinism adapters for Workflow hosts.

- `WorkflowSessionJournal` restores state exported by the outer Workflow.
- `WorkflowDeterminismSource` adapts replay-safe Workflow time and randomness.
"""

from collections.abc import Callable

from ....core import protocol as core_protocol
from ...session.determinism import DeterminismSource
from ...session.journal import SessionJournal
from ...session.state import RuntimeSessionState


class WorkflowSessionJournal(SessionJournal):
    """Acknowledge commits whose promoted state the outer Workflow exports."""

    def __init__(
        self,
        state: RuntimeSessionState | None,
        *,
        commit_sink: Callable[[RuntimeSessionState], None] | None = None,
    ) -> None:
        self._restored_state = state
        self._commit_sink = commit_sink

    async def load(self) -> RuntimeSessionState | None:
        """Copy the restored state (`copy_for_commit`), so a refused open leaves it as it was."""
        return self._restored_state.copy_for_commit() if self._restored_state is not None else None

    async def save(self, state: RuntimeSessionState) -> None:
        """Hand a committed candidate to the outer Workflow's exported state.

        Committed state is replaced, never changed in place, except that publishing drops
        the first outbox batch: the exported state keeps its own outbox list, so it still
        holds the batches this commit had, as a copy of the state would.
        """

        if self._commit_sink is not None:
            self._commit_sink(state.model_copy(update={"event_outbox": list(state.event_outbox)}))

    @property
    def has_live_commit_sink(self) -> bool:
        return self._commit_sink is not None


class WorkflowDeterminismSource(DeterminismSource):
    """Build Core determinism contexts from replay-safe Workflow callables."""

    def __init__(
        self,
        *,
        time_unix_ms: Callable[[], int],
        random_seed: Callable[[], int],
    ) -> None:
        self._time_unix_ms = time_unix_ms
        self._random_seed = random_seed

    def time_unix_ms(self) -> int:
        return self._time_unix_ms()

    def next(self) -> core_protocol.DeterminismContext:
        return core_protocol.DeterminismContext(
            time_unix_ms=self.time_unix_ms(),
            random_seed=self._random_seed(),
        )


__all__ = ["WorkflowDeterminismSource", "WorkflowSessionJournal"]
