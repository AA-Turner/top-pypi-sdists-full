from dataclasses import dataclass

import dagster as dg

from segmentstream.warehouse._configuration import require_warehouse_identifier
from segmentstream.warehouse._errors import WarehouseConfigurationError


@dataclass(frozen=True, slots=True, kw_only=True)
class RelationAddress:
    catalog: str
    namespace: str
    name: str

    def __post_init__(self) -> None:
        if not self.catalog:
            raise WarehouseConfigurationError("The warehouse relation catalog is required.")
        require_warehouse_identifier(self.namespace, description="relation namespace")
        require_warehouse_identifier(self.name, description="relation name")

    @property
    def qualified_name(self) -> str:
        return f"{self.catalog}.{self.namespace}.{self.name}"

    def uri(self, *, engine: str) -> str:
        return f"{engine}://{self.catalog}/{self.namespace}/{self.name}"


def relation_from_asset_key(
    asset_key: dg.AssetKey,
    *,
    catalog: str,
    default_namespace: str,
    namespace_prefix: str = "",
) -> RelationAddress:
    path = asset_key.path
    if len(path) == 1:
        namespace, name = default_namespace, path[0]
    elif len(path) == 2:
        namespace, name = path
    else:
        raise WarehouseConfigurationError(
            "Warehouse asset keys must contain a table name or namespace and table name."
        )
    return RelationAddress(catalog=catalog, namespace=f"{namespace_prefix}{namespace}", name=name)


__all__ = ["RelationAddress", "relation_from_asset_key"]
