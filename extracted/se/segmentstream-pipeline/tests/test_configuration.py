import pytest

from segmentstream import (
    WarehouseConfigurationError,
    WarehouseRuntimeConfiguration,
)


def test_runtime_configuration_resolves_environment_lazily() -> None:
    configuration = WarehouseRuntimeConfiguration.resolve(
        environ={
            "SEGMENTSTREAM_WAREHOUSE_ENGINE": "BIGQUERY",
            "SEGMENTSTREAM_WAREHOUSE_CATALOG": "ss-dev-workspace",
            "SEGMENTSTREAM_WAREHOUSE_DEFAULT_NAMESPACE": "workspace_data",
            "SEGMENTSTREAM_WAREHOUSE_LOCATION": "EU",
        }
    )

    assert configuration == WarehouseRuntimeConfiguration(
        engine="bigquery",
        catalog="ss-dev-workspace",
        default_namespace="workspace_data",
        location="EU",
    )


def test_explicit_configuration_takes_precedence_over_environment() -> None:
    configuration = WarehouseRuntimeConfiguration.resolve(
        engine="bigquery",
        catalog="ss-prod-workspace",
        default_namespace="analytics",
        location="US",
        environ={
            "SEGMENTSTREAM_WAREHOUSE_ENGINE": "unknown",
            "SEGMENTSTREAM_WAREHOUSE_CATALOG": "invalid",
            "SEGMENTSTREAM_WAREHOUSE_DEFAULT_NAMESPACE": "invalid-name",
        },
    )

    assert configuration.catalog == "ss-prod-workspace"
    assert configuration.default_namespace == "analytics"
    assert configuration.location == "US"


def test_missing_configuration_fails_only_when_resolved() -> None:
    with pytest.raises(
        WarehouseConfigurationError,
        match="SEGMENTSTREAM_WAREHOUSE_ENGINE is required",
    ):
        WarehouseRuntimeConfiguration.resolve(environ={})


@pytest.mark.parametrize(
    ("values", "message"),
    [
        (
            {
                "engine": "snowflake",
                "catalog": "ss-dev-workspace",
                "default_namespace": "analytics",
            },
            "not supported",
        ),
        (
            {
                "engine": "bigquery",
                "catalog": "INVALID_PROJECT",
                "default_namespace": "analytics",
            },
            "catalog is invalid",
        ),
        (
            {
                "engine": "bigquery",
                "catalog": "ss-dev-workspace",
                "default_namespace": "invalid-name",
            },
            "default namespace is invalid",
        ),
    ],
)
def test_runtime_configuration_rejects_unsupported_or_invalid_values(
    values: dict[str, str],
    message: str,
) -> None:
    with pytest.raises(WarehouseConfigurationError, match=message):
        WarehouseRuntimeConfiguration(**values)
