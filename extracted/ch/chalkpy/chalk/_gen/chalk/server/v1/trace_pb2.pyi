from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.chart.v1 import densetimeserieschart_pb2 as _densetimeserieschart_pb2
from chalk._gen.chalk.searchaggregates.v1 import aggregation_pb2 as _aggregation_pb2
from chalk._gen.chalk.utils.v1 import filter_pb2 as _filter_pb2
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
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

class ChalkStatusCode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CHALK_STATUS_CODE_UNSPECIFIED: _ClassVar[ChalkStatusCode]
    CHALK_STATUS_CODE_OK: _ClassVar[ChalkStatusCode]
    CHALK_STATUS_CODE_ERROR: _ClassVar[ChalkStatusCode]

class ChalkSpanKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CHALK_SPAN_KIND_UNSPECIFIED: _ClassVar[ChalkSpanKind]
    CHALK_SPAN_KIND_SERVER: _ClassVar[ChalkSpanKind]
    CHALK_SPAN_KIND_CLIENT: _ClassVar[ChalkSpanKind]
    CHALK_SPAN_KIND_PRODUCER: _ClassVar[ChalkSpanKind]
    CHALK_SPAN_KIND_CONSUMER: _ClassVar[ChalkSpanKind]
    CHALK_SPAN_KIND_INTERNAL: _ClassVar[ChalkSpanKind]

class SpanFacetType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SPAN_FACET_TYPE_UNSPECIFIED: _ClassVar[SpanFacetType]
    SPAN_FACET_TYPE_LIST: _ClassVar[SpanFacetType]
    SPAN_FACET_TYPE_RANGE: _ClassVar[SpanFacetType]
    SPAN_FACET_TYPE_TEXT: _ClassVar[SpanFacetType]
    SPAN_FACET_TYPE_ID: _ClassVar[SpanFacetType]

CHALK_STATUS_CODE_UNSPECIFIED: ChalkStatusCode
CHALK_STATUS_CODE_OK: ChalkStatusCode
CHALK_STATUS_CODE_ERROR: ChalkStatusCode
CHALK_SPAN_KIND_UNSPECIFIED: ChalkSpanKind
CHALK_SPAN_KIND_SERVER: ChalkSpanKind
CHALK_SPAN_KIND_CLIENT: ChalkSpanKind
CHALK_SPAN_KIND_PRODUCER: ChalkSpanKind
CHALK_SPAN_KIND_CONSUMER: ChalkSpanKind
CHALK_SPAN_KIND_INTERNAL: ChalkSpanKind
SPAN_FACET_TYPE_UNSPECIFIED: SpanFacetType
SPAN_FACET_TYPE_LIST: SpanFacetType
SPAN_FACET_TYPE_RANGE: SpanFacetType
SPAN_FACET_TYPE_TEXT: SpanFacetType
SPAN_FACET_TYPE_ID: SpanFacetType

class ChalkSpan(_message.Message):
    __slots__ = (
        "span_id",
        "trace_id",
        "parent_span_id",
        "operation_name",
        "start_time",
        "end_time",
        "duration",
        "status",
        "attributes",
        "events",
        "links",
        "kind",
        "resource_attributes",
    )
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class ResourceAttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    OPERATION_NAME_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    DURATION_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    EVENTS_FIELD_NUMBER: _ClassVar[int]
    LINKS_FIELD_NUMBER: _ClassVar[int]
    KIND_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    span_id: str
    trace_id: str
    parent_span_id: str
    operation_name: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    duration: _duration_pb2.Duration
    status: ChalkSpanStatus
    attributes: _containers.ScalarMap[str, str]
    events: _containers.RepeatedCompositeFieldContainer[ChalkSpanEvent]
    links: _containers.RepeatedCompositeFieldContainer[ChalkSpanLink]
    kind: ChalkSpanKind
    resource_attributes: _containers.ScalarMap[str, str]
    def __init__(
        self,
        span_id: _Optional[str] = ...,
        trace_id: _Optional[str] = ...,
        parent_span_id: _Optional[str] = ...,
        operation_name: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        status: _Optional[_Union[ChalkSpanStatus, _Mapping]] = ...,
        attributes: _Optional[_Mapping[str, str]] = ...,
        events: _Optional[_Iterable[_Union[ChalkSpanEvent, _Mapping]]] = ...,
        links: _Optional[_Iterable[_Union[ChalkSpanLink, _Mapping]]] = ...,
        kind: _Optional[_Union[ChalkSpanKind, str]] = ...,
        resource_attributes: _Optional[_Mapping[str, str]] = ...,
    ) -> None: ...

class ChalkSpanStatus(_message.Message):
    __slots__ = ("code", "description")
    CODE_FIELD_NUMBER: _ClassVar[int]
    DESCRIPTION_FIELD_NUMBER: _ClassVar[int]
    code: ChalkStatusCode
    description: str
    def __init__(
        self, code: _Optional[_Union[ChalkStatusCode, str]] = ..., description: _Optional[str] = ...
    ) -> None: ...

