from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import shared_definition_pb2 as _shared_definition_pb2
from flyteplugins.union.internal.common import cluster_pb2 as _cluster_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import identity_pb2 as _identity_pb2
from google.protobuf import struct_pb2 as _struct_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class State(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    STATE_UNSPECIFIED: _ClassVar[State]
    STATE_ENABLED: _ClassVar[State]
    STATE_DISABLED: _ClassVar[State]

class ClusterState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLUSTER_STATE_UNSPECIFIED: _ClassVar[ClusterState]
    CLUSTER_STATE_ACTIVE: _ClassVar[ClusterState]
    CLUSTER_STATE_DRAINING: _ClassVar[ClusterState]
    CLUSTER_STATE_DRAINED: _ClassVar[ClusterState]
    CLUSTER_STATE_DELETING: _ClassVar[ClusterState]
    CLUSTER_STATE_DELETED: _ClassVar[ClusterState]

class DrainWorkloadType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    DRAIN_WORKLOAD_TYPE_UNSPECIFIED: _ClassVar[DrainWorkloadType]
    DRAIN_WORKLOAD_TYPE_RUNS: _ClassVar[DrainWorkloadType]
    DRAIN_WORKLOAD_TYPE_APPS: _ClassVar[DrainWorkloadType]

class TunnelStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    TUNNEL_STATUS_UNSPECIFIED: _ClassVar[TunnelStatus]
    TUNNEL_STATUS_CREATED: _ClassVar[TunnelStatus]
    TUNNEL_STATUS_ONLINE: _ClassVar[TunnelStatus]
STATE_UNSPECIFIED: State
STATE_ENABLED: State
STATE_DISABLED: State
CLUSTER_STATE_UNSPECIFIED: ClusterState
CLUSTER_STATE_ACTIVE: ClusterState
CLUSTER_STATE_DRAINING: ClusterState
CLUSTER_STATE_DRAINED: ClusterState
CLUSTER_STATE_DELETING: ClusterState
CLUSTER_STATE_DELETED: ClusterState
DRAIN_WORKLOAD_TYPE_UNSPECIFIED: DrainWorkloadType
DRAIN_WORKLOAD_TYPE_RUNS: DrainWorkloadType
DRAIN_WORKLOAD_TYPE_APPS: DrainWorkloadType
TUNNEL_STATUS_UNSPECIFIED: TunnelStatus
TUNNEL_STATUS_CREATED: TunnelStatus
TUNNEL_STATUS_ONLINE: TunnelStatus

class Spec(_message.Message):
    __slots__ = ["id", "state", "assigned_config_id", "dataplane_ingress_enabled", "dataplane_ingress_url"]
    ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    ASSIGNED_CONFIG_ID_FIELD_NUMBER: _ClassVar[int]
    DATAPLANE_INGRESS_ENABLED_FIELD_NUMBER: _ClassVar[int]
    DATAPLANE_INGRESS_URL_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterIdentifier
    state: State
    assigned_config_id: str
    dataplane_ingress_enabled: bool
    dataplane_ingress_url: str
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., state: _Optional[_Union[State, str]] = ..., assigned_config_id: _Optional[str] = ..., dataplane_ingress_enabled: bool = ..., dataplane_ingress_url: _Optional[str] = ...) -> None: ...

class DataplaneConnectionConfig(_message.Message):
    __slots__ = ["host", "insecure", "insecure_skip_verify", "apps"]
    class Apps(_message.Message):
        __slots__ = ["domain", "insecure"]
        DOMAIN_FIELD_NUMBER: _ClassVar[int]
        INSECURE_FIELD_NUMBER: _ClassVar[int]
        domain: str
        insecure: bool
        def __init__(self, domain: _Optional[str] = ..., insecure: bool = ...) -> None: ...
    HOST_FIELD_NUMBER: _ClassVar[int]
    INSECURE_FIELD_NUMBER: _ClassVar[int]
    INSECURE_SKIP_VERIFY_FIELD_NUMBER: _ClassVar[int]
    APPS_FIELD_NUMBER: _ClassVar[int]
    host: str
    insecure: bool
    insecure_skip_verify: bool
    apps: DataplaneConnectionConfig.Apps
    def __init__(self, host: _Optional[str] = ..., insecure: bool = ..., insecure_skip_verify: bool = ..., apps: _Optional[_Union[DataplaneConnectionConfig.Apps, _Mapping]] = ...) -> None: ...

