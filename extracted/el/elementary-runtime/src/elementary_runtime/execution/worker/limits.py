from dataclasses import dataclass
from typing import Self

from elementary_runtime.config.sections import LimitsConfig
from elementary_runtime.protocol.tasks.sql_query import SqlQueryTaskPayload


@dataclass(frozen=True)
class SqlQueryLimits:
    query_timeout_seconds: int
    sample_row_limit: int
    max_result_bytes: int | None

    @classmethod
    def from_task(cls, payload: SqlQueryTaskPayload, config: LimitsConfig) -> Self:
        return cls(
            query_timeout_seconds=min(
                payload.query_timeout_seconds,
                config.max_query_timeout_seconds,
            ),
            sample_row_limit=min(
                payload.sample_row_limit,
                config.max_sample_rows_returned,
            ),
            max_result_bytes=config.max_result_bytes,
        )
