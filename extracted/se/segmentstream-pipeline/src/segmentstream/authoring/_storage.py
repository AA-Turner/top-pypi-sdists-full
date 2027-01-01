"""Physical table layout for models whose execution replaces a complete snapshot."""

from dataclasses import dataclass

import ibis

from segmentstream.authoring._errors import invalid
from segmentstream.authoring._options import PartitionChoice, Partitioning
from segmentstream.warehouse._configuration import require_warehouse_identifier


@dataclass(frozen=True, kw_only=True)
class TableStorage:
    """Partition a full-refresh table by a DATE column without partitioning its execution."""

    partition_by_date: str

    def __post_init__(self) -> None:
        """Reject invalid physical identifiers before constructing a warehouse query."""
        try:
            require_warehouse_identifier(
                self.partition_by_date, description="storage partition column"
            )
        except (ValueError, TypeError) as error:
            raise invalid(str(error), parameter="storage") from error


def validate_storage(
    storage: TableStorage | None, schema: ibis.Schema, partitioning: PartitionChoice
) -> None:
    """Keep full replacement distinct from existing selected-date replacement semantics."""
    if storage is None:
        return
    if not isinstance(storage, TableStorage):
        raise invalid("storage must be a TableStorage instance.", parameter="storage")
    if partitioning is not Partitioning.Unpartitioned:
        raise invalid(
            "TableStorage requires unpartitioned execution; Daily already defines its storage.",
            parameter="storage",
        )
    column = storage.partition_by_date
    if column not in schema or not schema[column].is_date():
        raise invalid(
            "Storage partition column must be a declared DATE field.", parameter="storage"
        )