class SyncedConfigInfo(_message.Message):
    __slots__ = ["config_id", "synced_at"]
    CONFIG_ID_FIELD_NUMBER: _ClassVar[int]
    SYNCED_AT_FIELD_NUMBER: _ClassVar[int]
    config_id: str
    synced_at: _timestamp_pb2.Timestamp
    def __init__(self, config_id: _Optional[str] = ..., synced_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class BuildInfo(_message.Message):
    __slots__ = ["build", "version", "build_time", "git_branch"]
    BUILD_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    BUILD_TIME_FIELD_NUMBER: _ClassVar[int]
    GIT_BRANCH_FIELD_NUMBER: _ClassVar[int]
    build: str
    version: str
    build_time: _timestamp_pb2.Timestamp
    git_branch: str
    def __init__(self, build: _Optional[str] = ..., version: _Optional[str] = ..., build_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., git_branch: _Optional[str] = ...) -> None: ...

class DeploymentInfo(_message.Message):
    __slots__ = ["helm_chart_version", "helm_app_version", "build_info"]
    HELM_CHART_VERSION_FIELD_NUMBER: _ClassVar[int]
    HELM_APP_VERSION_FIELD_NUMBER: _ClassVar[int]
    BUILD_INFO_FIELD_NUMBER: _ClassVar[int]
    helm_chart_version: str
    helm_app_version: str
    build_info: BuildInfo
    def __init__(self, helm_chart_version: _Optional[str] = ..., helm_app_version: _Optional[str] = ..., build_info: _Optional[_Union[BuildInfo, _Mapping]] = ...) -> None: ...

class Status(_message.Message):
    __slots__ = ["health", "capabilities", "union_operator_info", "propeller_info", "state", "secure_tunnel", "unhealthy_reasons", "snapshot_aggregate", "identity_info", "monitoring_info", "operator_cluster_data", "synced_config", "deployment_info", "dataplane_ingress_endpoint_ready", "connection_config"]
    class Health(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
        __slots__ = []
        UNKNOWN: _ClassVar[Status.Health]
        HEALTHY: _ClassVar[Status.Health]
        UNHEALTHY: _ClassVar[Status.Health]
    UNKNOWN: Status.Health
    HEALTHY: Status.Health
    UNHEALTHY: Status.Health
    class MonitoringInfo(_message.Message):
        __slots__ = ["name", "health", "unhealthy_reason", "consecutive_failures"]
        NAME_FIELD_NUMBER: _ClassVar[int]
        HEALTH_FIELD_NUMBER: _ClassVar[int]
        UNHEALTHY_REASON_FIELD_NUMBER: _ClassVar[int]
        CONSECUTIVE_FAILURES_FIELD_NUMBER: _ClassVar[int]
        name: str
        health: Status.Health
        unhealthy_reason: str
        consecutive_failures: int
        def __init__(self, name: _Optional[str] = ..., health: _Optional[_Union[Status.Health, str]] = ..., unhealthy_reason: _Optional[str] = ..., consecutive_failures: _Optional[int] = ...) -> None: ...
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    CAPABILITIES_FIELD_NUMBER: _ClassVar[int]
    UNION_OPERATOR_INFO_FIELD_NUMBER: _ClassVar[int]
    PROPELLER_INFO_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    SECURE_TUNNEL_FIELD_NUMBER: _ClassVar[int]
    UNHEALTHY_REASONS_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_AGGREGATE_FIELD_NUMBER: _ClassVar[int]
    IDENTITY_INFO_FIELD_NUMBER: _ClassVar[int]
    MONITORING_INFO_FIELD_NUMBER: _ClassVar[int]
    OPERATOR_CLUSTER_DATA_FIELD_NUMBER: _ClassVar[int]
    SYNCED_CONFIG_FIELD_NUMBER: _ClassVar[int]
    DEPLOYMENT_INFO_FIELD_NUMBER: _ClassVar[int]
    DATAPLANE_INGRESS_ENDPOINT_READY_FIELD_NUMBER: _ClassVar[int]
    CONNECTION_CONFIG_FIELD_NUMBER: _ClassVar[int]
    health: Status.Health
    capabilities: Capabilities
    union_operator_info: PodGroup
    propeller_info: PodGroup
    state: State
    secure_tunnel: SecureTunnel
    unhealthy_reasons: _containers.RepeatedScalarFieldContainer[str]
    snapshot_aggregate: SnapshotAggregate
    identity_info: IdentityInfo
    monitoring_info: _containers.RepeatedCompositeFieldContainer[Status.MonitoringInfo]
    operator_cluster_data: OperatorClusterData
    synced_config: SyncedConfigInfo
    deployment_info: DeploymentInfo
    dataplane_ingress_endpoint_ready: bool
    connection_config: DataplaneConnectionConfig
    def __init__(self, health: _Optional[_Union[Status.Health, str]] = ..., capabilities: _Optional[_Union[Capabilities, _Mapping]] = ..., union_operator_info: _Optional[_Union[PodGroup, _Mapping]] = ..., propeller_info: _Optional[_Union[PodGroup, _Mapping]] = ..., state: _Optional[_Union[State, str]] = ..., secure_tunnel: _Optional[_Union[SecureTunnel, _Mapping]] = ..., unhealthy_reasons: _Optional[_Iterable[str]] = ..., snapshot_aggregate: _Optional[_Union[SnapshotAggregate, _Mapping]] = ..., identity_info: _Optional[_Union[IdentityInfo, _Mapping]] = ..., monitoring_info: _Optional[_Iterable[_Union[Status.MonitoringInfo, _Mapping]]] = ..., operator_cluster_data: _Optional[_Union[OperatorClusterData, _Mapping]] = ..., synced_config: _Optional[_Union[SyncedConfigInfo, _Mapping]] = ..., deployment_info: _Optional[_Union[DeploymentInfo, _Mapping]] = ..., dataplane_ingress_endpoint_ready: bool = ..., connection_config: _Optional[_Union[DataplaneConnectionConfig, _Mapping]] = ...) -> None: ...

class WorkloadDrainStatus(_message.Message):
    __slots__ = ["drained", "reported_at"]
    DRAINED_FIELD_NUMBER: _ClassVar[int]
    REPORTED_AT_FIELD_NUMBER: _ClassVar[int]
    drained: bool
    reported_at: _timestamp_pb2.Timestamp
    def __init__(self, drained: bool = ..., reported_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class WorkloadsDrainStatus(_message.Message):
    __slots__ = ["runs", "apps"]
    RUNS_FIELD_NUMBER: _ClassVar[int]
    APPS_FIELD_NUMBER: _ClassVar[int]
    runs: WorkloadDrainStatus
    apps: WorkloadDrainStatus
    def __init__(self, runs: _Optional[_Union[WorkloadDrainStatus, _Mapping]] = ..., apps: _Optional[_Union[WorkloadDrainStatus, _Mapping]] = ...) -> None: ...

class ClusterDrainStatus(_message.Message):
    __slots__ = ["overall_state", "workloads", "generation"]
    OVERALL_STATE_FIELD_NUMBER: _ClassVar[int]
    WORKLOADS_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    overall_state: ClusterState
    workloads: WorkloadsDrainStatus
    generation: int
    def __init__(self, overall_state: _Optional[_Union[ClusterState, str]] = ..., workloads: _Optional[_Union[WorkloadsDrainStatus, _Mapping]] = ..., generation: _Optional[int] = ...) -> None: ...

class SecureTunnel(_message.Message):
    __slots__ = ["id", "status", "public_url"]
    ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    PUBLIC_URL_FIELD_NUMBER: _ClassVar[int]
    id: str
    status: TunnelStatus
    public_url: str
    def __init__(self, id: _Optional[str] = ..., status: _Optional[_Union[TunnelStatus, str]] = ..., public_url: _Optional[str] = ...) -> None: ...

class Cluster(_message.Message):
    __slots__ = ["spec", "status", "queues", "pool", "deleted_at", "drain_status", "authorship", "cloud"]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    QUEUES_FIELD_NUMBER: _ClassVar[int]
    POOL_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    DRAIN_STATUS_FIELD_NUMBER: _ClassVar[int]
    AUTHORSHIP_FIELD_NUMBER: _ClassVar[int]
    CLOUD_FIELD_NUMBER: _ClassVar[int]
    spec: Spec
    status: Status
    queues: _containers.RepeatedCompositeFieldContainer[_identifier_pb2.QueueIdentifier]
    pool: _identifier_pb2.ClusterPoolIdentifier
    deleted_at: _timestamp_pb2.Timestamp
    drain_status: ClusterDrainStatus
    authorship: _identity_pb2.Authorship
    cloud: _shared_definition_pb2.Cloud
    def __init__(self, spec: _Optional[_Union[Spec, _Mapping]] = ..., status: _Optional[_Union[Status, _Mapping]] = ..., queues: _Optional[_Iterable[_Union[_identifier_pb2.QueueIdentifier, _Mapping]]] = ..., pool: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ..., deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., drain_status: _Optional[_Union[ClusterDrainStatus, _Mapping]] = ..., authorship: _Optional[_Union[_identity_pb2.Authorship, _Mapping]] = ..., cloud: _Optional[_Union[_shared_definition_pb2.Cloud, str]] = ...) -> None: ...

class Resources(_message.Message):
    __slots__ = ["cpu_unscaled", "memory_mega", "storage_mega", "ephemeral_storage_mega", "gpu_unscaled", "additional_resources"]
    class AdditionalResourcesEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: int
        def __init__(self, key: _Optional[str] = ..., value: _Optional[int] = ...) -> None: ...
    CPU_UNSCALED_FIELD_NUMBER: _ClassVar[int]
    MEMORY_MEGA_FIELD_NUMBER: _ClassVar[int]
    STORAGE_MEGA_FIELD_NUMBER: _ClassVar[int]
    EPHEMERAL_STORAGE_MEGA_FIELD_NUMBER: _ClassVar[int]
    GPU_UNSCALED_FIELD_NUMBER: _ClassVar[int]
    ADDITIONAL_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    cpu_unscaled: int
    memory_mega: int
    storage_mega: int
    ephemeral_storage_mega: int
    gpu_unscaled: int
    additional_resources: _containers.ScalarMap[str, int]
    def __init__(self, cpu_unscaled: _Optional[int] = ..., memory_mega: _Optional[int] = ..., storage_mega: _Optional[int] = ..., ephemeral_storage_mega: _Optional[int] = ..., gpu_unscaled: _Optional[int] = ..., additional_resources: _Optional[_Mapping[str, int]] = ...) -> None: ...

class Capabilities(_message.Message):
    __slots__ = ["resources", "execution_load", "propeller_config_version", "k8s_plugin_config"]
    RESOURCES_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_LOAD_FIELD_NUMBER: _ClassVar[int]
    PROPELLER_CONFIG_VERSION_FIELD_NUMBER: _ClassVar[int]
    K8S_PLUGIN_CONFIG_FIELD_NUMBER: _ClassVar[int]
    resources: ClusterResources
    execution_load: ExecutionLoad
    propeller_config_version: str
    k8s_plugin_config: _struct_pb2.Struct
    def __init__(self, resources: _Optional[_Union[ClusterResources, _Mapping]] = ..., execution_load: _Optional[_Union[ExecutionLoad, _Mapping]] = ..., propeller_config_version: _Optional[str] = ..., k8s_plugin_config: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class ClusterResources(_message.Message):
    __slots__ = ["capacity", "consumed"]
    CAPACITY_FIELD_NUMBER: _ClassVar[int]
    CONSUMED_FIELD_NUMBER: _ClassVar[int]
    capacity: Resources
    consumed: Resources
    def __init__(self, capacity: _Optional[_Union[Resources, _Mapping]] = ..., consumed: _Optional[_Union[Resources, _Mapping]] = ...) -> None: ...

class ExecutionLoad(_message.Message):
    __slots__ = ["active_executions_count", "active_node_executions_count", "active_task_executions_count"]
    ACTIVE_EXECUTIONS_COUNT_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_NODE_EXECUTIONS_COUNT_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_TASK_EXECUTIONS_COUNT_FIELD_NUMBER: _ClassVar[int]
    active_executions_count: int
    active_node_executions_count: int
    active_task_executions_count: int
    def __init__(self, active_executions_count: _Optional[int] = ..., active_node_executions_count: _Optional[int] = ..., active_task_executions_count: _Optional[int] = ...) -> None: ...

class ContainerTerminationInfo(_message.Message):
    __slots__ = ["exit_code", "signal", "reason", "message", "started_running_at", "finished_running_at"]
    EXIT_CODE_FIELD_NUMBER: _ClassVar[int]
    SIGNAL_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    STARTED_RUNNING_AT_FIELD_NUMBER: _ClassVar[int]
    FINISHED_RUNNING_AT_FIELD_NUMBER: _ClassVar[int]
    exit_code: int
    signal: int
    reason: str
    message: str
    started_running_at: _timestamp_pb2.Timestamp
    finished_running_at: _timestamp_pb2.Timestamp
    def __init__(self, exit_code: _Optional[int] = ..., signal: _Optional[int] = ..., reason: _Optional[str] = ..., message: _Optional[str] = ..., started_running_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., finished_running_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ContainerInfo(_message.Message):
    __slots__ = ["image", "started_running_at", "restart_count", "last_termination_info"]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    STARTED_RUNNING_AT_FIELD_NUMBER: _ClassVar[int]
    RESTART_COUNT_FIELD_NUMBER: _ClassVar[int]
    LAST_TERMINATION_INFO_FIELD_NUMBER: _ClassVar[int]
    image: str
    started_running_at: _timestamp_pb2.Timestamp
    restart_count: int
    last_termination_info: ContainerTerminationInfo
    def __init__(self, image: _Optional[str] = ..., started_running_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., restart_count: _Optional[int] = ..., last_termination_info: _Optional[_Union[ContainerTerminationInfo, _Mapping]] = ...) -> None: ...

class PodInfo(_message.Message):
    __slots__ = ["config_checksum", "created_at", "main_container_info", "version"]
    CONFIG_CHECKSUM_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    MAIN_CONTAINER_INFO_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    config_checksum: str
    created_at: _timestamp_pb2.Timestamp
    main_container_info: ContainerInfo
    version: str
    def __init__(self, config_checksum: _Optional[str] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., main_container_info: _Optional[_Union[ContainerInfo, _Mapping]] = ..., version: _Optional[str] = ...) -> None: ...

class PodGroup(_message.Message):
    __slots__ = ["pod_info"]
    POD_INFO_FIELD_NUMBER: _ClassVar[int]
    pod_info: _containers.RepeatedCompositeFieldContainer[PodInfo]
    def __init__(self, pod_info: _Optional[_Iterable[_Union[PodInfo, _Mapping]]] = ...) -> None: ...

class FlyteMetadata(_message.Message):
    __slots__ = ["project", "domain"]
    PROJECT_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_FIELD_NUMBER: _ClassVar[int]
    project: str
    domain: str
    def __init__(self, project: _Optional[str] = ..., domain: _Optional[str] = ...) -> None: ...

class ResourceSnapshot(_message.Message):
    __slots__ = ["nanocpu", "nanogpu", "memory_byte", "nanogpus"]
    class NanogpusEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: int
        def __init__(self, key: _Optional[str] = ..., value: _Optional[int] = ...) -> None: ...
    NANOCPU_FIELD_NUMBER: _ClassVar[int]
    NANOGPU_FIELD_NUMBER: _ClassVar[int]
    MEMORY_BYTE_FIELD_NUMBER: _ClassVar[int]
    NANOGPUS_FIELD_NUMBER: _ClassVar[int]
    nanocpu: int
    nanogpu: int
    memory_byte: int
    nanogpus: _containers.ScalarMap[str, int]
    def __init__(self, nanocpu: _Optional[int] = ..., nanogpu: _Optional[int] = ..., memory_byte: _Optional[int] = ..., nanogpus: _Optional[_Mapping[str, int]] = ...) -> None: ...

class SnapshotAggregate(_message.Message):
    __slots__ = ["resource_info", "start_at", "end_at"]
    RESOURCE_INFO_FIELD_NUMBER: _ClassVar[int]
    START_AT_FIELD_NUMBER: _ClassVar[int]
    END_AT_FIELD_NUMBER: _ClassVar[int]
    resource_info: _containers.RepeatedCompositeFieldContainer[ResourceInfo]
    start_at: _timestamp_pb2.Timestamp
    end_at: _timestamp_pb2.Timestamp
    def __init__(self, resource_info: _Optional[_Iterable[_Union[ResourceInfo, _Mapping]]] = ..., start_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., end_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ResourceInfo(_message.Message):
    __slots__ = ["flyte_metadata", "used", "allocated", "billable_second"]
    FLYTE_METADATA_FIELD_NUMBER: _ClassVar[int]
    USED_FIELD_NUMBER: _ClassVar[int]
    ALLOCATED_FIELD_NUMBER: _ClassVar[int]
    BILLABLE_SECOND_FIELD_NUMBER: _ClassVar[int]
    flyte_metadata: FlyteMetadata
    used: ResourceSnapshot
    allocated: ResourceSnapshot
    billable_second: ResourceSnapshot
    def __init__(self, flyte_metadata: _Optional[_Union[FlyteMetadata, _Mapping]] = ..., used: _Optional[_Union[ResourceSnapshot, _Mapping]] = ..., allocated: _Optional[_Union[ResourceSnapshot, _Mapping]] = ..., billable_second: _Optional[_Union[ResourceSnapshot, _Mapping]] = ...) -> None: ...

class IdentityInfo(_message.Message):
    __slots__ = ["app_id"]
    APP_ID_FIELD_NUMBER: _ClassVar[int]
    app_id: str
    def __init__(self, app_id: _Optional[str] = ...) -> None: ...

class OperatorClusterData(_message.Message):
    __slots__ = ["app_id", "cloud_host_name", "metadata_bucket_prefix", "bucket_name", "bucket_region", "user_role_key", "user_role", "storage_type", "gcp_project_id", "custom_storage_config", "metadata_object_store_ref", "secret_store", "image_registry"]
    APP_ID_FIELD_NUMBER: _ClassVar[int]
    CLOUD_HOST_NAME_FIELD_NUMBER: _ClassVar[int]
    METADATA_BUCKET_PREFIX_FIELD_NUMBER: _ClassVar[int]
    BUCKET_NAME_FIELD_NUMBER: _ClassVar[int]
    BUCKET_REGION_FIELD_NUMBER: _ClassVar[int]
    USER_ROLE_KEY_FIELD_NUMBER: _ClassVar[int]
    USER_ROLE_FIELD_NUMBER: _ClassVar[int]
    STORAGE_TYPE_FIELD_NUMBER: _ClassVar[int]
    GCP_PROJECT_ID_FIELD_NUMBER: _ClassVar[int]
    CUSTOM_STORAGE_CONFIG_FIELD_NUMBER: _ClassVar[int]
    METADATA_OBJECT_STORE_REF_FIELD_NUMBER: _ClassVar[int]
    SECRET_STORE_FIELD_NUMBER: _ClassVar[int]
    IMAGE_REGISTRY_FIELD_NUMBER: _ClassVar[int]
    app_id: str
    cloud_host_name: str
    metadata_bucket_prefix: str
    bucket_name: str
    bucket_region: str
    user_role_key: str
    user_role: str
    storage_type: str
    gcp_project_id: str
    custom_storage_config: str
    metadata_object_store_ref: _cluster_pb2.ObjectStoreRef
    secret_store: _cluster_pb2.SecretStore
    image_registry: _cluster_pb2.ImageRegistry
    def __init__(self, app_id: _Optional[str] = ..., cloud_host_name: _Optional[str] = ..., metadata_bucket_prefix: _Optional[str] = ..., bucket_name: _Optional[str] = ..., bucket_region: _Optional[str] = ..., user_role_key: _Optional[str] = ..., user_role: _Optional[str] = ..., storage_type: _Optional[str] = ..., gcp_project_id: _Optional[str] = ..., custom_storage_config: _Optional[str] = ..., metadata_object_store_ref: _Optional[_Union[_cluster_pb2.ObjectStoreRef, _Mapping]] = ..., secret_store: _Optional[_Union[_cluster_pb2.SecretStore, _Mapping]] = ..., image_registry: _Optional[_Union[_cluster_pb2.ImageRegistry, _Mapping]] = ...) -> None: ...
