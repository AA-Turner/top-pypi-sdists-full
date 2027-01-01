from __future__ import annotations

import json
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import date
from typing import Any, Protocol

import ibis

from segmentstream._ingestion import IngestionResource, SchemaEvolution
from segmentstream._ingestion._snapshot import SnapshotObservation
from segmentstream._ingestion._spool import SpoolFile, SpoolPackage
from segmentstream.warehouse._errors import WarehouseMaterializationError, materialization_error
from segmentstream.warehouse._publication import PublicationJobs, PublicationRefused
from segmentstream.warehouse._relations import RelationAddress


@dataclass(frozen=True, slots=True)
class IngestionResult:
    row_count: int
    byte_count: int
    file_count: int
    schema_fingerprint: str
    load_job_ids: tuple[str, ...]


@dataclass(frozen=True)
class StagedRows:
    """What a staging table holds once every row is loaded, and how it publishes.

    The declaration the rows were read under (the schema includes a snapshot's own columns),
    the replacement scopes they fall inside, the snapshot they observe, and the totals loaded.
    """

    name: str
    schema: ibis.Schema
    primary_key: tuple[str, ...]
    schema_evolution: SchemaEvolution
    scopes: tuple[Mapping[str, str | int], ...]
    snapshot: SnapshotObservation | None
    row_count: int
    byte_count: int
    file_count: int
    schema_fingerprint: str

    @classmethod
    def of(cls, resource: IngestionResource, package: SpoolPackage) -> StagedRows:
        """One call's rows, spooled whole into ``package``."""
        return cls(
            name=resource.name,
            schema=resource.schema,
            primary_key=resource.primary_key,
            schema_evolution=resource.schema_evolution,
            scopes=resource.replacement_scopes,
            snapshot=resource.snapshot,
            row_count=package.row_count,
            byte_count=package.byte_count,
            file_count=len(package.files),
            schema_fingerprint=package.schema_fingerprint,
        )


class WarehouseIngestionAdapter(Protocol):
    def ingest(
        self,
        *,
        address: RelationAddress,
        resource: IngestionResource,
        package: SpoolPackage,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None = None,
    ) -> IngestionResult:
        """Loads ``package`` into ``address``.

        ``publishing``, when given, is entered around the writes to the target (its schema and
        its rows), after the rows are staged and validated; an error it raises on entry stops the
        ingestion before the target changes. The :class:`PublicationJobs` it yields, if any, name
        the target's mutation jobs and the older ones to wait for first, and hear which ended.
        """
        ...


class IngestionStagingAdapter(Protocol):
    """An attempt's staging table in a warehouse, written over several calls and legs.

    Its table and its load jobs are named from the attempt's key, so every leg finds what the
    earlier ones wrote and no other attempt ever does; a load whose answer was lost is found
    again by its id and never loaded twice. Every method raises a warehouse error for a
    warehouse failure, transient where the same work can succeed when tried again.
    """

    def staging_table(self, address: RelationAddress, key: str) -> RelationAddress:
        """The attempt's staging table beside ``address``."""
        ...

    def load_job_id(self, address: RelationAddress, key: str, leg: int, number: int) -> str:
        """The id of the load of the leg's ``number``-th file (from 0) into the staging table."""
        ...

    def create_staging(self, staging: RelationAddress, schema: ibis.Schema) -> None:
        """Creates the staging table, empty, expiring in 24 hours unless a leg extends it."""
        ...

    def find_staging(self, staging: RelationAddress) -> None:
        """Finds the staging table an earlier leg created; a missing one fails, retryably."""
        ...

    def load_staging(
        self, staging: RelationAddress, schema: ibis.Schema, spooled: SpoolFile, job_id: str
    ) -> str:
        """Appends the file's rows under ``job_id``, or waits on the job BigQuery has under it."""
        ...

    def check_staged_count(self, staging: RelationAddress, expected: int, *, name: str) -> None:
        """Fails, retryably and with both numbers, unless the table holds ``expected`` rows."""
        ...

    def extend_staging(self, staging: RelationAddress) -> None:
        """Pushes the staging table's expiry to 24 hours from now."""
        ...

    def validate_staging(
        self,
        staging: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
    ) -> None:
        """Validates the whole staging table before it may publish."""
        ...

    def publish_staging(
        self,
        staging: RelationAddress,
        address: RelationAddress,
        staged: StagedRows,
        partition_column: str | None,
        partition_dates: Sequence[date] | None,
        publishing: Callable[[], AbstractContextManager[PublicationJobs | None]] | None,
        load_job_ids: Sequence[str],
    ) -> IngestionResult:
        """Writes the staged rows into ``address``, inside ``publishing`` when given."""
        ...

    def drop_staging(self, staging: RelationAddress) -> None:
        """Drops the staging table; never raises (one left behind expires on its own)."""
        ...


def storage_partitions(
    snapshot: SnapshotObservation | None,
    column: str | None,
    dates: Sequence[date] | None,
) -> tuple[str | None, Sequence[date] | None]:
    """The column and dates rows are stored and validated under: a snapshot's capture date."""
    if snapshot is None:
        return column, dates
    if column is not None:
        raise WarehouseMaterializationError("Snapshot history cannot accept historical dates.")
    return "_snapshot_date", [snapshot.started_at.date()]


def validate_partition_arguments(
    schema: ibis.Schema,
    *,
    partition_column: str | None,
    partition_dates: Sequence[date] | None,
) -> None:
    """The partitioning a row ingestion asks for fits its schema."""
    if (partition_column is None) != (partition_dates is None):
        raise WarehouseMaterializationError(
            "A partitioned ingestion requires both a date column and selected dates."
        )
    if partition_column is None:
        return
    if partition_column not in schema:
        raise WarehouseMaterializationError(
            f"Warehouse partition column {partition_column!r} is missing from the resource schema."
        )
    if not schema[partition_column].is_date():
        raise WarehouseMaterializationError(
            f"Warehouse partition column {partition_column!r} must have Ibis DATE type."
        )


@contextmanager
def ingestion_failures(name: str, address: RelationAddress) -> Iterator[None]:
    """Turns a warehouse failure of an ingestion's own work into the warehouse's error, its
    cause kept and classified; warehouse errors and a refused publication pass unwrapped."""
    try:
        yield
    except (WarehouseMaterializationError, PublicationRefused):
        raise
    except Exception as error:
        raise materialization_error(
            f"Could not ingest resource {name!r} into {address.qualified_name}.", error
        ) from error


def json_size(value: Any) -> int:
    """The size of ``value``'s compact JSON encoding, in bytes."""
    return len(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))


__all__ = [
    "IngestionResult",
    "IngestionStagingAdapter",
    "StagedRows",
    "WarehouseIngestionAdapter",
    "ingestion_failures",
    "json_size",
    "storage_partitions",
    "validate_partition_arguments",
]
