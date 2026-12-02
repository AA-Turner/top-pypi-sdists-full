from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import accelerator_definition_pb2 as _accelerator_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import identity_pb2 as _identity_pb2
from flyteidl2.common import identifier_pb2 as _identifier_pb2_1
from flyteidl2.common import list_pb2 as _list_pb2
from flyteidl2.core import tasks_pb2 as _tasks_pb2
from flyteidl2.settings import settings_definition_pb2 as _settings_definition_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Priority(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PRIORITY_UNSPECIFIED: _ClassVar[Priority]
    PRIORITY_MIN: _ClassVar[Priority]
    PRIORITY_MEDIUM: _ClassVar[Priority]
    PRIORITY_MAX: _ClassVar[Priority]

class FairnessAlgorithm(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    FAIRNESS_ALGORITHM_UNSPECIFIED: _ClassVar[FairnessAlgorithm]
    FAIRNESS_ALGORITHM_ROUND_ROBIN: _ClassVar[FairnessAlgorithm]
    FAIRNESS_ALGORITHM_SHUFFLE_INTERLEAVE: _ClassVar[FairnessAlgorithm]

class QueueState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    QUEUE_STATE_UNSPECIFIED: _ClassVar[QueueState]
    QUEUE_STATE_ACTIVE: _ClassVar[QueueState]
    QUEUE_STATE_DRAINING: _ClassVar[QueueState]
    QUEUE_STATE_DRAINED: _ClassVar[QueueState]
    QUEUE_STATE_DELETING: _ClassVar[QueueState]
    QUEUE_STATE_DELETED: _ClassVar[QueueState]

class SchedulingAlgorithm(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    SCHEDULING_ALGORITHM_UNSPECIFIED: _ClassVar[SchedulingAlgorithm]
    SCHEDULING_ALGORITHM_STRICT_FIFO: _ClassVar[SchedulingAlgorithm]
    SCHEDULING_ALGORITHM_GREEDY_CAPACITY: _ClassVar[SchedulingAlgorithm]

class HeadBlockReason(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    HEAD_BLOCK_REASON_UNSPECIFIED: _ClassVar[HeadBlockReason]
    HEAD_BLOCK_REASON_QUEUE_BUDGET: _ClassVar[HeadBlockReason]
    HEAD_BLOCK_REASON_CLUSTER_CAPACITY: _ClassVar[HeadBlockReason]
PRIORITY_UNSPECIFIED: Priority
PRIORITY_MIN: Priority
PRIORITY_MEDIUM: Priority
PRIORITY_MAX: Priority
FAIRNESS_ALGORITHM_UNSPECIFIED: FairnessAlgorithm
FAIRNESS_ALGORITHM_ROUND_ROBIN: FairnessAlgorithm
FAIRNESS_ALGORITHM_SHUFFLE_INTERLEAVE: FairnessAlgorithm
QUEUE_STATE_UNSPECIFIED: QueueState
QUEUE_STATE_ACTIVE: QueueState
QUEUE_STATE_DRAINING: QueueState
QUEUE_STATE_DRAINED: QueueState
QUEUE_STATE_DELETING: QueueState
QUEUE_STATE_DELETED: QueueState
SCHEDULING_ALGORITHM_UNSPECIFIED: SchedulingAlgorithm
SCHEDULING_ALGORITHM_STRICT_FIFO: SchedulingAlgorithm
SCHEDULING_ALGORITHM_GREEDY_CAPACITY: SchedulingAlgorithm
HEAD_BLOCK_REASON_UNSPECIFIED: HeadBlockReason
HEAD_BLOCK_REASON_QUEUE_BUDGET: HeadBlockReason
HEAD_BLOCK_REASON_CLUSTER_CAPACITY: HeadBlockReason

class QueueStatus(_message.Message):
    __slots__ = ["state", "available_clusters", "cluster_managed", "state_generation"]
    STATE_FIELD_NUMBER: _ClassVar[int]
    AVAILABLE_CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_MANAGED_FIELD_NUMBER: _ClassVar[int]
    STATE_GENERATION_FIELD_NUMBER: _ClassVar[int]
    state: QueueState
    available_clusters: _containers.RepeatedCompositeFieldContainer[_identifier_pb2.ClusterIdentifier]
    cluster_managed: bool
    state_generation: int
    def __init__(self, state: _Optional[_Union[QueueState, str]] = ..., available_clusters: _Optional[_Iterable[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]]] = ..., cluster_managed: bool = ..., state_generation: _Optional[int] = ...) -> None: ...

class Queue(_message.Message):
    __slots__ = ["id", "spec", "status", "created_at", "updated_at", "deleted_at", "authorship"]
    ID_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    AUTHORSHIP_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    spec: QueueSpec
    status: QueueStatus
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    deleted_at: _timestamp_pb2.Timestamp
    authorship: _identity_pb2.Authorship
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., spec: _Optional[_Union[QueueSpec, _Mapping]] = ..., status: _Optional[_Union[QueueStatus, _Mapping]] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., authorship: _Optional[_Union[_identity_pb2.Authorship, _Mapping]] = ...) -> None: ...

class QueueSpec(_message.Message):
    __slots__ = ["run_concurrency", "action_concurrency", "depth", "priority", "fairness", "clusters", "cluster_pool_name", "max_resources", "max_accelerators", "scheduling"]
    RUN_CONCURRENCY_FIELD_NUMBER: _ClassVar[int]
    ACTION_CONCURRENCY_FIELD_NUMBER: _ClassVar[int]
    DEPTH_FIELD_NUMBER: _ClassVar[int]
    PRIORITY_FIELD_NUMBER: _ClassVar[int]
    FAIRNESS_FIELD_NUMBER: _ClassVar[int]
    CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_NAME_FIELD_NUMBER: _ClassVar[int]
    MAX_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    MAX_ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    SCHEDULING_FIELD_NUMBER: _ClassVar[int]
    run_concurrency: int
    action_concurrency: int
    depth: int
    priority: Priority
    fairness: FairnessAlgorithm
    clusters: _containers.RepeatedScalarFieldContainer[str]
    cluster_pool_name: str
    max_resources: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    max_accelerators: _containers.RepeatedCompositeFieldContainer[_accelerator_definition_pb2.AcceleratorCapacity]
    scheduling: SchedulingAlgorithm
    def __init__(self, run_concurrency: _Optional[int] = ..., action_concurrency: _Optional[int] = ..., depth: _Optional[int] = ..., priority: _Optional[_Union[Priority, str]] = ..., fairness: _Optional[_Union[FairnessAlgorithm, str]] = ..., clusters: _Optional[_Iterable[str]] = ..., cluster_pool_name: _Optional[str] = ..., max_resources: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., max_accelerators: _Optional[_Iterable[_Union[_accelerator_definition_pb2.AcceleratorCapacity, _Mapping]]] = ..., scheduling: _Optional[_Union[SchedulingAlgorithm, str]] = ...) -> None: ...

class QueueMetrics(_message.Message):
    __slots__ = ["id", "runs_in_flight", "actions_in_flight", "current_depth", "observed_at", "in_flight_resources", "max_resources", "scheduling", "head_blocked", "head_blocked_since", "head_blocked_action", "head_blocked_reason", "head_blocked_demand", "in_flight_accelerators", "max_accelerators"]
    ID_FIELD_NUMBER: _ClassVar[int]
    RUNS_IN_FLIGHT_FIELD_NUMBER: _ClassVar[int]
    ACTIONS_IN_FLIGHT_FIELD_NUMBER: _ClassVar[int]
    CURRENT_DEPTH_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    IN_FLIGHT_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    MAX_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    SCHEDULING_FIELD_NUMBER: _ClassVar[int]
    HEAD_BLOCKED_FIELD_NUMBER: _ClassVar[int]
    HEAD_BLOCKED_SINCE_FIELD_NUMBER: _ClassVar[int]
    HEAD_BLOCKED_ACTION_FIELD_NUMBER: _ClassVar[int]
    HEAD_BLOCKED_REASON_FIELD_NUMBER: _ClassVar[int]
    HEAD_BLOCKED_DEMAND_FIELD_NUMBER: _ClassVar[int]
    IN_FLIGHT_ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    MAX_ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    runs_in_flight: int
    actions_in_flight: int
    current_depth: int
    observed_at: _timestamp_pb2.Timestamp
    in_flight_resources: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    max_resources: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    scheduling: SchedulingAlgorithm
    head_blocked: bool
    head_blocked_since: _timestamp_pb2.Timestamp
    head_blocked_action: _identifier_pb2.ActionIdentifier
    head_blocked_reason: HeadBlockReason
    head_blocked_demand: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    in_flight_accelerators: _containers.RepeatedCompositeFieldContainer[_accelerator_definition_pb2.AcceleratorCapacity]
    max_accelerators: _containers.RepeatedCompositeFieldContainer[_accelerator_definition_pb2.AcceleratorCapacity]
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., runs_in_flight: _Optional[int] = ..., actions_in_flight: _Optional[int] = ..., current_depth: _Optional[int] = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., in_flight_resources: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., max_resources: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., scheduling: _Optional[_Union[SchedulingAlgorithm, str]] = ..., head_blocked: bool = ..., head_blocked_since: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., head_blocked_action: _Optional[_Union[_identifier_pb2.ActionIdentifier, _Mapping]] = ..., head_blocked_reason: _Optional[_Union[HeadBlockReason, str]] = ..., head_blocked_demand: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., in_flight_accelerators: _Optional[_Iterable[_Union[_accelerator_definition_pb2.AcceleratorCapacity, _Mapping]]] = ..., max_accelerators: _Optional[_Iterable[_Union[_accelerator_definition_pb2.AcceleratorCapacity, _Mapping]]] = ...) -> None: ...

class CreateQueueRequest(_message.Message):
    __slots__ = ["id", "spec", "state"]
    ID_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    spec: QueueSpec
    state: QueueState
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., spec: _Optional[_Union[QueueSpec, _Mapping]] = ..., state: _Optional[_Union[QueueState, str]] = ...) -> None: ...

class CreateQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class UpdateQueueRequest(_message.Message):
    __slots__ = ["id", "spec"]
    ID_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    spec: QueueSpec
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., spec: _Optional[_Union[QueueSpec, _Mapping]] = ...) -> None: ...

class UpdateQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class GetQueueRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ...) -> None: ...

class GetQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class UpdateQueueStateRequest(_message.Message):
    __slots__ = ["id", "state", "expected_state_generation"]
    ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_STATE_GENERATION_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    state: QueueState
    expected_state_generation: int
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., state: _Optional[_Union[QueueState, str]] = ..., expected_state_generation: _Optional[int] = ...) -> None: ...

class UpdateQueueStateResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class DeleteQueueRequest(_message.Message):
    __slots__ = ["id", "expected_state_generation"]
    ID_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_STATE_GENERATION_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    expected_state_generation: int
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ..., expected_state_generation: _Optional[int] = ...) -> None: ...

class DeleteQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class UndeleteQueueRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.QueueIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.QueueIdentifier, _Mapping]] = ...) -> None: ...

class UndeleteQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...

class ListQueuesRequest(_message.Message):
    __slots__ = ["organization", "request"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    organization: str
    request: _list_pb2.ListRequest
    def __init__(self, organization: _Optional[str] = ..., request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ListQueuesResponse(_message.Message):
    __slots__ = ["queues", "token"]
    QUEUES_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    queues: _containers.RepeatedCompositeFieldContainer[Queue]
    token: str
    def __init__(self, queues: _Optional[_Iterable[_Union[Queue, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class WatchQueueMetricsRequest(_message.Message):
    __slots__ = ["pool_id", "queue_names"]
    POOL_ID_FIELD_NUMBER: _ClassVar[int]
    QUEUE_NAMES_FIELD_NUMBER: _ClassVar[int]
    pool_id: _identifier_pb2.ClusterPoolIdentifier
    queue_names: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, pool_id: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ..., queue_names: _Optional[_Iterable[str]] = ...) -> None: ...

class WatchQueueMetricsResponse(_message.Message):
    __slots__ = ["metrics"]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    metrics: _containers.RepeatedCompositeFieldContainer[QueueMetrics]
    def __init__(self, metrics: _Optional[_Iterable[_Union[QueueMetrics, _Mapping]]] = ...) -> None: ...

class ResolveQueueRequest(_message.Message):
    __slots__ = ["queue_name", "run_id", "setting_key", "include_deleted"]
    QUEUE_NAME_FIELD_NUMBER: _ClassVar[int]
    RUN_ID_FIELD_NUMBER: _ClassVar[int]
    SETTING_KEY_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    queue_name: str
    run_id: _identifier_pb2_1.RunIdentifier
    setting_key: _settings_definition_pb2.SettingsKey
    include_deleted: bool
    def __init__(self, queue_name: _Optional[str] = ..., run_id: _Optional[_Union[_identifier_pb2_1.RunIdentifier, _Mapping]] = ..., setting_key: _Optional[_Union[_settings_definition_pb2.SettingsKey, _Mapping]] = ..., include_deleted: bool = ...) -> None: ...

class ResolveQueueResponse(_message.Message):
    __slots__ = ["queue"]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    queue: Queue
    def __init__(self, queue: _Optional[_Union[Queue, _Mapping]] = ...) -> None: ...
