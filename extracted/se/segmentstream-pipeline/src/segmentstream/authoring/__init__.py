"""Opinionated authoring of native Dagster pipelines."""

from segmentstream.authoring._allow_failure import AllowFailure
from segmentstream.authoring._compiler import definitions
from segmentstream.authoring._declarations import (
    AllPartitions,
    asset_check,
    destination,
    external_table,
    ingestion,
    job,
    model,
)
from segmentstream.authoring._delivery import Delivery
from segmentstream.authoring._errors import AuthoringError, AuthoringIssue
from segmentstream.authoring._inspection import describe, validate
from segmentstream.authoring._options import (
    BatchBackfillPolicy,
    Engine,
    Partitioning,
    PerPartitionBackfillPolicy,
    SingleRunBackfillPolicy,
    Tier,
)
from segmentstream.authoring._schedules import LatestPartitions, schedule
from segmentstream.authoring._storage import TableStorage

__all__ = [
    "AllPartitions",
    "AllowFailure",
    "AuthoringError",
    "AuthoringIssue",
    "BatchBackfillPolicy",
    "Delivery",
    "Engine",
    "LatestPartitions",
    "Partitioning",
    "PerPartitionBackfillPolicy",
    "SingleRunBackfillPolicy",
    "Tier",
    "TableStorage",
    "asset_check",
    "definitions",
    "describe",
    "destination",
    "external_table",
    "ingestion",
    "job",
    "model",
    "schedule",
    "validate",
]
