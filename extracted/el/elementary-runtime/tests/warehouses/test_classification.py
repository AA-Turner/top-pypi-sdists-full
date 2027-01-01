from __future__ import annotations

from collections.abc import Iterator

import pytest

from elementary_runtime.warehouses import (
    WarehousePermissionError,
    WarehouseQueryTimeoutError,
)
from elementary_runtime.warehouses.classification import classify_errors


class TestClassifyErrors:
    class Subject:
        def _classify_error(self, error: Exception) -> Exception | None:
            if "denied" in str(error):
                return WarehousePermissionError(str(error))
            return None

        @classify_errors
        def query(self, message: str) -> None:
            raise RuntimeError(message)

        @classify_errors
        def chunks(self, message: str) -> Iterator[int]:
            yield 1
            raise RuntimeError(message)

        @classify_errors
        def reraise(self, error: Exception) -> None:
            raise error

    def test_failures_are_classified(self) -> None:
        with pytest.raises(WarehousePermissionError):
            self.Subject().query("access denied")

    def test_generator_failures_are_classified_during_iteration(self) -> None:
        chunks = self.Subject().chunks("access denied")

        assert next(chunks) == 1
        with pytest.raises(WarehousePermissionError):
            next(chunks)

    def test_unrecognized_failures_propagate_unchanged(self) -> None:
        with pytest.raises(RuntimeError, match="something odd"):
            self.Subject().query("something odd")

    def test_already_classified_errors_are_not_rewrapped(self) -> None:
        original = WarehouseQueryTimeoutError("access denied")

        with pytest.raises(WarehouseQueryTimeoutError) as raised:
            self.Subject().reraise(original)

        assert raised.value is original

    def test_unsupported_operations_are_left_alone(self) -> None:
        with pytest.raises(NotImplementedError):
            self.Subject().reraise(NotImplementedError("access denied"))
