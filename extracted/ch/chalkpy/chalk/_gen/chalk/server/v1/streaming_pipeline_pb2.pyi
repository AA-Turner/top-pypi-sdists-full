from chalk._gen.chalk.auth.v1 import audit_pb2 as _audit_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from google.protobuf import field_mask_pb2 as _field_mask_pb2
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

class StreamingPipelineControlStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_PIPELINE_CONTROL_STATUS_UNSPECIFIED: _ClassVar[StreamingPipelineControlStatus]
    STREAMING_PIPELINE_CONTROL_STATUS_ACTIVE: _ClassVar[StreamingPipelineControlStatus]
    STREAMING_PIPELINE_CONTROL_STATUS_SUSPENDED: _ClassVar[StreamingPipelineControlStatus]

class StreamingPipelineStartPosition(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_PIPELINE_START_POSITION_UNSPECIFIED: _ClassVar[StreamingPipelineStartPosition]
    STREAMING_PIPELINE_START_POSITION_LATEST: _ClassVar[StreamingPipelineStartPosition]
    STREAMING_PIPELINE_START_POSITION_EARLIEST: _ClassVar[StreamingPipelineStartPosition]

class StreamingPipelineWorkerState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_PIPELINE_WORKER_STATE_UNSPECIFIED: _ClassVar[StreamingPipelineWorkerState]
    STREAMING_PIPELINE_WORKER_STATE_STARTING: _ClassVar[StreamingPipelineWorkerState]
    STREAMING_PIPELINE_WORKER_STATE_RUNNING: _ClassVar[StreamingPipelineWorkerState]
    STREAMING_PIPELINE_WORKER_STATE_FAILED: _ClassVar[StreamingPipelineWorkerState]
    STREAMING_PIPELINE_WORKER_STATE_STOPPED: _ClassVar[StreamingPipelineWorkerState]

class StreamingPipelineCreateConflict(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    STREAMING_PIPELINE_CREATE_CONFLICT_UNSPECIFIED: _ClassVar[StreamingPipelineCreateConflict]
    STREAMING_PIPELINE_CREATE_CONFLICT_IGNORE: _ClassVar[StreamingPipelineCreateConflict]
    STREAMING_PIPELINE_CREATE_CONFLICT_REPLACE: _ClassVar[StreamingPipelineCreateConflict]

STREAMING_PIPELINE_CONTROL_STATUS_UNSPECIFIED: StreamingPipelineControlStatus
STREAMING_PIPELINE_CONTROL_STATUS_ACTIVE: StreamingPipelineControlStatus
STREAMING_PIPELINE_CONTROL_STATUS_SUSPENDED: StreamingPipelineControlStatus
STREAMING_PIPELINE_START_POSITION_UNSPECIFIED: StreamingPipelineStartPosition
STREAMING_PIPELINE_START_POSITION_LATEST: StreamingPipelineStartPosition
STREAMING_PIPELINE_START_POSITION_EARLIEST: StreamingPipelineStartPosition
STREAMING_PIPELINE_WORKER_STATE_UNSPECIFIED: StreamingPipelineWorkerState
STREAMING_PIPELINE_WORKER_STATE_STARTING: StreamingPipelineWorkerState
STREAMING_PIPELINE_WORKER_STATE_RUNNING: StreamingPipelineWorkerState
STREAMING_PIPELINE_WORKER_STATE_FAILED: StreamingPipelineWorkerState
STREAMING_PIPELINE_WORKER_STATE_STOPPED: StreamingPipelineWorkerState
STREAMING_PIPELINE_CREATE_CONFLICT_UNSPECIFIED: StreamingPipelineCreateConflict
STREAMING_PIPELINE_CREATE_CONFLICT_IGNORE: StreamingPipelineCreateConflict
STREAMING_PIPELINE_CREATE_CONFLICT_REPLACE: StreamingPipelineCreateConflict

class StreamingPipelineSpec(_message.Message):
    __slots__ = ("statement", "select_sql", "source", "sink", "start_position", "resource_group", "status")
    STATEMENT_FIELD_NUMBER: _ClassVar[int]
    SELECT_SQL_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    SINK_FIELD_NUMBER: _ClassVar[int]
    START_POSITION_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_GROUP_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    statement: str
    select_sql: str
    source: str
    sink: str
    start_position: StreamingPipelineStartPosition
    resource_group: str
    status: StreamingPipelineControlStatus
    def __init__(
        self,
        statement: _Optional[str] = ...,
        select_sql: _Optional[str] = ...,
        source: _Optional[str] = ...,
        sink: _Optional[str] = ...,
        start_position: _Optional[_Union[StreamingPipelineStartPosition, str]] = ...,
        resource_group: _Optional[str] = ...,
        status: _Optional[_Union[StreamingPipelineControlStatus, str]] = ...,
    ) -> None: ...

class StreamingPipelineWorkerStatus(_message.Message):
    __slots__ = ("worker_id", "state", "applied_version", "last_error", "reported_at")
    WORKER_ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    APPLIED_VERSION_FIELD_NUMBER: _ClassVar[int]
    LAST_ERROR_FIELD_NUMBER: _ClassVar[int]
    REPORTED_AT_FIELD_NUMBER: _ClassVar[int]
    worker_id: str
    state: StreamingPipelineWorkerState
    applied_version: int
    last_error: str
    reported_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        worker_id: _Optional[str] = ...,
        state: _Optional[_Union[StreamingPipelineWorkerState, str]] = ...,
        applied_version: _Optional[int] = ...,
        last_error: _Optional[str] = ...,
        reported_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class StreamingPipeline(_message.Message):
    __slots__ = ("id", "name", "spec", "version", "created_by", "created_at", "updated_at", "workers")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    WORKERS_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    spec: StreamingPipelineSpec
    version: int
    created_by: str
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    workers: _containers.RepeatedCompositeFieldContainer[StreamingPipelineWorkerStatus]
    def __init__(
        self,
        id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        spec: _Optional[_Union[StreamingPipelineSpec, _Mapping]] = ...,
        version: _Optional[int] = ...,
        created_by: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        workers: _Optional[_Iterable[_Union[StreamingPipelineWorkerStatus, _Mapping]]] = ...,
    ) -> None: ...

class CreateStreamingPipelineRequest(_message.Message):
    __slots__ = ("name", "spec", "conflict")
    NAME_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    CONFLICT_FIELD_NUMBER: _ClassVar[int]
    name: str
    spec: StreamingPipelineSpec
    conflict: StreamingPipelineCreateConflict
    def __init__(
        self,
        name: _Optional[str] = ...,
        spec: _Optional[_Union[StreamingPipelineSpec, _Mapping]] = ...,
        conflict: _Optional[_Union[StreamingPipelineCreateConflict, str]] = ...,
    ) -> None: ...

class CreateStreamingPipelineResponse(_message.Message):
    __slots__ = ("pipeline",)
    PIPELINE_FIELD_NUMBER: _ClassVar[int]
    pipeline: StreamingPipeline
    def __init__(self, pipeline: _Optional[_Union[StreamingPipeline, _Mapping]] = ...) -> None: ...

class GetStreamingPipelineRequest(_message.Message):
    __slots__ = ("name",)
    NAME_FIELD_NUMBER: _ClassVar[int]
    name: str
    def __init__(self, name: _Optional[str] = ...) -> None: ...

class GetStreamingPipelineResponse(_message.Message):
    __slots__ = ("pipeline",)
    PIPELINE_FIELD_NUMBER: _ClassVar[int]
    pipeline: StreamingPipeline
    def __init__(self, pipeline: _Optional[_Union[StreamingPipeline, _Mapping]] = ...) -> None: ...

class ListStreamingPipelinesFilters(_message.Message):
    __slots__ = ("names",)
    NAMES_FIELD_NUMBER: _ClassVar[int]
    names: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, names: _Optional[_Iterable[str]] = ...) -> None: ...

class ListStreamingPipelinesRequest(_message.Message):
    __slots__ = ("filters", "cursor", "limit")
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    filters: ListStreamingPipelinesFilters
    cursor: str
    limit: int
    def __init__(
        self,
        filters: _Optional[_Union[ListStreamingPipelinesFilters, _Mapping]] = ...,
        cursor: _Optional[str] = ...,
        limit: _Optional[int] = ...,
    ) -> None: ...

class ListStreamingPipelinesResponse(_message.Message):
    __slots__ = ("pipelines", "next_cursor")
    PIPELINES_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    pipelines: _containers.RepeatedCompositeFieldContainer[StreamingPipeline]
    next_cursor: str
    def __init__(
        self,
        pipelines: _Optional[_Iterable[_Union[StreamingPipeline, _Mapping]]] = ...,
        next_cursor: _Optional[str] = ...,
    ) -> None: ...

class UpdateStreamingPipelineOperation(_message.Message):
    __slots__ = ("status",)
    STATUS_FIELD_NUMBER: _ClassVar[int]
    status: StreamingPipelineControlStatus
    def __init__(self, status: _Optional[_Union[StreamingPipelineControlStatus, str]] = ...) -> None: ...

class UpdateStreamingPipelineRequest(_message.Message):
    __slots__ = ("name", "update", "update_mask")
    NAME_FIELD_NUMBER: _ClassVar[int]
    UPDATE_FIELD_NUMBER: _ClassVar[int]
    UPDATE_MASK_FIELD_NUMBER: _ClassVar[int]
    name: str
    update: UpdateStreamingPipelineOperation
    update_mask: _field_mask_pb2.FieldMask
    def __init__(
        self,
        name: _Optional[str] = ...,
        update: _Optional[_Union[UpdateStreamingPipelineOperation, _Mapping]] = ...,
        update_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...,
    ) -> None: ...

class UpdateStreamingPipelineResponse(_message.Message):
    __slots__ = ("pipeline",)
    PIPELINE_FIELD_NUMBER: _ClassVar[int]
    pipeline: StreamingPipeline
    def __init__(self, pipeline: _Optional[_Union[StreamingPipeline, _Mapping]] = ...) -> None: ...

class DeleteStreamingPipelineRequest(_message.Message):
    __slots__ = ("name",)
    NAME_FIELD_NUMBER: _ClassVar[int]
    name: str
    def __init__(self, name: _Optional[str] = ...) -> None: ...

class DeleteStreamingPipelineResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
