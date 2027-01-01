from typing import Any

import pytest
from pydantic import ValidationError

from elementary_runtime.protocol import (
    ConnectionReport,
    RegisterInstanceRequest,
)

from .factory import Factory


def test_register_instance_round_trip() -> None:
    model = RegisterInstanceRequest.model_validate(Factory.register_instance())
    again = RegisterInstanceRequest.model_validate_json(model.model_dump_json())
    assert again == model
    assert again.display_name == "runtime-1"
    assert [task_type.value for task_type in again.supported_task_types] == [
        "sql_test.v1",
        "run_sql.v1",
    ]


def test_register_instance_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        RegisterInstanceRequest.model_validate(Factory.register_instance(unknown="x"))


def test_register_instance_rejects_duplicate_task_types() -> None:
    with pytest.raises(ValidationError, match="unique"):
        RegisterInstanceRequest.model_validate(
            Factory.register_instance(
                supported_task_types=["sql_test.v1", "sql_test.v1"]
            )
        )


def test_register_instance_rejects_duplicate_connections() -> None:
    with pytest.raises(ValidationError, match="duplicate warehouse_connection_id"):
        RegisterInstanceRequest.model_validate(
            Factory.register_instance(
                connections=[
                    Factory.healthy_connection(),
                    Factory.healthy_connection(health="not_checked"),
                ]
            )
        )


@pytest.mark.parametrize(
    "data",
    [
        Factory.healthy_connection(
            health="unhealthy",
            error_code="authentication_failed",
            observed_warehouse_identity=None,
        ),
        Factory.healthy_connection(health="not_checked", error_code=None),
    ],
)
def test_connection_report_allows_valid_error_code_combinations(
    data: dict[str, Any],
) -> None:
    ConnectionReport.model_validate(data)


@pytest.mark.parametrize(
    "data",
    [
        Factory.healthy_connection(health="unhealthy", error_code=None),
        Factory.healthy_connection(error_code="query_failed"),
        Factory.healthy_connection(health="not_checked", error_code="query_failed"),
    ],
)
def test_connection_report_rejects_invalid_error_code(data: dict[str, Any]) -> None:
    with pytest.raises(ValidationError):
        ConnectionReport.model_validate(data)


def test_observed_warehouse_identity_optional_fields_may_be_omitted() -> None:
    report = ConnectionReport.model_validate(
        Factory.healthy_connection(
            observed_warehouse_identity={"warehouse_type": "snowflake"},
        )
    )
    assert report.observed_warehouse_identity is not None
    assert report.observed_warehouse_identity.logical_identifier is None
    assert report.observed_warehouse_identity.database is None
    assert report.warehouse_connection_id == Factory.CONNECTION_ID
