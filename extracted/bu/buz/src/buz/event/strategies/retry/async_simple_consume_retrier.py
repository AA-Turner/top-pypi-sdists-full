from abc import ABC, abstractmethod

from buz.event import Event
from buz.event.meta_subscriber import MetaSubscriber


class AsyncSimpleConsumeRetrier(ABC):
    @abstractmethod
    async def register_execution(self, event: Event, subscriber: MetaSubscriber) -> int:
        ...

    @abstractmethod
    async def mark_as_processed(self, event: Event, subscriber: MetaSubscriber) -> None:
        ...

    @abstractmethod
    async def mark_as_exhausted(self, event: Event, subscriber: MetaSubscriber) -> None:
        ...

    @abstractmethod
    async def get_retry_count(self, event: Event, subscriber: MetaSubscriber) -> int | None:
        ...
