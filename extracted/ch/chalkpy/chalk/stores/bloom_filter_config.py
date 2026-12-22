import inspect
from enum import StrEnum

from chalk.utils.object_inspect import get_source_object_starting
from chalk.utils.source_parsing import SourceLocation, should_skip_source_code_parsing


class BloomFilterMode(StrEnum):
    SERVING = "serving"
    """Default mode. Online store lookups will be filtered by the bloom filter first."""

    SHADOW = "shadow"
    """
    Online store lookups will all go to the online store, but metrics will be tracked on what _would_ have been filtered out by the bloom filter.
    """

    WRITE_ONLY = "write_only"
    """Bloom filters will not be loaded by engines and not used at query time. Writes to the online store (e.g. scheduled queries and streaming resolvers) will still update the bloom filters."""


class BloomFilterConfig:
    def __init__(
        self,
        *,
        name: str,
        expected_num_entries: int,
        false_positive_rate: float,
        resource_groups: list[str] | None = None,
        mode: BloomFilterMode,
    ):
        super().__init__()

        if resource_groups == []:
            raise ValueError("Field 'resource_groups' should be a non-empty list or None.")

        self.name = name
        self.expected_num_entries = expected_num_entries
        self.false_positive_rate = false_positive_rate
        self.resource_groups = resource_groups or None
        self.mode = mode

        filename: str | None = None
        source_line_start: int | None = None
        source_line_end: int | None = None
        source_code: str | None = None
        if not should_skip_source_code_parsing():
            try:
                internal_frame = inspect.currentframe()
                if internal_frame is not None:
                    definition_frame = internal_frame.f_back
                    if definition_frame is not None:
                        filename = definition_frame.f_code.co_filename
                        source_line_start = definition_frame.f_lineno
                        source_code, source_line_start, source_line_end = get_source_object_starting(definition_frame)
                    del internal_frame
            except Exception:
                pass

        self.source_location = SourceLocation(
            filename=filename,
            source_line_start=source_line_start,
            code=source_code,
            source_line_end=source_line_end,
        )
