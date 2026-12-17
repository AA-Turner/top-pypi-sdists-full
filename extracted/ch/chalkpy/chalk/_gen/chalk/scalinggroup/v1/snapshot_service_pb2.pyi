from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.container.v1 import snapshot_compatibility_pb2 as _snapshot_compatibility_pb2
from chalk._gen.chalk.sandbox.v2 import snapshot_service_pb2 as _snapshot_service_pb2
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

class SnapshotSourceWorkloadKind(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SNAPSHOT_SOURCE_WORKLOAD_KIND_UNSPECIFIED: _ClassVar[SnapshotSourceWorkloadKind]
    SNAPSHOT_SOURCE_WORKLOAD_KIND_REGULAR_SCALING_GROUP: _ClassVar[SnapshotSourceWorkloadKind]
    SNAPSHOT_SOURCE_WORKLOAD_KIND_CC_FUNCTION: _ClassVar[SnapshotSourceWorkloadKind]
    SNAPSHOT_SOURCE_WORKLOAD_KIND_MODEL_DEPLOYMENT: _ClassVar[SnapshotSourceWorkloadKind]

class ScalingGroupSnapshotStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SCALING_GROUP_SNAPSHOT_STATUS_UNSPECIFIED: _ClassVar[ScalingGroupSnapshotStatus]
    SCALING_GROUP_SNAPSHOT_STATUS_PENDING: _ClassVar[ScalingGroupSnapshotStatus]
    SCALING_GROUP_SNAPSHOT_STATUS_IN_PROGRESS: _ClassVar[ScalingGroupSnapshotStatus]
    SCALING_GROUP_SNAPSHOT_STATUS_COMPLETED: _ClassVar[ScalingGroupSnapshotStatus]
    SCALING_GROUP_SNAPSHOT_STATUS_FAILED: _ClassVar[ScalingGroupSnapshotStatus]

SNAPSHOT_SOURCE_WORKLOAD_KIND_UNSPECIFIED: SnapshotSourceWorkloadKind
SNAPSHOT_SOURCE_WORKLOAD_KIND_REGULAR_SCALING_GROUP: SnapshotSourceWorkloadKind
SNAPSHOT_SOURCE_WORKLOAD_KIND_CC_FUNCTION: SnapshotSourceWorkloadKind
SNAPSHOT_SOURCE_WORKLOAD_KIND_MODEL_DEPLOYMENT: SnapshotSourceWorkloadKind
SCALING_GROUP_SNAPSHOT_STATUS_UNSPECIFIED: ScalingGroupSnapshotStatus
SCALING_GROUP_SNAPSHOT_STATUS_PENDING: ScalingGroupSnapshotStatus
SCALING_GROUP_SNAPSHOT_STATUS_IN_PROGRESS: ScalingGroupSnapshotStatus
SCALING_GROUP_SNAPSHOT_STATUS_COMPLETED: ScalingGroupSnapshotStatus
SCALING_GROUP_SNAPSHOT_STATUS_FAILED: ScalingGroupSnapshotStatus

class ScalingGroupReplicaSnapshotSource(_message.Message):
    __slots__ = ("scaling_group_id", "revision_id", "replica_id", "replica_name", "source_workload_kind")
    SCALING_GROUP_ID_FIELD_NUMBER: _ClassVar[int]
    REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    REPLICA_ID_FIELD_NUMBER: _ClassVar[int]
    REPLICA_NAME_FIELD_NUMBER: _ClassVar[int]
    SOURCE_WORKLOAD_KIND_FIELD_NUMBER: _ClassVar[int]
    scaling_group_id: str
    revision_id: str
    replica_id: str
    replica_name: str
    source_workload_kind: SnapshotSourceWorkloadKind
    def __init__(
        self,
        scaling_group_id: _Optional[str] = ...,
        revision_id: _Optional[str] = ...,
        replica_id: _Optional[str] = ...,
        replica_name: _Optional[str] = ...,
        source_workload_kind: _Optional[_Union[SnapshotSourceWorkloadKind, str]] = ...,
    ) -> None: ...

class ScalingGroupSnapshot(_message.Message):
    __slots__ = (
        "id",
        "source",
        "status",
        "status_message",
        "created_at",
        "completed_at",
        "created_by",
        "progress",
        "compatibility",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    STATUS_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    COMPLETED_AT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    PROGRESS_FIELD_NUMBER: _ClassVar[int]
    COMPATIBILITY_FIELD_NUMBER: _ClassVar[int]
    id: str
    source: ScalingGroupReplicaSnapshotSource
    status: ScalingGroupSnapshotStatus
    status_message: str
    created_at: _timestamp_pb2.Timestamp
    completed_at: _timestamp_pb2.Timestamp
    created_by: str
    progress: _snapshot_service_pb2.SandboxSnapshotProgress
    compatibility: _snapshot_compatibility_pb2.SnapshotCompatibility
    def __init__(
        self,
        id: _Optional[str] = ...,
        source: _Optional[_Union[ScalingGroupReplicaSnapshotSource, _Mapping]] = ...,
        status: _Optional[_Union[ScalingGroupSnapshotStatus, str]] = ...,
        status_message: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        completed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        created_by: _Optional[str] = ...,
        progress: _Optional[_Union[_snapshot_service_pb2.SandboxSnapshotProgress, _Mapping]] = ...,
        compatibility: _Optional[_Union[_snapshot_compatibility_pb2.SnapshotCompatibility, _Mapping]] = ...,
    ) -> None: ...

class ScalingGroupSnapshotRecord(_message.Message):
    __slots__ = ("hypervisor_snapshot", "scaling_group_replica")
    HYPERVISOR_SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_REPLICA_FIELD_NUMBER: _ClassVar[int]
    hypervisor_snapshot: _snapshot_service_pb2.HypervisorSnapshot
    scaling_group_replica: ScalingGroupReplicaSnapshotSource
    def __init__(
        self,
        hypervisor_snapshot: _Optional[_Union[_snapshot_service_pb2.HypervisorSnapshot, _Mapping]] = ...,
        scaling_group_replica: _Optional[_Union[ScalingGroupReplicaSnapshotSource, _Mapping]] = ...,
    ) -> None: ...

class StartScalingGroupReplicaSnapshotRequest(_message.Message):
    __slots__ = ("scaling_group_id", "replica_id", "idempotency_key")
    SCALING_GROUP_ID_FIELD_NUMBER: _ClassVar[int]
    REPLICA_ID_FIELD_NUMBER: _ClassVar[int]
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    scaling_group_id: str
    replica_id: str
    idempotency_key: str
    def __init__(
        self,
        scaling_group_id: _Optional[str] = ...,
        replica_id: _Optional[str] = ...,
        idempotency_key: _Optional[str] = ...,
    ) -> None: ...

class StartScalingGroupReplicaSnapshotResponse(_message.Message):
    __slots__ = ("snapshot",)
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    snapshot: ScalingGroupSnapshot
    def __init__(self, snapshot: _Optional[_Union[ScalingGroupSnapshot, _Mapping]] = ...) -> None: ...

class GetScalingGroupSnapshotRequest(_message.Message):
    __slots__ = ("snapshot_id",)
    SNAPSHOT_ID_FIELD_NUMBER: _ClassVar[int]
    snapshot_id: str
    def __init__(self, snapshot_id: _Optional[str] = ...) -> None: ...

class GetScalingGroupSnapshotResponse(_message.Message):
    __slots__ = ("snapshot",)
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    snapshot: ScalingGroupSnapshot
    def __init__(self, snapshot: _Optional[_Union[ScalingGroupSnapshot, _Mapping]] = ...) -> None: ...

class ListScalingGroupSnapshotsRequest(_message.Message):
    __slots__ = ("scaling_group_id", "limit", "cursor")
    SCALING_GROUP_ID_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    scaling_group_id: str
    limit: int
    cursor: str
    def __init__(
        self, scaling_group_id: _Optional[str] = ..., limit: _Optional[int] = ..., cursor: _Optional[str] = ...
    ) -> None: ...

class ListScalingGroupSnapshotsResponse(_message.Message):
    __slots__ = ("snapshots", "next_cursor")
    SNAPSHOTS_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    snapshots: _containers.RepeatedCompositeFieldContainer[ScalingGroupSnapshot]
    next_cursor: str
    def __init__(
        self,
        snapshots: _Optional[_Iterable[_Union[ScalingGroupSnapshot, _Mapping]]] = ...,
        next_cursor: _Optional[str] = ...,
    ) -> None: ...

class DeleteScalingGroupSnapshotRequest(_message.Message):
    __slots__ = ("snapshot_id",)
    SNAPSHOT_ID_FIELD_NUMBER: _ClassVar[int]
    snapshot_id: str
    def __init__(self, snapshot_id: _Optional[str] = ...) -> None: ...

class DeleteScalingGroupSnapshotResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
