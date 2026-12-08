from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.common.v1 import chalk_error_pb2 as _chalk_error_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class ExecutionPhase(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXECUTION_PHASE_UNSPECIFIED: _ClassVar[ExecutionPhase]
    EXECUTION_PHASE_PARSE: _ClassVar[ExecutionPhase]
    EXECUTION_PHASE_MAPPING: _ClassVar[ExecutionPhase]
    EXECUTION_PHASE_PERSISTENCE: _ClassVar[ExecutionPhase]
    EXECUTION_PHASE_AGGREGATION: _ClassVar[ExecutionPhase]
    EXECUTION_PHASE_SINK: _ClassVar[ExecutionPhase]

class StreamingMessageStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_MESSAGE_STATUS_UNSPECIFIED: _ClassVar[StreamingMessageStatus]
    STREAMING_MESSAGE_STATUS_PARSE_FAILED: _ClassVar[StreamingMessageStatus]
    STREAMING_MESSAGE_STATUS_PARSE_SKIPPED: _ClassVar[StreamingMessageStatus]
    STREAMING_MESSAGE_STATUS_FAILED: _ClassVar[StreamingMessageStatus]
    STREAMING_MESSAGE_STATUS_SUCCESS: _ClassVar[StreamingMessageStatus]
    STREAMING_MESSAGE_STATUS_DUPLICATE_SKIPPED: _ClassVar[StreamingMessageStatus]

class TestStreamResolverStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    TEST_STREAM_RESOLVER_STATUS_UNSPECIFIED: _ClassVar[TestStreamResolverStatus]
    TEST_STREAM_RESOLVER_STATUS_SUCCESS: _ClassVar[TestStreamResolverStatus]
    TEST_STREAM_RESOLVER_STATUS_FAILURE: _ClassVar[TestStreamResolverStatus]

EXECUTION_PHASE_UNSPECIFIED: ExecutionPhase
EXECUTION_PHASE_PARSE: ExecutionPhase
EXECUTION_PHASE_MAPPING: ExecutionPhase
EXECUTION_PHASE_PERSISTENCE: ExecutionPhase
EXECUTION_PHASE_AGGREGATION: ExecutionPhase
EXECUTION_PHASE_SINK: ExecutionPhase
STREAMING_MESSAGE_STATUS_UNSPECIFIED: StreamingMessageStatus
STREAMING_MESSAGE_STATUS_PARSE_FAILED: StreamingMessageStatus
STREAMING_MESSAGE_STATUS_PARSE_SKIPPED: StreamingMessageStatus
STREAMING_MESSAGE_STATUS_FAILED: StreamingMessageStatus
STREAMING_MESSAGE_STATUS_SUCCESS: StreamingMessageStatus
STREAMING_MESSAGE_STATUS_DUPLICATE_SKIPPED: StreamingMessageStatus
TEST_STREAM_RESOLVER_STATUS_UNSPECIFIED: TestStreamResolverStatus
TEST_STREAM_RESOLVER_STATUS_SUCCESS: TestStreamResolverStatus
TEST_STREAM_RESOLVER_STATUS_FAILURE: TestStreamResolverStatus

class StreamingError(_message.Message):
    __slots__ = ("error", "phase", "operation_id", "row_index")
    ERROR_FIELD_NUMBER: _ClassVar[int]
    PHASE_FIELD_NUMBER: _ClassVar[int]
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    ROW_INDEX_FIELD_NUMBER: _ClassVar[int]
    error: _chalk_error_pb2.ChalkError
    phase: ExecutionPhase
    operation_id: str
    row_index: int
    def __init__(
        self,
        error: _Optional[_Union[_chalk_error_pb2.ChalkError, _Mapping]] = ...,
        phase: _Optional[_Union[ExecutionPhase, str]] = ...,
        operation_id: _Optional[str] = ...,
        row_index: _Optional[int] = ...,
    ) -> None: ...

class StreamingLoggerConfig(_message.Message):
    __slots__ = ("sample_pct", "sample_pct_failure", "sample_pct_skipped", "aggregate_sample_pct", "sample_pct_success")
    SAMPLE_PCT_FIELD_NUMBER: _ClassVar[int]
    SAMPLE_PCT_FAILURE_FIELD_NUMBER: _ClassVar[int]
    SAMPLE_PCT_SKIPPED_FIELD_NUMBER: _ClassVar[int]
    AGGREGATE_SAMPLE_PCT_FIELD_NUMBER: _ClassVar[int]
    SAMPLE_PCT_SUCCESS_FIELD_NUMBER: _ClassVar[int]
    sample_pct: float
    sample_pct_failure: float
    sample_pct_skipped: float
    aggregate_sample_pct: float
    sample_pct_success: float
    def __init__(
        self,
        sample_pct: _Optional[float] = ...,
        sample_pct_failure: _Optional[float] = ...,
        sample_pct_skipped: _Optional[float] = ...,
        aggregate_sample_pct: _Optional[float] = ...,
        sample_pct_success: _Optional[float] = ...,
    ) -> None: ...

class SqlStreamingPipeline(_message.Message):
    __slots__ = ("id", "version", "select_sql", "source", "topic")
    ID_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    SELECT_SQL_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    TOPIC_FIELD_NUMBER: _ClassVar[int]
    id: str
    version: int
    select_sql: str
    source: str
    topic: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        version: _Optional[int] = ...,
        select_sql: _Optional[str] = ...,
        source: _Optional[str] = ...,
        topic: _Optional[str] = ...,
    ) -> None: ...

