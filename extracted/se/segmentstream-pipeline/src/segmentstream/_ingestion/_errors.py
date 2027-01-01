class IngestionError(RuntimeError):
    """Base error raised by SegmentStream ingestion resources."""


class IngestionDefinitionError(IngestionError, ValueError):
    """An ingestion resource declaration is invalid."""


class IngestionDataError(IngestionError, ValueError):
    """An ingestion resource yielded a row that violates its declared schema."""


__all__ = ["IngestionDataError", "IngestionDefinitionError", "IngestionError"]