class ChalkSpanEvent(_message.Message):
    __slots__ = ("name", "timestamp", "attributes")
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    NAME_FIELD_NUMBER: _ClassVar[int]
    TIMESTAMP_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    name: str
    timestamp: _timestamp_pb2.Timestamp
    attributes: _containers.ScalarMap[str, str]
    def __init__(
        self,
        name: _Optional[str] = ...,
        timestamp: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        attributes: _Optional[_Mapping[str, str]] = ...,
    ) -> None: ...

class ChalkSpanLink(_message.Message):
    __slots__ = ("trace_id", "span_id", "attributes")
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    trace_id: str
    span_id: str
    attributes: _containers.ScalarMap[str, str]
    def __init__(
        self,
        trace_id: _Optional[str] = ...,
        span_id: _Optional[str] = ...,
        attributes: _Optional[_Mapping[str, str]] = ...,
    ) -> None: ...

class ChalkTrace(_message.Message):
    __slots__ = ("trace_id", "spans", "root_span_id", "service_name", "resource_attributes")
    class ResourceAttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    SPANS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    trace_id: str
    spans: _containers.RepeatedCompositeFieldContainer[ChalkSpan]
    root_span_id: str
    service_name: str
    resource_attributes: _containers.ScalarMap[str, str]
    def __init__(
        self,
        trace_id: _Optional[str] = ...,
        spans: _Optional[_Iterable[_Union[ChalkSpan, _Mapping]]] = ...,
        root_span_id: _Optional[str] = ...,
        service_name: _Optional[str] = ...,
        resource_attributes: _Optional[_Mapping[str, str]] = ...,
    ) -> None: ...

class ChalkTraceSummaryRootSpan(_message.Message):
    __slots__ = ("span_id", "attributes", "resource_attributes", "span_name")
    class AttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    class ResourceAttributesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_ATTRIBUTES_FIELD_NUMBER: _ClassVar[int]
    SPAN_NAME_FIELD_NUMBER: _ClassVar[int]
    span_id: str
    attributes: _containers.ScalarMap[str, str]
    resource_attributes: _containers.ScalarMap[str, str]
    span_name: str
    def __init__(
        self,
        span_id: _Optional[str] = ...,
        attributes: _Optional[_Mapping[str, str]] = ...,
        resource_attributes: _Optional[_Mapping[str, str]] = ...,
        span_name: _Optional[str] = ...,
    ) -> None: ...

class ChalkTraceSummary(_message.Message):
    __slots__ = (
        "trace_id",
        "start_time",
        "end_time",
        "duration",
        "root_spans",
        "span_count",
        "root_span_names",
        "session_id",
        "principal_id",
        "principal_display_name",
    )
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    DURATION_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPANS_FIELD_NUMBER: _ClassVar[int]
    SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_NAMES_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    PRINCIPAL_ID_FIELD_NUMBER: _ClassVar[int]
    PRINCIPAL_DISPLAY_NAME_FIELD_NUMBER: _ClassVar[int]
    trace_id: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    duration: _duration_pb2.Duration
    root_spans: _containers.RepeatedCompositeFieldContainer[ChalkTraceSummaryRootSpan]
    span_count: int
    root_span_names: _containers.RepeatedScalarFieldContainer[str]
    session_id: str
    principal_id: str
    principal_display_name: str
    def __init__(
        self,
        trace_id: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        root_spans: _Optional[_Iterable[_Union[ChalkTraceSummaryRootSpan, _Mapping]]] = ...,
        span_count: _Optional[int] = ...,
        root_span_names: _Optional[_Iterable[str]] = ...,
        session_id: _Optional[str] = ...,
        principal_id: _Optional[str] = ...,
        principal_display_name: _Optional[str] = ...,
    ) -> None: ...

class ChalkSessionSummary(_message.Message):
    __slots__ = (
        "session_id",
        "start_time",
        "end_time",
        "duration",
        "trace_count",
        "span_count",
        "first_root_span_name",
        "llm_call_count",
        "tool_call_count",
        "token_count",
        "estimated_cost_usd",
        "llm_duration",
        "input_preview",
        "output_preview",
        "principal_id",
        "principal_display_name",
    )
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    DURATION_FIELD_NUMBER: _ClassVar[int]
    TRACE_COUNT_FIELD_NUMBER: _ClassVar[int]
    SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    FIRST_ROOT_SPAN_NAME_FIELD_NUMBER: _ClassVar[int]
    LLM_CALL_COUNT_FIELD_NUMBER: _ClassVar[int]
    TOOL_CALL_COUNT_FIELD_NUMBER: _ClassVar[int]
    TOKEN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ESTIMATED_COST_USD_FIELD_NUMBER: _ClassVar[int]
    LLM_DURATION_FIELD_NUMBER: _ClassVar[int]
    INPUT_PREVIEW_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_PREVIEW_FIELD_NUMBER: _ClassVar[int]
    PRINCIPAL_ID_FIELD_NUMBER: _ClassVar[int]
    PRINCIPAL_DISPLAY_NAME_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    duration: _duration_pb2.Duration
    trace_count: int
    span_count: int
    first_root_span_name: str
    llm_call_count: int
    tool_call_count: int
    token_count: int
    estimated_cost_usd: float
    llm_duration: _duration_pb2.Duration
    input_preview: str
    output_preview: str
    principal_id: str
    principal_display_name: str
    def __init__(
        self,
        session_id: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        trace_count: _Optional[int] = ...,
        span_count: _Optional[int] = ...,
        first_root_span_name: _Optional[str] = ...,
        llm_call_count: _Optional[int] = ...,
        tool_call_count: _Optional[int] = ...,
        token_count: _Optional[int] = ...,
        estimated_cost_usd: _Optional[float] = ...,
        llm_duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        input_preview: _Optional[str] = ...,
        output_preview: _Optional[str] = ...,
        principal_id: _Optional[str] = ...,
        principal_display_name: _Optional[str] = ...,
    ) -> None: ...

