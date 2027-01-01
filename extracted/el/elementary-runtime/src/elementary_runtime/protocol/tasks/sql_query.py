from typing import Annotated, Self

from pydantic import AfterValidator, Field, JsonValue, model_validator

from elementary_runtime.common.validators import require_unique_attr
from elementary_runtime.protocol.base import (
    IdStr,
    NonEmptyStr,
    ProtocolEnum,
    ProtocolModel,
    QueryTag,
)
from elementary_runtime.protocol.errors import TaskErrorDetail
from elementary_runtime.protocol.limits import (
    MAX_QUERY_TAGS,
    MAX_QUERY_TIMEOUT_SECONDS,
    MAX_SAMPLE_COLUMNS,
    MAX_SAMPLE_ROW_LIMIT,
    MAX_SAMPLE_ROWS,
)


class SqlExecutionStatus(ProtocolEnum):
    COMPLETED = "completed"
    SQL_VALIDATION_FAILED = "sql_validation_failed"
    QUERY_ERROR = "query_error"
    QUERY_TIMEOUT = "query_timeout"
    PERMISSION_DENIED = "permission_denied"
    TIMEOUT_NOT_SUPPORTED = "timeout_not_supported"
    RESULT_LIMIT_EXCEEDED = "result_limit_exceeded"
    CONNECTION_ERROR = "connection_error"


class SampleColumnType(ProtocolEnum):
    STR = "str"
    INT = "int"
    FLOAT = "float"
    BOOL = "bool"
    DATE = "date"
    TIMESTAMP = "timestamp"


class SampleHeader(ProtocolModel):
    id: IdStr
    display_name: NonEmptyStr
    type: SampleColumnType


class ResultSample(ProtocolModel):
    headers: Annotated[
        list[SampleHeader],
        Field(max_length=MAX_SAMPLE_COLUMNS),
        AfterValidator(require_unique_attr("id")),
    ]
    rows: Annotated[list[dict[str, JsonValue]], Field(max_length=MAX_SAMPLE_ROWS)]

    @model_validator(mode="after")
    def rows_match_headers(self) -> Self:
        expected = {header.id for header in self.headers}
        for index, row in enumerate(self.rows):
            if set(row) != expected:
                raise ValueError(f"row {index} keys must equal the header ids")
        return self


class SqlQueryTaskPayload(ProtocolModel):
    sql: Annotated[str, Field(min_length=1)]
    query_timeout_seconds: Annotated[int, Field(ge=1, le=MAX_QUERY_TIMEOUT_SECONDS)]
    sample_row_limit: Annotated[int, Field(ge=0, le=MAX_SAMPLE_ROW_LIMIT)]
    tags: dict[QueryTag, QueryTag] = Field(
        default_factory=dict,
        max_length=MAX_QUERY_TAGS,
    )


class SqlQueryResultPayload(ProtocolModel):
    execution_status: SqlExecutionStatus
    row_count: Annotated[int, Field(ge=0)] | None
    sample: ResultSample | None
    error: TaskErrorDetail | None

    @model_validator(mode="after")
    def status_fields_are_consistent(self) -> Self:
        if self.execution_status is SqlExecutionStatus.COMPLETED:
            if self.row_count is None:
                raise ValueError(
                    "row_count is required when execution_status is completed"
                )
            if self.error is not None:
                raise ValueError(
                    "error must be null when execution_status is completed"
                )
            if self.sample is not None and len(self.sample.rows) > self.row_count:
                raise ValueError("sample cannot contain more rows than row_count")
        else:
            if self.error is None:
                raise ValueError(
                    "error is required when execution_status is not completed"
                )
            if self.row_count is not None:
                raise ValueError(
                    "row_count must be null when execution_status is not completed"
                )
            if self.sample is not None:
                raise ValueError(
                    "sample must be null when execution_status is not completed"
                )
        return self
