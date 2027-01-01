"""Identity and schema for actual-time observations, never historical date requests."""

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import NAMESPACE_URL, uuid5

import ibis

from segmentstream._ingestion._errors import IngestionDataError
from segmentstream._ingestion._resource import IngestionResource, IngestionRow

SNAPSHOT_SCHEMA = {
    "_snapshot_id": "!string",
    "_snapshot_at": "!timestamp('UTC')",
    "_snapshot_date": "!date",
}


@dataclass(frozen=True)
class SnapshotObservation:
    id: str
    started_at: datetime


def snapshot_id(*, run_id: str, asset_key: str) -> str:
    """The observation's id: one per run and asset, so every attempt and leg shares it."""
    return uuid5(NAMESPACE_URL, f"segmentstream:snapshot:{run_id}:{asset_key}").hex


def observe(
    resource: IngestionResource,
    *,
    run_id: str,
    asset_key: str,
    started_at: datetime | None = None,
) -> IngestionResource:
    """Stamps the observation's id and capture time on every row.

    The capture time is ``started_at`` when given (an observation made over several calls keeps
    its first call's), else when the resource's extraction started, else now.
    """
    observation = SnapshotObservation(
        snapshot_id(run_id=run_id, asset_key=asset_key),
        started_at or resource.extraction_started_at or datetime.now(UTC),
    )

    def rows() -> Iterator[IngestionRow]:
        try:
            for row in resource:
                if any(name.casefold() in SNAPSHOT_SCHEMA for name in row):
                    raise IngestionDataError("Snapshot metadata fields cannot be supplied by rows.")
                yield {
                    **row,
                    "_snapshot_id": observation.id,
                    "_snapshot_at": observation.started_at,
                    "_snapshot_date": observation.started_at.date(),
                }
        finally:
            resource.close()

    result = IngestionResource(
        name=resource.name,
        schema=ibis.schema({**dict(resource.schema.items()), **SNAPSHOT_SCHEMA}),
        rows=rows(),
        primary_key=resource.primary_key,
        schema_evolution=resource.schema_evolution,
        replacement_scopes=resource.replacement_scopes,
    )
    result.snapshot = observation
    return result
