from abc import ABC, abstractmethod
from datetime import datetime
from typing import Awaitable, Callable, TypeVar

T = TypeVar("T")


class MetricEmitter(ABC):
    @abstractmethod
    def increment(self, *, metric: str, value: int = 1, tags: dict[str, str] | None = None) -> None:
        pass

    @abstractmethod
    def decrement(self, *, metric: str, value: int = 1, tags: dict[str, str] | None = None) -> None:
        pass

    @abstractmethod
    def gauge(self, *, metric: str, value: float, tags: dict[str, str] | None = None) -> None:
        pass

    @abstractmethod
    def timing(self, *, metric: str, ms: int, tags: dict[str, str] | None = None) -> None:
        pass

    @abstractmethod
    def set(self, *, metric: str, value: str | int, tags: dict[str, str] | None = None) -> None:
        pass

    @abstractmethod
    def histogram(self, *, metric: str, value: float, tags: dict[str, str] | None = None) -> None:
        pass

    def timing_difference(
        self, *, start_time: datetime, metric: str, end_time: datetime | None = None, tags: dict[str, str] | None = None
    ) -> int:
        if end_time is None:
            end_time = datetime.now()
        duration = end_time - start_time
        duration_ms = int(duration.total_seconds() * 1000)
        self.timing(metric=metric, ms=duration_ms, tags=tags)
        return duration_ms

    async def timing_async_callback(
        self, *, metric: str, callback: Callable[[], Awaitable[T]], tags: dict[str, str] | None = None
    ) -> T:
        start_time = datetime.now()
        result = await callback()
        end_time = datetime.now()
        self.timing_difference(start_time=start_time, end_time=end_time, metric=metric, tags=tags)
        return result