class SimpleStreamingUnaryInvokeRequest(_message.Message):
    __slots__ = ("streaming_resolver_fqn", "input_data", "operation_id", "debug", "logger_config", "sql_pipeline")
    STREAMING_RESOLVER_FQN_FIELD_NUMBER: _ClassVar[int]
    INPUT_DATA_FIELD_NUMBER: _ClassVar[int]
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    DEBUG_FIELD_NUMBER: _ClassVar[int]
    LOGGER_CONFIG_FIELD_NUMBER: _ClassVar[int]
    SQL_PIPELINE_FIELD_NUMBER: _ClassVar[int]
    streaming_resolver_fqn: str
    input_data: bytes
    operation_id: str
    debug: bool
    logger_config: StreamingLoggerConfig
    sql_pipeline: SqlStreamingPipeline
    def __init__(
        self,
        streaming_resolver_fqn: _Optional[str] = ...,
        input_data: _Optional[bytes] = ...,
        operation_id: _Optional[str] = ...,
        debug: bool = ...,
        logger_config: _Optional[_Union[StreamingLoggerConfig, _Mapping]] = ...,
        sql_pipeline: _Optional[_Union[SqlStreamingPipeline, _Mapping]] = ...,
    ) -> None: ...

class SimpleStreamingUnaryInvokeResponse(_message.Message):
    __slots__ = (
        "num_rows_succeed",
        "num_rows_failed",
        "num_rows_skipped",
        "error",
        "output_data",
        "execution_errors",
        "row_statuses",
    )
    NUM_ROWS_SUCCEED_FIELD_NUMBER: _ClassVar[int]
    NUM_ROWS_FAILED_FIELD_NUMBER: _ClassVar[int]
    NUM_ROWS_SKIPPED_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_DATA_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_ERRORS_FIELD_NUMBER: _ClassVar[int]
    ROW_STATUSES_FIELD_NUMBER: _ClassVar[int]
    num_rows_succeed: int
    num_rows_failed: int
    num_rows_skipped: int
    error: _chalk_error_pb2.ChalkError
    output_data: bytes
    execution_errors: _containers.RepeatedCompositeFieldContainer[StreamingError]
    row_statuses: _containers.RepeatedScalarFieldContainer[StreamingMessageStatus]
    def __init__(
        self,
        num_rows_succeed: _Optional[int] = ...,
        num_rows_failed: _Optional[int] = ...,
        num_rows_skipped: _Optional[int] = ...,
        error: _Optional[_Union[_chalk_error_pb2.ChalkError, _Mapping]] = ...,
        output_data: _Optional[bytes] = ...,
        execution_errors: _Optional[_Iterable[_Union[StreamingError, _Mapping]]] = ...,
        row_statuses: _Optional[_Iterable[_Union[StreamingMessageStatus, str]]] = ...,
    ) -> None: ...

class TestStreamingResolverRequest(_message.Message):
    __slots__ = ("resolver_fqn", "static_stream_resolver_b64", "input_data", "operation_id", "debug")
    RESOLVER_FQN_FIELD_NUMBER: _ClassVar[int]
    STATIC_STREAM_RESOLVER_B64_FIELD_NUMBER: _ClassVar[int]
    INPUT_DATA_FIELD_NUMBER: _ClassVar[int]
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    DEBUG_FIELD_NUMBER: _ClassVar[int]
    resolver_fqn: str
    static_stream_resolver_b64: str
    input_data: bytes
    operation_id: str
    debug: bool
    def __init__(
        self,
        resolver_fqn: _Optional[str] = ...,
        static_stream_resolver_b64: _Optional[str] = ...,
        input_data: _Optional[bytes] = ...,
        operation_id: _Optional[str] = ...,
        debug: bool = ...,
    ) -> None: ...

class TestStreamingResolverResponse(_message.Message):
    __slots__ = ("status", "data_uri", "errors", "message")
    STATUS_FIELD_NUMBER: _ClassVar[int]
    DATA_URI_FIELD_NUMBER: _ClassVar[int]
    ERRORS_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    status: TestStreamResolverStatus
    data_uri: str
    errors: _containers.RepeatedCompositeFieldContainer[_chalk_error_pb2.ChalkError]
    message: str
    def __init__(
        self,
        status: _Optional[_Union[TestStreamResolverStatus, str]] = ...,
        data_uri: _Optional[str] = ...,
        errors: _Optional[_Iterable[_Union[_chalk_error_pb2.ChalkError, _Mapping]]] = ...,
        message: _Optional[str] = ...,
    ) -> None: ...
