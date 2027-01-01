import dagster as dg
import pytest

from segmentstream import (
    WarehouseConfigurationError,
    relation_from_asset_key,
)


def test_single_component_asset_key_uses_default_namespace() -> None:
    address = relation_from_asset_key(
        dg.AssetKey(["orders"]),
        catalog="ss-dev-workspace",
        default_namespace="workspace_data",
    )

    assert address.qualified_name == "ss-dev-workspace.workspace_data.orders"
    assert address.uri(engine="bigquery") == ("bigquery://ss-dev-workspace/workspace_data/orders")


def test_two_component_asset_key_selects_explicit_namespace() -> None:
    address = relation_from_asset_key(
        dg.AssetKey(["analytics", "orders"]),
        catalog="ss-dev-workspace",
        default_namespace="workspace_data",
    )

    assert address.namespace == "analytics"
    assert address.name == "orders"


@pytest.mark.parametrize(
    "key",
    [
        dg.AssetKey(["catalog", "analytics", "orders"]),
        dg.AssetKey(["invalid-name"]),
    ],
)
def test_relation_mapping_rejects_unsupported_asset_keys(key: dg.AssetKey) -> None:
    with pytest.raises(WarehouseConfigurationError):
        relation_from_asset_key(
            key,
            catalog="ss-dev-workspace",
            default_namespace="workspace_data",
        )
