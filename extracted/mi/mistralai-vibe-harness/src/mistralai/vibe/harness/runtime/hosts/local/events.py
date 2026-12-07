"""Process-local Session event publication adapters."""

from ....app_server.session import SessionEvent
from ...session.events.publisher import SessionEventPublisher
from ...session.events.state import SessionEventBatch


class InMemorySessionEventPublisher(SessionEventPublisher):
    """Retain published event batches and support deterministic failure injection."""

    def __init__(self) -> None:
        self.accepted_batches: list[SessionEventBatch] = []
        self._next_failure: Exception | None = None

    @property
    def accepted_batch_ids(self) -> list[str]:
        return [batch.batch_id for batch in self.accepted_batches]

    @property
    def events(self) -> list[SessionEvent]:
        return [event for batch in self.accepted_batches for event in batch.events]

    async def publish(self, batch: SessionEventBatch) -> None:
        if self._next_failure is not None:
            failure = self._next_failure
            self._next_failure = None
            raise failure
        self.accepted_batches.append(batch.model_copy(deep=True))

    def fail_next_publish(self, failure: Exception) -> None:
        self._next_failure = failure


__all__ = ["InMemorySessionEventPublisher"]
