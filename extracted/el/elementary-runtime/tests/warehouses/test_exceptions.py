from __future__ import annotations

import pytest

from elementary_runtime.warehouses import (
    WarehouseAuthenticationError,
    WarehouseError,
    WarehouseQueryTimeoutError,
    WarehouseStatementTimeoutUnsupportedError,
)


@pytest.mark.parametrize(
    "error_type",
    [
        WarehouseAuthenticationError,
        WarehouseQueryTimeoutError,
        WarehouseStatementTimeoutUnsupportedError,
    ],
)
def test_every_warehouse_error_shares_one_base(
    error_type: type[WarehouseError],
) -> None:
    """Callers can catch the whole family in one place."""
    assert issubclass(error_type, WarehouseError)


class TestQueryTimeoutError:
    def test_the_warehouse_timeout_is_parsed_from_the_message(self) -> None:
        error = WarehouseQueryTimeoutError(
            "Statement reached its statement or warehouse timeout of 300 seconds"
        )

        assert error.warehouse_timeout_seconds == 300

    def test_the_timeout_is_absent_when_the_message_does_not_carry_one(self) -> None:
        error = WarehouseQueryTimeoutError("query cancelled")

        assert error.warehouse_timeout_seconds is None

    def test_the_message_is_preserved(self) -> None:
        error = WarehouseQueryTimeoutError("timeout of 60 seconds")

        assert str(error) == "timeout of 60 seconds"


class TestStatementTimeoutUnsupportedError:
    def test_it_names_the_warehouse_that_cannot_be_bounded(self) -> None:
        error = WarehouseStatementTimeoutUnsupportedError("postgres")

        assert error.warehouse == "postgres"
        assert "postgres" in str(error)
        assert "statement timeouts are not supported" in str(error)
