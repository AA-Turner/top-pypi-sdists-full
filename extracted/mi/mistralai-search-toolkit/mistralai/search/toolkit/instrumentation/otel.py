import time
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Protocol

Attributes = Mapping[str, str | bool | int | float]


class CounterInstrument(Protocol):
    def add(
        self,
        amount: int | float,
        attributes: Attributes | None = None,
    ) -> None: ...


class HistogramInstrument(Protocol):
    def record(
        self,
        amount: int | float,
        attributes: Attributes | None = None,
    ) -> None: ...


class MeterLike(Protocol):
    def create_counter(
        self,
        *,
        name: str,
        unit: str,
        description: str,
    ) -> CounterInstrument: ...

    def create_histogram(
        self,
        *,
        name: str,
        unit: str,
        description: str,
    ) -> HistogramInstrument: ...


class Counter:
    def __init__(
        self,
        *,
        meter: MeterLike,
        name: str,
        unit: str,
        description: str,
    ) -> None:
        self._instrument = meter.create_counter(
            name=name,
            unit=unit,
            description=description,
        )

    def add(
        self,
        amount: int | float,
        attributes: Attributes | None = None,
    ) -> None:
        self._instrument.add(amount, attributes=attributes)


class Histogram:
    def __init__(
        self,
        *,
        meter: MeterLike,
        name: str,
        unit: str,
        description: str,
    ) -> None:
        self._instrument = meter.create_histogram(
            name=name,
            unit=unit,
            description=description,
        )

    def record(
        self,
        amount: int | float,
        attributes: Attributes | None = None,
    ) -> None:
        self._instrument.record(amount, attributes=attributes)

    @contextmanager
    def measure(self, *, attributes: Attributes | None = None) -> Iterator[None]:
        start = time.perf_counter()
        try:
            yield
        finally:
            elapsed_ms = max((time.perf_counter() - start) * 1000.0, 0.0)
            self.record(elapsed_ms, attributes=attributes)
