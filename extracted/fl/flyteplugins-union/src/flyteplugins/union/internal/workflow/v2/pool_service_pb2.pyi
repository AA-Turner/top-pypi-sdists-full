from buf.validate import validate_pb2 as _validate_pb2
from flyteidl2.core import tasks_pb2 as _tasks_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class PoolShortfallReason(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    POOL_SHORTFALL_REASON_UNSPECIFIED: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_WAITING_FOR_NODE: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_POD_FAILING: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_NO_ACTIVE_QUEUE: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_NO_CLUSTER: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_NO_CAPACITY: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_MAX_REPLICAS: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_ORG_CAP: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_NOT_CONFIGURED: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_NOT_REPORTING: _ClassVar[PoolShortfallReason]
    POOL_SHORTFALL_REASON_VERSION_SWITCH: _ClassVar[PoolShortfallReason]
POOL_SHORTFALL_REASON_UNSPECIFIED: PoolShortfallReason
POOL_SHORTFALL_REASON_WAITING_FOR_NODE: PoolShortfallReason
POOL_SHORTFALL_REASON_POD_FAILING: PoolShortfallReason
POOL_SHORTFALL_REASON_NO_ACTIVE_QUEUE: PoolShortfallReason
POOL_SHORTFALL_REASON_NO_CLUSTER: PoolShortfallReason
POOL_SHORTFALL_REASON_NO_CAPACITY: PoolShortfallReason
POOL_SHORTFALL_REASON_MAX_REPLICAS: PoolShortfallReason
POOL_SHORTFALL_REASON_ORG_CAP: PoolShortfallReason
POOL_SHORTFALL_REASON_NOT_CONFIGURED: PoolShortfallReason
POOL_SHORTFALL_REASON_NOT_REPORTING: PoolShortfallReason
POOL_SHORTFALL_REASON_VERSION_SWITCH: PoolShortfallReason

class PoolSelector(_message.Message):
    __slots__ = ["organization", "sandbox"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    SANDBOX_FIELD_NUMBER: _ClassVar[int]
    organization: str
    sandbox: SandboxPool
    def __init__(self, organization: _Optional[str] = ..., sandbox: _Optional[_Union[SandboxPool, _Mapping]] = ...) -> None: ...

class SandboxPool(_message.Message):
    __slots__ = ["runtime"]
    RUNTIME_FIELD_NUMBER: _ClassVar[int]
    runtime: _tasks_pb2.WorkerKind
    def __init__(self, runtime: _Optional[_Union[_tasks_pb2.WorkerKind, str]] = ...) -> None: ...

class SetPoolPrewarmRequest(_message.Message):
    __slots__ = ["pool", "cluster_pool", "replicas", "idle_ttl_seconds", "fixed"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    REPLICAS_FIELD_NUMBER: _ClassVar[int]
    IDLE_TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    FIXED_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    replicas: int
    idle_ttl_seconds: int
    fixed: bool
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ..., replicas: _Optional[int] = ..., idle_ttl_seconds: _Optional[int] = ..., fixed: bool = ...) -> None: ...

class SetPoolPrewarmResponse(_message.Message):
    __slots__ = ["prewarm"]
    PREWARM_FIELD_NUMBER: _ClassVar[int]
    prewarm: PoolPrewarm
    def __init__(self, prewarm: _Optional[_Union[PoolPrewarm, _Mapping]] = ...) -> None: ...

class GetPoolPrewarmRequest(_message.Message):
    __slots__ = ["pool", "cluster_pool"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ...) -> None: ...

class GetPoolPrewarmResponse(_message.Message):
    __slots__ = ["prewarm"]
    PREWARM_FIELD_NUMBER: _ClassVar[int]
    prewarm: PoolPrewarm
    def __init__(self, prewarm: _Optional[_Union[PoolPrewarm, _Mapping]] = ...) -> None: ...

class ListPoolPrewarmsRequest(_message.Message):
    __slots__ = ["organization"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    organization: str
    def __init__(self, organization: _Optional[str] = ...) -> None: ...

class ListPoolPrewarmsResponse(_message.Message):
    __slots__ = ["prewarms"]
    PREWARMS_FIELD_NUMBER: _ClassVar[int]
    prewarms: _containers.RepeatedCompositeFieldContainer[PoolPrewarm]
    def __init__(self, prewarms: _Optional[_Iterable[_Union[PoolPrewarm, _Mapping]]] = ...) -> None: ...

class PoolPrewarm(_message.Message):
    __slots__ = ["pool", "cluster_pool", "replicas", "idle_ttl_seconds", "updated_at", "fixed", "status"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    REPLICAS_FIELD_NUMBER: _ClassVar[int]
    IDLE_TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    FIXED_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    replicas: int
    idle_ttl_seconds: int
    updated_at: _timestamp_pb2.Timestamp
    fixed: bool
    status: PoolPrewarmStatus
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ..., replicas: _Optional[int] = ..., idle_ttl_seconds: _Optional[int] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., fixed: bool = ..., status: _Optional[_Union[PoolPrewarmStatus, _Mapping]] = ...) -> None: ...

class PoolPrewarmStatus(_message.Message):
    __slots__ = ["wanted", "running", "starting", "reasons"]
    WANTED_FIELD_NUMBER: _ClassVar[int]
    RUNNING_FIELD_NUMBER: _ClassVar[int]
    STARTING_FIELD_NUMBER: _ClassVar[int]
    REASONS_FIELD_NUMBER: _ClassVar[int]
    wanted: int
    running: int
    starting: int
    reasons: _containers.RepeatedCompositeFieldContainer[PoolShortfall]
    def __init__(self, wanted: _Optional[int] = ..., running: _Optional[int] = ..., starting: _Optional[int] = ..., reasons: _Optional[_Iterable[_Union[PoolShortfall, _Mapping]]] = ...) -> None: ...

class PoolShortfall(_message.Message):
    __slots__ = ["reason", "replicas", "code", "message"]
    REASON_FIELD_NUMBER: _ClassVar[int]
    REPLICAS_FIELD_NUMBER: _ClassVar[int]
    CODE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    reason: PoolShortfallReason
    replicas: int
    code: str
    message: str
    def __init__(self, reason: _Optional[_Union[PoolShortfallReason, str]] = ..., replicas: _Optional[int] = ..., code: _Optional[str] = ..., message: _Optional[str] = ...) -> None: ...

class SandboxPoolSpec(_message.Message):
    __slots__ = ["image", "template", "concurrency", "max_replicas"]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    TEMPLATE_FIELD_NUMBER: _ClassVar[int]
    CONCURRENCY_FIELD_NUMBER: _ClassVar[int]
    MAX_REPLICAS_FIELD_NUMBER: _ClassVar[int]
    image: str
    template: str
    concurrency: int
    max_replicas: int
    def __init__(self, image: _Optional[str] = ..., template: _Optional[str] = ..., concurrency: _Optional[int] = ..., max_replicas: _Optional[int] = ...) -> None: ...

class SetSandboxPoolRequest(_message.Message):
    __slots__ = ["pool", "cluster_pool", "spec"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    spec: SandboxPoolSpec
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ..., spec: _Optional[_Union[SandboxPoolSpec, _Mapping]] = ...) -> None: ...

class SetSandboxPoolResponse(_message.Message):
    __slots__ = ["pool"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    pool: SandboxPoolRecord
    def __init__(self, pool: _Optional[_Union[SandboxPoolRecord, _Mapping]] = ...) -> None: ...

class DeleteSandboxPoolRequest(_message.Message):
    __slots__ = ["pool", "cluster_pool"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ...) -> None: ...

class DeleteSandboxPoolResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class ListSandboxPoolsRequest(_message.Message):
    __slots__ = ["organization"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    organization: str
    def __init__(self, organization: _Optional[str] = ...) -> None: ...

class ListSandboxPoolsResponse(_message.Message):
    __slots__ = ["pools"]
    POOLS_FIELD_NUMBER: _ClassVar[int]
    pools: _containers.RepeatedCompositeFieldContainer[SandboxPoolRecord]
    def __init__(self, pools: _Optional[_Iterable[_Union[SandboxPoolRecord, _Mapping]]] = ...) -> None: ...

class SandboxPoolRecord(_message.Message):
    __slots__ = ["pool", "cluster_pool", "spec", "updated_at"]
    POOL_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    pool: PoolSelector
    cluster_pool: str
    spec: SandboxPoolSpec
    updated_at: _timestamp_pb2.Timestamp
    def __init__(self, pool: _Optional[_Union[PoolSelector, _Mapping]] = ..., cluster_pool: _Optional[str] = ..., spec: _Optional[_Union[SandboxPoolSpec, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