class TraceCallGraphAiInfo(_message.Message):
    __slots__ = ("prompt_tokens", "completion_tokens", "total_tokens")
    PROMPT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    COMPLETION_TOKENS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_TOKENS_FIELD_NUMBER: _ClassVar[int]
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    def __init__(
        self,
        prompt_tokens: _Optional[int] = ...,
        completion_tokens: _Optional[int] = ...,
        total_tokens: _Optional[int] = ...,
    ) -> None: ...

class TraceCallGraphDatabaseInfo(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class TraceCallGraphOperationInfo(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class TraceCallGraphRemoteFunctionInfo(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class TraceCallGraphServiceInfo(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class TraceCallGraphNode(_message.Message):
    __slots__ = (
        "id",
        "label",
        "category_label",
        "span_count",
        "trace_count",
        "error_count",
        "total_duration_us",
        "duration_share",
        "ai",
        "database",
        "operation",
        "remote_function",
        "service",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    LABEL_FIELD_NUMBER: _ClassVar[int]
    CATEGORY_LABEL_FIELD_NUMBER: _ClassVar[int]
    SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    TRACE_COUNT_FIELD_NUMBER: _ClassVar[int]
    ERROR_COUNT_FIELD_NUMBER: _ClassVar[int]
    TOTAL_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    DURATION_SHARE_FIELD_NUMBER: _ClassVar[int]
    AI_FIELD_NUMBER: _ClassVar[int]
    DATABASE_FIELD_NUMBER: _ClassVar[int]
    OPERATION_FIELD_NUMBER: _ClassVar[int]
    REMOTE_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    SERVICE_FIELD_NUMBER: _ClassVar[int]
    id: str
    label: str
    category_label: str
    span_count: int
    trace_count: int
    error_count: int
    total_duration_us: int
    duration_share: float
    ai: TraceCallGraphAiInfo
    database: TraceCallGraphDatabaseInfo
    operation: TraceCallGraphOperationInfo
    remote_function: TraceCallGraphRemoteFunctionInfo
    service: TraceCallGraphServiceInfo
    def __init__(
        self,
        id: _Optional[str] = ...,
        label: _Optional[str] = ...,
        category_label: _Optional[str] = ...,
        span_count: _Optional[int] = ...,
        trace_count: _Optional[int] = ...,
        error_count: _Optional[int] = ...,
        total_duration_us: _Optional[int] = ...,
        duration_share: _Optional[float] = ...,
        ai: _Optional[_Union[TraceCallGraphAiInfo, _Mapping]] = ...,
        database: _Optional[_Union[TraceCallGraphDatabaseInfo, _Mapping]] = ...,
        operation: _Optional[_Union[TraceCallGraphOperationInfo, _Mapping]] = ...,
        remote_function: _Optional[_Union[TraceCallGraphRemoteFunctionInfo, _Mapping]] = ...,
        service: _Optional[_Union[TraceCallGraphServiceInfo, _Mapping]] = ...,
    ) -> None: ...

class TraceCallGraphEdge(_message.Message):
    __slots__ = (
        "id",
        "source_id",
        "target_id",
        "span_count",
        "trace_count",
        "error_count",
        "total_duration_us",
        "duration_share",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    SOURCE_ID_FIELD_NUMBER: _ClassVar[int]
    TARGET_ID_FIELD_NUMBER: _ClassVar[int]
    SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    TRACE_COUNT_FIELD_NUMBER: _ClassVar[int]
    ERROR_COUNT_FIELD_NUMBER: _ClassVar[int]
    TOTAL_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    DURATION_SHARE_FIELD_NUMBER: _ClassVar[int]
    id: str
    source_id: str
    target_id: str
    span_count: int
    trace_count: int
    error_count: int
    total_duration_us: int
    duration_share: float
    def __init__(
        self,
        id: _Optional[str] = ...,
        source_id: _Optional[str] = ...,
        target_id: _Optional[str] = ...,
        span_count: _Optional[int] = ...,
        trace_count: _Optional[int] = ...,
        error_count: _Optional[int] = ...,
        total_duration_us: _Optional[int] = ...,
        duration_share: _Optional[float] = ...,
    ) -> None: ...

class TraceCallGraph(_message.Message):
    __slots__ = ("nodes", "edges", "matched_span_count", "matched_trace_count", "total_duration_us")
    NODES_FIELD_NUMBER: _ClassVar[int]
    EDGES_FIELD_NUMBER: _ClassVar[int]
    MATCHED_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    MATCHED_TRACE_COUNT_FIELD_NUMBER: _ClassVar[int]
    TOTAL_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    nodes: _containers.RepeatedCompositeFieldContainer[TraceCallGraphNode]
    edges: _containers.RepeatedCompositeFieldContainer[TraceCallGraphEdge]
    matched_span_count: int
    matched_trace_count: int
    total_duration_us: int
    def __init__(
        self,
        nodes: _Optional[_Iterable[_Union[TraceCallGraphNode, _Mapping]]] = ...,
        edges: _Optional[_Iterable[_Union[TraceCallGraphEdge, _Mapping]]] = ...,
        matched_span_count: _Optional[int] = ...,
        matched_trace_count: _Optional[int] = ...,
        total_duration_us: _Optional[int] = ...,
    ) -> None: ...

class GetTraceRequest(_message.Message):
    __slots__ = ("operation_id", "trace_id", "cluster_id", "include_content")
    OPERATION_ID_FIELD_NUMBER: _ClassVar[int]
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_CONTENT_FIELD_NUMBER: _ClassVar[int]
    operation_id: str
    trace_id: str
    cluster_id: str
    include_content: bool
    def __init__(
        self,
        operation_id: _Optional[str] = ...,
        trace_id: _Optional[str] = ...,
        cluster_id: _Optional[str] = ...,
        include_content: bool = ...,
    ) -> None: ...

class GetTraceResponse(_message.Message):
    __slots__ = ("trace",)
    TRACE_FIELD_NUMBER: _ClassVar[int]
    trace: ChalkTrace
    def __init__(self, trace: _Optional[_Union[ChalkTrace, _Mapping]] = ...) -> None: ...

class ListTraceRequest(_message.Message):
    __slots__ = ("start_time", "end_time", "limit", "service_name", "span_name", "page_token", "archived_only")
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    SPAN_NAME_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    ARCHIVED_ONLY_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    service_name: str
    span_name: str
    page_token: str
    archived_only: bool
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        service_name: _Optional[str] = ...,
        span_name: _Optional[str] = ...,
        page_token: _Optional[str] = ...,
        archived_only: bool = ...,
    ) -> None: ...

class ListTraceResponse(_message.Message):
    __slots__ = ("traces", "next_page_token")
    TRACES_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    traces: _containers.RepeatedCompositeFieldContainer[ChalkTrace]
    next_page_token: str
    def __init__(
        self, traces: _Optional[_Iterable[_Union[ChalkTrace, _Mapping]]] = ..., next_page_token: _Optional[str] = ...
    ) -> None: ...

class SearchTraceSummariesRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "limit",
        "page_token",
        "trace_ids",
        "min_duration_us",
        "max_duration_us",
        "root_span_ids",
        "root_span_attribute_filters",
        "root_span_resource_attribute_filters",
        "root_span_attribute_values",
        "root_span_resource_attribute_values",
        "min_span_count",
        "max_span_count",
        "root_span_names",
        "query",
        "session_ids",
        "archived_only",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    TRACE_IDS_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_IDS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    MIN_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    MAX_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_NAMES_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    SESSION_IDS_FIELD_NUMBER: _ClassVar[int]
    ARCHIVED_ONLY_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    page_token: str
    trace_ids: _containers.RepeatedScalarFieldContainer[str]
    min_duration_us: int
    max_duration_us: int
    root_span_ids: _containers.RepeatedScalarFieldContainer[str]
    root_span_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    root_span_resource_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    min_span_count: int
    max_span_count: int
    root_span_names: _containers.RepeatedScalarFieldContainer[str]
    query: str
    session_ids: _containers.RepeatedScalarFieldContainer[str]
    archived_only: bool
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        page_token: _Optional[str] = ...,
        trace_ids: _Optional[_Iterable[str]] = ...,
        min_duration_us: _Optional[int] = ...,
        max_duration_us: _Optional[int] = ...,
        root_span_ids: _Optional[_Iterable[str]] = ...,
        root_span_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_attribute_values: _Optional[_Iterable[str]] = ...,
        root_span_resource_attribute_values: _Optional[_Iterable[str]] = ...,
        min_span_count: _Optional[int] = ...,
        max_span_count: _Optional[int] = ...,
        root_span_names: _Optional[_Iterable[str]] = ...,
        query: _Optional[str] = ...,
        session_ids: _Optional[_Iterable[str]] = ...,
        archived_only: bool = ...,
    ) -> None: ...

class SearchTraceSummariesResponse(_message.Message):
    __slots__ = ("trace_summaries", "next_page_token")
    TRACE_SUMMARIES_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    trace_summaries: _containers.RepeatedCompositeFieldContainer[ChalkTraceSummary]
    next_page_token: str
    def __init__(
        self,
        trace_summaries: _Optional[_Iterable[_Union[ChalkTraceSummary, _Mapping]]] = ...,
        next_page_token: _Optional[str] = ...,
    ) -> None: ...

class SearchSessionsRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "limit",
        "page_token",
        "trace_ids",
        "min_duration_us",
        "max_duration_us",
        "root_span_ids",
        "root_span_attribute_filters",
        "root_span_resource_attribute_filters",
        "root_span_attribute_values",
        "root_span_resource_attribute_values",
        "min_span_count",
        "max_span_count",
        "root_span_names",
        "query",
        "session_ids",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    TRACE_IDS_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_IDS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    MIN_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    MAX_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_NAMES_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    SESSION_IDS_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    page_token: str
    trace_ids: _containers.RepeatedScalarFieldContainer[str]
    min_duration_us: int
    max_duration_us: int
    root_span_ids: _containers.RepeatedScalarFieldContainer[str]
    root_span_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    root_span_resource_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    min_span_count: int
    max_span_count: int
    root_span_names: _containers.RepeatedScalarFieldContainer[str]
    query: str
    session_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        page_token: _Optional[str] = ...,
        trace_ids: _Optional[_Iterable[str]] = ...,
        min_duration_us: _Optional[int] = ...,
        max_duration_us: _Optional[int] = ...,
        root_span_ids: _Optional[_Iterable[str]] = ...,
        root_span_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_attribute_values: _Optional[_Iterable[str]] = ...,
        root_span_resource_attribute_values: _Optional[_Iterable[str]] = ...,
        min_span_count: _Optional[int] = ...,
        max_span_count: _Optional[int] = ...,
        root_span_names: _Optional[_Iterable[str]] = ...,
        query: _Optional[str] = ...,
        session_ids: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class SearchSessionsResponse(_message.Message):
    __slots__ = ("sessions", "next_page_token")
    SESSIONS_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    sessions: _containers.RepeatedCompositeFieldContainer[ChalkSessionSummary]
    next_page_token: str
    def __init__(
        self,
        sessions: _Optional[_Iterable[_Union[ChalkSessionSummary, _Mapping]]] = ...,
        next_page_token: _Optional[str] = ...,
    ) -> None: ...

class ListSessionAggregatedRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "window_period",
        "trace_ids",
        "min_duration_us",
        "max_duration_us",
        "root_span_ids",
        "root_span_attribute_filters",
        "root_span_resource_attribute_filters",
        "root_span_attribute_values",
        "root_span_resource_attribute_values",
        "min_span_count",
        "max_span_count",
        "root_span_names",
        "query",
        "session_ids",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    WINDOW_PERIOD_FIELD_NUMBER: _ClassVar[int]
    TRACE_IDS_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_IDS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    MIN_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    MAX_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_NAMES_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    SESSION_IDS_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    window_period: _duration_pb2.Duration
    trace_ids: _containers.RepeatedScalarFieldContainer[str]
    min_duration_us: int
    max_duration_us: int
    root_span_ids: _containers.RepeatedScalarFieldContainer[str]
    root_span_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    root_span_resource_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    min_span_count: int
    max_span_count: int
    root_span_names: _containers.RepeatedScalarFieldContainer[str]
    query: str
    session_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        window_period: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        trace_ids: _Optional[_Iterable[str]] = ...,
        min_duration_us: _Optional[int] = ...,
        max_duration_us: _Optional[int] = ...,
        root_span_ids: _Optional[_Iterable[str]] = ...,
        root_span_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_attribute_values: _Optional[_Iterable[str]] = ...,
        root_span_resource_attribute_values: _Optional[_Iterable[str]] = ...,
        min_span_count: _Optional[int] = ...,
        max_span_count: _Optional[int] = ...,
        root_span_names: _Optional[_Iterable[str]] = ...,
        query: _Optional[str] = ...,
        session_ids: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class ListSessionAggregatedResponse(_message.Message):
    __slots__ = ("chart",)
    CHART_FIELD_NUMBER: _ClassVar[int]
    chart: _densetimeserieschart_pb2.DenseTimeSeriesChart
    def __init__(
        self, chart: _Optional[_Union[_densetimeserieschart_pb2.DenseTimeSeriesChart, _Mapping]] = ...
    ) -> None: ...

class ListTraceAggregatedRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "window_period",
        "trace_ids",
        "min_duration_us",
        "max_duration_us",
        "root_span_ids",
        "root_span_attribute_filters",
        "root_span_resource_attribute_filters",
        "root_span_attribute_values",
        "root_span_resource_attribute_values",
        "min_span_count",
        "max_span_count",
        "root_span_names",
        "query",
        "session_ids",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    WINDOW_PERIOD_FIELD_NUMBER: _ClassVar[int]
    TRACE_IDS_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_IDS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_RESOURCE_ATTRIBUTE_VALUES_FIELD_NUMBER: _ClassVar[int]
    MIN_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    MAX_SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ROOT_SPAN_NAMES_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    SESSION_IDS_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    window_period: _duration_pb2.Duration
    trace_ids: _containers.RepeatedScalarFieldContainer[str]
    min_duration_us: int
    max_duration_us: int
    root_span_ids: _containers.RepeatedScalarFieldContainer[str]
    root_span_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    root_span_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    root_span_resource_attribute_values: _containers.RepeatedScalarFieldContainer[str]
    min_span_count: int
    max_span_count: int
    root_span_names: _containers.RepeatedScalarFieldContainer[str]
    query: str
    session_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        window_period: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        trace_ids: _Optional[_Iterable[str]] = ...,
        min_duration_us: _Optional[int] = ...,
        max_duration_us: _Optional[int] = ...,
        root_span_ids: _Optional[_Iterable[str]] = ...,
        root_span_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        root_span_attribute_values: _Optional[_Iterable[str]] = ...,
        root_span_resource_attribute_values: _Optional[_Iterable[str]] = ...,
        min_span_count: _Optional[int] = ...,
        max_span_count: _Optional[int] = ...,
        root_span_names: _Optional[_Iterable[str]] = ...,
        query: _Optional[str] = ...,
        session_ids: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class ListTraceAggregatedResponse(_message.Message):
    __slots__ = ("chart",)
    CHART_FIELD_NUMBER: _ClassVar[int]
    chart: _densetimeserieschart_pb2.DenseTimeSeriesChart
    def __init__(
        self, chart: _Optional[_Union[_densetimeserieschart_pb2.DenseTimeSeriesChart, _Mapping]] = ...
    ) -> None: ...

class GetTraceCallGraphRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "limit",
        "function_name",
        "attribute_filters",
        "resource_attribute_filters",
        "cursor",
        "query",
        "cluster_id",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    function_name: str
    attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    cursor: str
    query: str
    cluster_id: str
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        function_name: _Optional[str] = ...,
        attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        cursor: _Optional[str] = ...,
        query: _Optional[str] = ...,
        cluster_id: _Optional[str] = ...,
    ) -> None: ...

class GetTraceCallGraphResponse(_message.Message):
    __slots__ = ("call_graph", "next_cursor")
    CALL_GRAPH_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    call_graph: TraceCallGraph
    next_cursor: str
    def __init__(
        self, call_graph: _Optional[_Union[TraceCallGraph, _Mapping]] = ..., next_cursor: _Optional[str] = ...
    ) -> None: ...

class GetSpanRequest(_message.Message):
    __slots__ = ("span_id", "trace_id", "include_content")
    SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_CONTENT_FIELD_NUMBER: _ClassVar[int]
    span_id: str
    trace_id: str
    include_content: bool
    def __init__(
        self, span_id: _Optional[str] = ..., trace_id: _Optional[str] = ..., include_content: bool = ...
    ) -> None: ...

class GetSpanResponse(_message.Message):
    __slots__ = ("span",)
    SPAN_FIELD_NUMBER: _ClassVar[int]
    span: ChalkSpan
    def __init__(self, span: _Optional[_Union[ChalkSpan, _Mapping]] = ...) -> None: ...

class AttributeFilter(_message.Message):
    __slots__ = ("key", "value")
    KEY_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    key: str
    value: str
    def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

class ListSpanRequest(_message.Message):
    __slots__ = (
        "trace_id",
        "start_time",
        "end_time",
        "limit",
        "page_token",
        "parent_span_id",
        "operation_name",
        "service_name",
        "status_code",
        "min_duration_us",
        "max_duration_us",
        "attribute_filters",
        "span_kind",
        "resource_attribute_filters",
        "query",
        "cluster_id",
    )
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    PARENT_SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    OPERATION_NAME_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_US_FIELD_NUMBER: _ClassVar[int]
    ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    SPAN_KIND_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_ATTRIBUTE_FILTERS_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    trace_id: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    page_token: str
    parent_span_id: str
    operation_name: str
    service_name: str
    status_code: ChalkStatusCode
    min_duration_us: int
    max_duration_us: int
    attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    span_kind: ChalkSpanKind
    resource_attribute_filters: _containers.RepeatedCompositeFieldContainer[AttributeFilter]
    query: str
    cluster_id: str
    def __init__(
        self,
        trace_id: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        page_token: _Optional[str] = ...,
        parent_span_id: _Optional[str] = ...,
        operation_name: _Optional[str] = ...,
        service_name: _Optional[str] = ...,
        status_code: _Optional[_Union[ChalkStatusCode, str]] = ...,
        min_duration_us: _Optional[int] = ...,
        max_duration_us: _Optional[int] = ...,
        attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        span_kind: _Optional[_Union[ChalkSpanKind, str]] = ...,
        resource_attribute_filters: _Optional[_Iterable[_Union[AttributeFilter, _Mapping]]] = ...,
        query: _Optional[str] = ...,
        cluster_id: _Optional[str] = ...,
    ) -> None: ...

class ListSpanResponse(_message.Message):
    __slots__ = ("spans", "next_page_token")
    SPANS_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    spans: _containers.RepeatedCompositeFieldContainer[ChalkSpan]
    next_page_token: str
    def __init__(
        self, spans: _Optional[_Iterable[_Union[ChalkSpan, _Mapping]]] = ..., next_page_token: _Optional[str] = ...
    ) -> None: ...

class GetSpanLatencyDistributionRequest(_message.Message):
    __slots__ = ("trace_id", "span_ids", "start_time", "end_time", "cluster_id")
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    SPAN_IDS_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    trace_id: str
    span_ids: _containers.RepeatedScalarFieldContainer[str]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    cluster_id: str
    def __init__(
        self,
        trace_id: _Optional[str] = ...,
        span_ids: _Optional[_Iterable[str]] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        cluster_id: _Optional[str] = ...,
    ) -> None: ...

class SpanLatencyDistribution(_message.Message):
    __slots__ = (
        "span_id",
        "operation_name",
        "service_name",
        "start_time",
        "end_time",
        "selected_duration",
        "sample_count",
        "p50",
        "p75",
        "p90",
        "p95",
        "p99",
        "min_duration",
        "max_duration",
        "selected_percentile",
    )
    SPAN_ID_FIELD_NUMBER: _ClassVar[int]
    OPERATION_NAME_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    SELECTED_DURATION_FIELD_NUMBER: _ClassVar[int]
    SAMPLE_COUNT_FIELD_NUMBER: _ClassVar[int]
    P50_FIELD_NUMBER: _ClassVar[int]
    P75_FIELD_NUMBER: _ClassVar[int]
    P90_FIELD_NUMBER: _ClassVar[int]
    P95_FIELD_NUMBER: _ClassVar[int]
    P99_FIELD_NUMBER: _ClassVar[int]
    MIN_DURATION_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_FIELD_NUMBER: _ClassVar[int]
    SELECTED_PERCENTILE_FIELD_NUMBER: _ClassVar[int]
    span_id: str
    operation_name: str
    service_name: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    selected_duration: _duration_pb2.Duration
    sample_count: int
    p50: _duration_pb2.Duration
    p75: _duration_pb2.Duration
    p90: _duration_pb2.Duration
    p95: _duration_pb2.Duration
    p99: _duration_pb2.Duration
    min_duration: _duration_pb2.Duration
    max_duration: _duration_pb2.Duration
    selected_percentile: float
    def __init__(
        self,
        span_id: _Optional[str] = ...,
        operation_name: _Optional[str] = ...,
        service_name: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        selected_duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        sample_count: _Optional[int] = ...,
        p50: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        p75: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        p90: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        p95: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        p99: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        min_duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        max_duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        selected_percentile: _Optional[float] = ...,
    ) -> None: ...

class GetSpanLatencyDistributionResponse(_message.Message):
    __slots__ = ("distributions",)
    DISTRIBUTIONS_FIELD_NUMBER: _ClassVar[int]
    distributions: _containers.RepeatedCompositeFieldContainer[SpanLatencyDistribution]
    def __init__(
        self, distributions: _Optional[_Iterable[_Union[SpanLatencyDistribution, _Mapping]]] = ...
    ) -> None: ...

class SpanFacet(_message.Message):
    __slots__ = ("path", "name", "groupable", "facet_type", "supported_aggregations")
    PATH_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    GROUPABLE_FIELD_NUMBER: _ClassVar[int]
    FACET_TYPE_FIELD_NUMBER: _ClassVar[int]
    SUPPORTED_AGGREGATIONS_FIELD_NUMBER: _ClassVar[int]
    path: str
    name: str
    groupable: bool
    facet_type: SpanFacetType
    supported_aggregations: _containers.RepeatedScalarFieldContainer[_aggregation_pb2.AggregationFunction]
    def __init__(
        self,
        path: _Optional[str] = ...,
        name: _Optional[str] = ...,
        groupable: bool = ...,
        facet_type: _Optional[_Union[SpanFacetType, str]] = ...,
        supported_aggregations: _Optional[_Iterable[_Union[_aggregation_pb2.AggregationFunction, str]]] = ...,
    ) -> None: ...

class GetSpanFacetsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class GetSpanFacetsResponse(_message.Message):
    __slots__ = ("facets",)
    FACETS_FIELD_NUMBER: _ClassVar[int]
    facets: _containers.RepeatedCompositeFieldContainer[SpanFacet]
    def __init__(self, facets: _Optional[_Iterable[_Union[SpanFacet, _Mapping]]] = ...) -> None: ...

class GetSpanFacetValuesRequest(_message.Message):
    __slots__ = ("path", "start_time", "end_time", "limit", "query", "include_synthetic_rows", "facets")
    PATH_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SYNTHETIC_ROWS_FIELD_NUMBER: _ClassVar[int]
    FACETS_FIELD_NUMBER: _ClassVar[int]
    path: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    query: str
    include_synthetic_rows: bool
    facets: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        path: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        query: _Optional[str] = ...,
        include_synthetic_rows: bool = ...,
        facets: _Optional[_Iterable[str]] = ...,
    ) -> None: ...

class SpanFacetValue(_message.Message):
    __slots__ = ("value", "count", "values", "display_value")
    VALUE_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    VALUES_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_VALUE_FIELD_NUMBER: _ClassVar[int]
    value: str
    count: int
    values: _containers.RepeatedScalarFieldContainer[str]
    display_value: str
    def __init__(
        self,
        value: _Optional[str] = ...,
        count: _Optional[int] = ...,
        values: _Optional[_Iterable[str]] = ...,
        display_value: _Optional[str] = ...,
    ) -> None: ...

class GetSpanFacetValuesResponse(_message.Message):
    __slots__ = ("values",)
    VALUES_FIELD_NUMBER: _ClassVar[int]
    values: _containers.RepeatedCompositeFieldContainer[SpanFacetValue]
    def __init__(self, values: _Optional[_Iterable[_Union[SpanFacetValue, _Mapping]]] = ...) -> None: ...

class ListSpanAggregatedRequest(_message.Message):
    __slots__ = (
        "start_time",
        "end_time",
        "window_period",
        "operation_name",
        "service_name",
        "query",
        "facets",
        "limit",
        "options",
    )
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    WINDOW_PERIOD_FIELD_NUMBER: _ClassVar[int]
    OPERATION_NAME_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    FACETS_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    OPTIONS_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    window_period: _duration_pb2.Duration
    operation_name: str
    service_name: str
    query: str
    facets: _containers.RepeatedScalarFieldContainer[str]
    limit: int
    options: _aggregation_pb2.AggregateOptions
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        window_period: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...,
        operation_name: _Optional[str] = ...,
        service_name: _Optional[str] = ...,
        query: _Optional[str] = ...,
        facets: _Optional[_Iterable[str]] = ...,
        limit: _Optional[int] = ...,
        options: _Optional[_Union[_aggregation_pb2.AggregateOptions, _Mapping]] = ...,
    ) -> None: ...

class ListSpanAggregatedResponse(_message.Message):
    __slots__ = ("chart",)
    CHART_FIELD_NUMBER: _ClassVar[int]
    chart: _densetimeserieschart_pb2.DenseTimeSeriesChart
    def __init__(
        self, chart: _Optional[_Union[_densetimeserieschart_pb2.DenseTimeSeriesChart, _Mapping]] = ...
    ) -> None: ...

class SpanSourceAggregate(_message.Message):
    __slots__ = ("service_name", "resource_group", "span_count", "error_count", "ok_count")
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    SPAN_COUNT_FIELD_NUMBER: _ClassVar[int]
    ERROR_COUNT_FIELD_NUMBER: _ClassVar[int]
    OK_COUNT_FIELD_NUMBER: _ClassVar[int]
    service_name: str
    resource_group: str
    span_count: int
    error_count: int
    ok_count: int
    def __init__(
        self,
        service_name: _Optional[str] = ...,
        resource_group: _Optional[str] = ...,
        span_count: _Optional[int] = ...,
        error_count: _Optional[int] = ...,
        ok_count: _Optional[int] = ...,
    ) -> None: ...

class GetSpanSourceAggregatesRequest(_message.Message):
    __slots__ = ("start_time", "end_time")
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class GetSpanSourceAggregatesResponse(_message.Message):
    __slots__ = ("aggregates",)
    AGGREGATES_FIELD_NUMBER: _ClassVar[int]
    aggregates: _containers.RepeatedCompositeFieldContainer[SpanSourceAggregate]
    def __init__(self, aggregates: _Optional[_Iterable[_Union[SpanSourceAggregate, _Mapping]]] = ...) -> None: ...

class GetSpanAggregatesRequest(_message.Message):
    __slots__ = ("start_time", "end_time", "query", "options", "operation_name", "service_name")
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    OPTIONS_FIELD_NUMBER: _ClassVar[int]
    OPERATION_NAME_FIELD_NUMBER: _ClassVar[int]
    SERVICE_NAME_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    query: str
    options: _aggregation_pb2.AggregateOptions
    operation_name: str
    service_name: str
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        query: _Optional[str] = ...,
        options: _Optional[_Union[_aggregation_pb2.AggregateOptions, _Mapping]] = ...,
        operation_name: _Optional[str] = ...,
        service_name: _Optional[str] = ...,
    ) -> None: ...

