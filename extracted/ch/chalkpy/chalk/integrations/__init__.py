from typing import TYPE_CHECKING

from chalk.integrations.catalogs.glue_catalog import GlueCatalog

if TYPE_CHECKING:
    from chalk.integrations.iceberg import IcebergSource, IcebergWriteTo


def __getattr__(name: str):
    # SQL sources import chalk.integrations.named during initialization.
    if name == "IcebergSource":
        from chalk.integrations.iceberg import IcebergSource

        return IcebergSource
    if name == "IcebergWriteTo":
        from chalk.integrations.iceberg import IcebergWriteTo

        return IcebergWriteTo
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


__all__ = ["GlueCatalog", "IcebergSource", "IcebergWriteTo"]
