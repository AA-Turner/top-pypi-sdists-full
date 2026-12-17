from chalk._gen.chalk.auth.v1 import audit_pb2 as _audit_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.server.v1 import datasets_pb2 as _datasets_pb2
from chalk._gen.chalk.utils.v1 import filter_pb2 as _filter_pb2
from chalk._gen.chalk.utils.v1 import sensitive_pb2 as _sensitive_pb2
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

class SqlQueryLifecyclePhase(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SQL_QUERY_LIFECYCLE_PHASE_UNSPECIFIED: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_QUEUED: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_SETTING_UP: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_EXECUTING: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_RETRYING: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_SUCCEEDED: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_FAILED: _ClassVar[SqlQueryLifecyclePhase]
    SQL_QUERY_LIFECYCLE_PHASE_CANCELED: _ClassVar[SqlQueryLifecyclePhase]

SQL_QUERY_LIFECYCLE_PHASE_UNSPECIFIED: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_QUEUED: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_SETTING_UP: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_EXECUTING: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_RETRYING: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_SUCCEEDED: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_FAILED: SqlQueryLifecyclePhase
SQL_QUERY_LIFECYCLE_PHASE_CANCELED: SqlQueryLifecyclePhase

class SqlQuery(_message.Message):
    __slots__ = (
        "id",
        "agent_id",
        "environment_id",
        "deployment_id",
        "created_at",
        "query_text",
        "duration",
        "status",
        "query_metadata",
        "trace_id",
        "branch_name",
        "has_plan_stages",
        "external_id",
        "correlation_id",
        "resource_group",
        "query_plan_json",
        "output_uri_prefix",
        "plan_uri",
        "error",
        "lifecycle",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    AGENT_ID_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_ID_FIELD_NUMBER: _ClassVar[int]
    DEPLOYMENT_ID_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    QUERY_TEXT_FIELD_NUMBER: _ClassVar[int]
    DURATION_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    QUERY_METADATA_FIELD_NUMBER: _ClassVar[int]
    TRACE_ID_FIELD_NUMBER: _ClassVar[int]
    BRANCH_NAME_FIELD_NUMBER: _ClassVar[int]
    HAS_PLAN_STAGES_FIELD_NUMBER: _ClassVar[int]
    EXTERNAL_ID_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    QUERY_PLAN_JSON_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_URI_PREFIX_FIELD_NUMBER: _ClassVar[int]
    PLAN_URI_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    LIFECYCLE_FIELD_NUMBER: _ClassVar[int]
    id: str
    agent_id: str
    environment_id: str
    deployment_id: str
    created_at: _timestamp_pb2.Timestamp
    query_text: str
    duration: float
    status: int
    query_metadata: str
    trace_id: str
    branch_name: str
    has_plan_stages: bool
    external_id: str
    correlation_id: str
    resource_group: str
    query_plan_json: str
    output_uri_prefix: str
    plan_uri: str
    error: str
    lifecycle: SqlQueryLifecycle
    def __init__(
        self,
        id: _Optional[str] = ...,
        agent_id: _Optional[str] = ...,
        environment_id: _Optional[str] = ...,
        deployment_id: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        query_text: _Optional[str] = ...,
        duration: _Optional[float] = ...,
        status: _Optional[int] = ...,
        query_metadata: _Optional[str] = ...,
        trace_id: _Optional[str] = ...,
        branch_name: _Optional[str] = ...,
        has_plan_stages: bool = ...,
        external_id: _Optional[str] = ...,
        correlation_id: _Optional[str] = ...,
        resource_group: _Optional[str] = ...,
        query_plan_json: _Optional[str] = ...,
        output_uri_prefix: _Optional[str] = ...,
        plan_uri: _Optional[str] = ...,
        error: _Optional[str] = ...,
        lifecycle: _Optional[_Union[SqlQueryLifecycle, _Mapping]] = ...,
    ) -> None: ...

class ListSqlQueriesRequest(_message.Message):
    __slots__ = (
        "limit",
        "cursor",
        "agent_id",
        "deployment_id",
        "status",
        "branch_name",
        "external_id",
        "correlation_id",
        "start",
        "end",
        "filter",
    )
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    AGENT_ID_FIELD_NUMBER: _ClassVar[int]
    DEPLOYMENT_ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    BRANCH_NAME_FIELD_NUMBER: _ClassVar[int]
    EXTERNAL_ID_FIELD_NUMBER: _ClassVar[int]
    CORRELATION_ID_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    FILTER_FIELD_NUMBER: _ClassVar[int]
    limit: int
    cursor: str
    agent_id: str
    deployment_id: str
    status: int
    branch_name: str
    external_id: str
    correlation_id: str
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    filter: str
    def __init__(
        self,
        limit: _Optional[int] = ...,
        cursor: _Optional[str] = ...,
        agent_id: _Optional[str] = ...,
        deployment_id: _Optional[str] = ...,
        status: _Optional[int] = ...,
        branch_name: _Optional[str] = ...,
        external_id: _Optional[str] = ...,
        correlation_id: _Optional[str] = ...,
        start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        filter: _Optional[str] = ...,
    ) -> None: ...

class ListSqlQueriesResponse(_message.Message):
    __slots__ = ("queries", "next_cursor")
    QUERIES_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    queries: _containers.RepeatedCompositeFieldContainer[SqlQuery]
    next_cursor: str
    def __init__(
        self, queries: _Optional[_Iterable[_Union[SqlQuery, _Mapping]]] = ..., next_cursor: _Optional[str] = ...
    ) -> None: ...

class GetSqlQueryRequest(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    def __init__(self, id: _Optional[str] = ...) -> None: ...

class GetSqlQueryResponse(_message.Message):
    __slots__ = ("query", "lifecycle")
    QUERY_FIELD_NUMBER: _ClassVar[int]
    LIFECYCLE_FIELD_NUMBER: _ClassVar[int]
    query: SqlQuery
    lifecycle: SqlQueryLifecycle
    def __init__(
        self,
        query: _Optional[_Union[SqlQuery, _Mapping]] = ...,
        lifecycle: _Optional[_Union[SqlQueryLifecycle, _Mapping]] = ...,
    ) -> None: ...

class SqlQueryLifecycle(_message.Message):
    __slots__ = (
        "phase",
        "revision",
        "attempt_number",
        "enqueued_at",
        "queued_at",
        "started_at",
        "work_started_at",
        "finished_at",
        "phase_started_at",
        "retry_reason",
    )
    PHASE_FIELD_NUMBER: _ClassVar[int]
    REVISION_FIELD_NUMBER: _ClassVar[int]
    ATTEMPT_NUMBER_FIELD_NUMBER: _ClassVar[int]
    ENQUEUED_AT_FIELD_NUMBER: _ClassVar[int]
    QUEUED_AT_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    WORK_STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    FINISHED_AT_FIELD_NUMBER: _ClassVar[int]
    PHASE_STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    RETRY_REASON_FIELD_NUMBER: _ClassVar[int]
    phase: SqlQueryLifecyclePhase
    revision: int
    attempt_number: int
    enqueued_at: _timestamp_pb2.Timestamp
    queued_at: _timestamp_pb2.Timestamp
    started_at: _timestamp_pb2.Timestamp
    work_started_at: _timestamp_pb2.Timestamp
    finished_at: _timestamp_pb2.Timestamp
    phase_started_at: _timestamp_pb2.Timestamp
    retry_reason: str
    def __init__(
        self,
        phase: _Optional[_Union[SqlQueryLifecyclePhase, str]] = ...,
        revision: _Optional[int] = ...,
        attempt_number: _Optional[int] = ...,
        enqueued_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        queued_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        work_started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        finished_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        phase_started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        retry_reason: _Optional[str] = ...,
    ) -> None: ...

class GetSqlQueryPlanRequest(_message.Message):
    __slots__ = ("query_id",)
    QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    query_id: str
    def __init__(self, query_id: _Optional[str] = ...) -> None: ...

class GetSqlQueryPlanResponse(_message.Message):
    __slots__ = ("query_plan_json", "logical_plan", "physical_plan")
    QUERY_PLAN_JSON_FIELD_NUMBER: _ClassVar[int]
    LOGICAL_PLAN_FIELD_NUMBER: _ClassVar[int]
    PHYSICAL_PLAN_FIELD_NUMBER: _ClassVar[int]
    query_plan_json: str
    logical_plan: str
    physical_plan: str
    def __init__(
        self,
        query_plan_json: _Optional[str] = ...,
        logical_plan: _Optional[str] = ...,
        physical_plan: _Optional[str] = ...,
    ) -> None: ...

class GetSqlQuerySignedUrlsRequest(_message.Message):
    __slots__ = ("query_id",)
    QUERY_ID_FIELD_NUMBER: _ClassVar[int]
    query_id: str
    def __init__(self, query_id: _Optional[str] = ...) -> None: ...

class GetSqlQuerySignedUrlsResponse(_message.Message):
    __slots__ = ("signed_result_urls", "performance_summary_links", "signed_preview_urls")
    SIGNED_RESULT_URLS_FIELD_NUMBER: _ClassVar[int]
    PERFORMANCE_SUMMARY_LINKS_FIELD_NUMBER: _ClassVar[int]
    SIGNED_PREVIEW_URLS_FIELD_NUMBER: _ClassVar[int]
    signed_result_urls: _containers.RepeatedScalarFieldContainer[str]
    performance_summary_links: _containers.RepeatedCompositeFieldContainer[_datasets_pb2.ShardPerformanceSummaryLink]
    signed_preview_urls: _containers.RepeatedScalarFieldContainer[str]
    def __init__(
        self,
        signed_result_urls: _Optional[_Iterable[str]] = ...,
        performance_summary_links: _Optional[
            _Iterable[_Union[_datasets_pb2.ShardPerformanceSummaryLink, _Mapping]]
        ] = ...,
        signed_preview_urls: _Optional[_Iterable[str]] = ...,
    ) -> None: ...