class GetSpanAggregatesResponse(_message.Message):
    __slots__ = ("table",)
    TABLE_FIELD_NUMBER: _ClassVar[int]
    table: _aggregation_pb2.AggregateTable
    def __init__(self, table: _Optional[_Union[_aggregation_pb2.AggregateTable, _Mapping]] = ...) -> None: ...

class TraceFacet(_message.Message):
    __slots__ = ("path", "name")
    PATH_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    path: str
    name: str
    def __init__(self, path: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class GetTraceFacetsRequest(_message.Message):
    __slots__ = ("start_time", "end_time", "limit", "query")
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    query: str
    def __init__(
        self,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        query: _Optional[str] = ...,
    ) -> None: ...

class GetTraceFacetsResponse(_message.Message):
    __slots__ = ("facets",)
    FACETS_FIELD_NUMBER: _ClassVar[int]
    facets: _containers.RepeatedCompositeFieldContainer[TraceFacet]
    def __init__(self, facets: _Optional[_Iterable[_Union[TraceFacet, _Mapping]]] = ...) -> None: ...

class TraceFacetValue(_message.Message):
    __slots__ = ("value", "count")
    VALUE_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    value: str
    count: int
    def __init__(self, value: _Optional[str] = ..., count: _Optional[int] = ...) -> None: ...

class GetTraceFacetValuesRequest(_message.Message):
    __slots__ = ("path", "start_time", "end_time", "limit", "query")
    PATH_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    path: str
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    limit: int
    query: str
    def __init__(
        self,
        path: _Optional[str] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        limit: _Optional[int] = ...,
        query: _Optional[str] = ...,
    ) -> None: ...

class GetTraceFacetValuesResponse(_message.Message):
    __slots__ = ("values",)
    VALUES_FIELD_NUMBER: _ClassVar[int]
    values: _containers.RepeatedCompositeFieldContainer[TraceFacetValue]
    def __init__(self, values: _Optional[_Iterable[_Union[TraceFacetValue, _Mapping]]] = ...) -> None: ...
