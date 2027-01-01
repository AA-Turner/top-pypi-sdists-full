import os
import re
from collections.abc import Mapping
from dataclasses import dataclass

from segmentstream.warehouse._errors import WarehouseConfigurationError

WAREHOUSE_ENGINE_ENV = "SEGMENTSTREAM_WAREHOUSE_ENGINE"
WAREHOUSE_CATALOG_ENV = "SEGMENTSTREAM_WAREHOUSE_CATALOG"
WAREHOUSE_DEFAULT_NAMESPACE_ENV = "SEGMENTSTREAM_WAREHOUSE_DEFAULT_NAMESPACE"
WAREHOUSE_LOCATION_ENV = "SEGMENTSTREAM_WAREHOUSE_LOCATION"
#: A prefix for every dataset the engine reads or writes, so a dev session stays in its own
#: datasets (``dev_feat_invoices_`` + ``bronze``). Empty in deployments.
WAREHOUSE_NAMESPACE_PREFIX_ENV = "SEGMENTSTREAM_WAREHOUSE_NAMESPACE_PREFIX"

_BIGQUERY_PROJECT = re.compile(r"^[a-z][a-z0-9-]{4,28}[a-z0-9]$")
_BIGQUERY_LOCATION = re.compile(r"^[A-Za-z0-9-]{2,32}$")
_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,1023}$")


@dataclass(frozen=True, slots=True, kw_only=True)
class WarehouseRuntimeConfiguration:
    engine: str
    catalog: str
    default_namespace: str
    location: str | None = None
    namespace_prefix: str = ""

    def __post_init__(self) -> None:
        if self.namespace_prefix and _IDENTIFIER.fullmatch(self.namespace_prefix) is None:
            raise WarehouseConfigurationError("The warehouse namespace prefix is invalid.")
        if self.engine != "bigquery":
            raise WarehouseConfigurationError(f"Warehouse engine {self.engine!r} is not supported.")
        if _BIGQUERY_PROJECT.fullmatch(self.catalog) is None:
            raise WarehouseConfigurationError("The BigQuery warehouse catalog is invalid.")
        require_warehouse_identifier(self.default_namespace, description="default namespace")
        if self.location is not None and _BIGQUERY_LOCATION.fullmatch(self.location) is None:
            raise WarehouseConfigurationError("The BigQuery warehouse location is invalid.")

    @classmethod
    def resolve(
        cls,
        *,
        engine: str | None = None,
        catalog: str | None = None,
        default_namespace: str | None = None,
        location: str | None = None,
        environ: Mapping[str, str] | None = None,
    ) -> "WarehouseRuntimeConfiguration":
        values = os.environ if environ is None else environ
        resolved_engine = _required_value(engine, values, WAREHOUSE_ENGINE_ENV).lower()
        resolved_catalog = _required_value(catalog, values, WAREHOUSE_CATALOG_ENV)
        resolved_namespace = _required_value(
            default_namespace,
            values,
            WAREHOUSE_DEFAULT_NAMESPACE_ENV,
        )
        resolved_location = _optional_value(location, values, WAREHOUSE_LOCATION_ENV)
        prefix = _optional_value(None, values, WAREHOUSE_NAMESPACE_PREFIX_ENV)
        return cls(
            engine=resolved_engine,
            catalog=resolved_catalog,
            default_namespace=resolved_namespace,
            location=resolved_location,
            namespace_prefix=prefix or "",
        )


def require_warehouse_identifier(value: str, *, description: str) -> str:
    if _IDENTIFIER.fullmatch(value) is None:
        raise WarehouseConfigurationError(f"The warehouse {description} is invalid.")
    return value


def _required_value(
    explicit: str | None,
    environ: Mapping[str, str],
    name: str,
) -> str:
    value = explicit if explicit is not None else environ.get(name)
    if value is None or not value.strip():
        raise WarehouseConfigurationError(f"{name} is required to access the warehouse.")
    return value.strip()


def _optional_value(
    explicit: str | None,
    environ: Mapping[str, str],
    name: str,
) -> str | None:
    value = explicit if explicit is not None else environ.get(name)
    if value is None:
        return None
    normalized = value.strip()
    return normalized or None


__all__ = [
    "WAREHOUSE_CATALOG_ENV",
    "WAREHOUSE_DEFAULT_NAMESPACE_ENV",
    "WAREHOUSE_ENGINE_ENV",
    "WAREHOUSE_LOCATION_ENV",
    "WarehouseRuntimeConfiguration",
    "require_warehouse_identifier",
]
