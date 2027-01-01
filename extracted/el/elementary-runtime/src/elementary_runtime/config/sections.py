from typing import Annotated

from pydantic import Field, HttpUrl, TypeAdapter

from elementary_runtime.config.base import ConfigModel
from elementary_runtime.config.secrets import FileBackedSecret
from elementary_runtime.protocol import DisplayName, InstanceIdPrefix
from elementary_runtime.protocol.limits import (
    MAX_AVAILABLE_SLOTS,
    MAX_QUERY_TIMEOUT_SECONDS,
    MAX_SAMPLE_ROW_LIMIT,
)

DEFAULT_API_URL = "https://prod.api.elementary-data.com/runtime/v1"
_DEFAULT_API_URL = TypeAdapter(HttpUrl).validate_python(DEFAULT_API_URL)
DEFAULT_MAX_QUERY_TIMEOUT_SECONDS = 300
DEFAULT_MAX_RESULT_BYTES = 10_485_760
DEFAULT_MAX_SAMPLE_ROWS_RETURNED = 1000
DEFAULT_MAX_CONCURRENT_TASKS = 8
DEFAULT_HEARTBEAT_INTERVAL_SECONDS = 30

MAX_QUERY_TIMEOUT_SECONDS_LIMIT = MAX_QUERY_TIMEOUT_SECONDS
MAX_RESULT_BYTES_LIMIT = 1_073_741_824
MAX_SAMPLE_ROWS_RETURNED_LIMIT = MAX_SAMPLE_ROW_LIMIT
MAX_CONCURRENT_TASKS_LIMIT = MAX_AVAILABLE_SLOTS
HEARTBEAT_INTERVAL_SECONDS_LIMIT = 3_600


class CloudConfig(ConfigModel):
    api_url: Annotated[HttpUrl, Field(description="Elementary Cloud runtime API")] = (
        _DEFAULT_API_URL
    )
    token: FileBackedSecret


class InstanceConfig(ConfigModel):
    id_prefix: Annotated[
        InstanceIdPrefix | None,
        Field(description="prepended to the generated instance id"),
    ] = None
    display_name: DisplayName | None = None


class LimitsConfig(ConfigModel):
    max_query_timeout_seconds: Annotated[
        int, Field(ge=1, le=MAX_QUERY_TIMEOUT_SECONDS_LIMIT)
    ] = DEFAULT_MAX_QUERY_TIMEOUT_SECONDS
    max_result_bytes: Annotated[
        int,
        Field(
            ge=1,
            le=MAX_RESULT_BYTES_LIMIT,
            description="encoded sample rows sent to Cloud",
        ),
    ] = DEFAULT_MAX_RESULT_BYTES
    max_sample_rows_returned: Annotated[
        int,
        Field(
            ge=0,
            le=MAX_SAMPLE_ROWS_RETURNED_LIMIT,
            description="rows included in the result sample",
        ),
    ] = DEFAULT_MAX_SAMPLE_ROWS_RETURNED


class ConcurrencyConfig(ConfigModel):
    max_concurrent_tasks: Annotated[int, Field(ge=1, le=MAX_CONCURRENT_TASKS_LIMIT)] = (
        DEFAULT_MAX_CONCURRENT_TASKS
    )
    heartbeat_interval_seconds: Annotated[
        int, Field(ge=1, le=HEARTBEAT_INTERVAL_SECONDS_LIMIT)
    ] = DEFAULT_HEARTBEAT_INTERVAL_SECONDS
