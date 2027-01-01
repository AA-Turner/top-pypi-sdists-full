"""Lazy, warehouse-neutral ingestion resources."""

from segmentstream._ingestion._errors import (
    IngestionDataError,
    IngestionDefinitionError,
    IngestionError,
)
from segmentstream._ingestion._resource import (
    IngestionResource,
    IngestionRow,
    ResourceSchema,
    SchemaEvolution,
    resource,
)

__all__ = [
    "IngestionDataError",
    "IngestionDefinitionError",
    "IngestionError",
    "IngestionResource",
    "IngestionRow",
    "ResourceSchema",
    "SchemaEvolution",
    "resource",
]
