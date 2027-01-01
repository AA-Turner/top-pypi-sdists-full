from abc import ABC, abstractmethod

from buz.event import Event
from buz.event.meta_subscriber import MetaSubscriber


class SimpleConsumeRetrier(ABC):
    @abstractmethod
    def register_execution(self, event: Event, subscriber: MetaSubscriber) -> int:
        ...

    @abstractmethod
    def mark_as_processed(self, event: Event, subscriber: MetaSubscriber) -> None:
        ...

    @abstractmethod
    def mark_as_exhausted(self, event: Event, subscriber: MetaSubscriber) -> None:
        ...

    @abstractmethod
    def get_retry_count(self, event: Event, subscriber: MetaSubscriber) -> int | None:
        ...
