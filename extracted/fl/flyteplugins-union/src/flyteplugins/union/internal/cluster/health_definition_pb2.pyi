from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import definition_pb2 as _definition_pb2
from flyteplugins.union.internal.cluster import shared_definition_pb2 as _shared_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import identity_pb2 as _identity_pb2
from flyteplugins.union.internal.common import quantity_pb2 as _quantity_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class HealthStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    HEALTH_STATUS_UNSPECIFIED: _ClassVar[HealthStatus]
    HEALTH_STATUS_HEALTHY: _ClassVar[HealthStatus]
    HEALTH_STATUS_DEGRADED: _ClassVar[HealthStatus]
    HEALTH_STATUS_UNHEALTHY: _ClassVar[HealthStatus]
    HEALTH_STATUS_WAITING: _ClassVar[HealthStatus]

class Component(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    COMPONENT_UNSPECIFIED: _ClassVar[Component]
    COMPONENT_OPERATOR: _ClassVar[Component]
    COMPONENT_PROPELLER: _ClassVar[Component]
    COMPONENT_LEASEWORKER: _ClassVar[Component]
    COMPONENT_WEBHOOK: _ClassVar[Component]
    COMPONENT_PROXY: _ClassVar[Component]
    COMPONENT_DATAPROXY: _ClassVar[Component]
    COMPONENT_GATEWAY: _ClassVar[Component]
    COMPONENT_KOURIER: _ClassVar[Component]
    COMPONENT_KNATIVE: _ClassVar[Component]
    COMPONENT_CONNECTOR_SERVICE: _ClassVar[Component]
    COMPONENT_IMAGE_BUILDER: _ClassVar[Component]
    COMPONENT_SPARK_HISTORY_SERVER: _ClassVar[Component]
    COMPONENT_PROMETHEUS: _ClassVar[Component]
    COMPONENT_CLOUDWATCH_EXPORTER: _ClassVar[Component]
    COMPONENT_FUSE_DEVICE_PLUGIN: _ClassVar[Component]
    COMPONENT_STORAGE: _ClassVar[Component]
    COMPONENT_LOGGING: _ClassVar[Component]
    COMPONENT_CLUSTER_RESOURCE_SYNC: _ClassVar[Component]
    COMPONENT_OTEL_COLLECTOR: _ClassVar[Component]
    COMPONENT_NODE_OTEL_COLLECTOR: _ClassVar[Component]
    COMPONENT_NODE_BOOTSTRAP: _ClassVar[Component]
    COMPONENT_NODE_OBSERVER: _ClassVar[Component]
    COMPONENT_UVOL_BROKER: _ClassVar[Component]
    COMPONENT_MOUNTPOINT: _ClassVar[Component]
    COMPONENT_GPU_FAULT_WATCHER: _ClassVar[Component]
    COMPONENT_KNATIVE_ACTIVATOR: _ClassVar[Component]
    COMPONENT_KNATIVE_AUTOSCALER: _ClassVar[Component]
    COMPONENT_KNATIVE_AUTOSCALER_HPA: _ClassVar[Component]
    COMPONENT_KNATIVE_CONTROLLER: _ClassVar[Component]
    COMPONENT_KNATIVE_WEBHOOK: _ClassVar[Component]

class ComponentCategory(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    COMPONENT_CATEGORY_UNSPECIFIED: _ClassVar[ComponentCategory]
    COMPONENT_CATEGORY_EXECUTION: _ClassVar[ComponentCategory]
    COMPONENT_CATEGORY_DEPENDENCIES: _ClassVar[ComponentCategory]
    COMPONENT_CATEGORY_INFRASTRUCTURE: _ClassVar[ComponentCategory]
    COMPONENT_CATEGORY_OBSERVABILITY: _ClassVar[ComponentCategory]

class Plugin(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    PLUGIN_UNSPECIFIED: _ClassVar[Plugin]
    PLUGIN_RAY: _ClassVar[Plugin]
    PLUGIN_SPARK: _ClassVar[Plugin]
    PLUGIN_DASK: _ClassVar[Plugin]
    PLUGIN_TRAINING: _ClassVar[Plugin]

class ClusterEventType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLUSTER_EVENT_TYPE_UNSPECIFIED: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_HELM_UPGRADE: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_DEPLOYMENT: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_KUBERNETES_UPGRADE: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_CONFIG_CHANGE: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_NODE_POOL_CHANGE: _ClassVar[ClusterEventType]
    CLUSTER_EVENT_TYPE_SCALE_FAILURE: _ClassVar[ClusterEventType]
HEALTH_STATUS_UNSPECIFIED: HealthStatus
HEALTH_STATUS_HEALTHY: HealthStatus
HEALTH_STATUS_DEGRADED: HealthStatus
HEALTH_STATUS_UNHEALTHY: HealthStatus
HEALTH_STATUS_WAITING: HealthStatus
COMPONENT_UNSPECIFIED: Component
COMPONENT_OPERATOR: Component
COMPONENT_PROPELLER: Component
COMPONENT_LEASEWORKER: Component
COMPONENT_WEBHOOK: Component
COMPONENT_PROXY: Component
COMPONENT_DATAPROXY: Component
COMPONENT_GATEWAY: Component
COMPONENT_KOURIER: Component
COMPONENT_KNATIVE: Component
COMPONENT_CONNECTOR_SERVICE: Component
COMPONENT_IMAGE_BUILDER: Component
COMPONENT_SPARK_HISTORY_SERVER: Component
COMPONENT_PROMETHEUS: Component
COMPONENT_CLOUDWATCH_EXPORTER: Component
COMPONENT_FUSE_DEVICE_PLUGIN: Component
COMPONENT_STORAGE: Component
COMPONENT_LOGGING: Component
COMPONENT_CLUSTER_RESOURCE_SYNC: Component
COMPONENT_OTEL_COLLECTOR: Component
COMPONENT_NODE_OTEL_COLLECTOR: Component
COMPONENT_NODE_BOOTSTRAP: Component
COMPONENT_NODE_OBSERVER: Component
COMPONENT_UVOL_BROKER: Component
COMPONENT_MOUNTPOINT: Component
COMPONENT_GPU_FAULT_WATCHER: Component
COMPONENT_KNATIVE_ACTIVATOR: Component
COMPONENT_KNATIVE_AUTOSCALER: Component
COMPONENT_KNATIVE_AUTOSCALER_HPA: Component
COMPONENT_KNATIVE_CONTROLLER: Component
COMPONENT_KNATIVE_WEBHOOK: Component
COMPONENT_CATEGORY_UNSPECIFIED: ComponentCategory
COMPONENT_CATEGORY_EXECUTION: ComponentCategory
COMPONENT_CATEGORY_DEPENDENCIES: ComponentCategory
COMPONENT_CATEGORY_INFRASTRUCTURE: ComponentCategory
COMPONENT_CATEGORY_OBSERVABILITY: ComponentCategory
PLUGIN_UNSPECIFIED: Plugin
PLUGIN_RAY: Plugin
PLUGIN_SPARK: Plugin
PLUGIN_DASK: Plugin
PLUGIN_TRAINING: Plugin
CLUSTER_EVENT_TYPE_UNSPECIFIED: ClusterEventType
CLUSTER_EVENT_TYPE_HELM_UPGRADE: ClusterEventType
CLUSTER_EVENT_TYPE_DEPLOYMENT: ClusterEventType
CLUSTER_EVENT_TYPE_KUBERNETES_UPGRADE: ClusterEventType
CLUSTER_EVENT_TYPE_CONFIG_CHANGE: ClusterEventType
CLUSTER_EVENT_TYPE_NODE_POOL_CHANGE: ClusterEventType
CLUSTER_EVENT_TYPE_SCALE_FAILURE: ClusterEventType

class ClusterHealth(_message.Message):
    __slots__ = ["status", "unhealthy_reasons"]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    UNHEALTHY_REASONS_FIELD_NUMBER: _ClassVar[int]
    status: HealthStatus
    unhealthy_reasons: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, status: _Optional[_Union[HealthStatus, str]] = ..., unhealthy_reasons: _Optional[_Iterable[str]] = ...) -> None: ...

class ClusterHealthDetail(_message.Message):
    __slots__ = ["health", "api_success_rate", "cpu", "memory", "nodes", "pods", "accelerators", "versions", "node_pools", "component_health", "connectors", "plugins", "config"]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    API_SUCCESS_RATE_FIELD_NUMBER: _ClassVar[int]
    CPU_FIELD_NUMBER: _ClassVar[int]
    MEMORY_FIELD_NUMBER: _ClassVar[int]
    NODES_FIELD_NUMBER: _ClassVar[int]
    PODS_FIELD_NUMBER: _ClassVar[int]
    ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    VERSIONS_FIELD_NUMBER: _ClassVar[int]
    NODE_POOLS_FIELD_NUMBER: _ClassVar[int]
    COMPONENT_HEALTH_FIELD_NUMBER: _ClassVar[int]
    CONNECTORS_FIELD_NUMBER: _ClassVar[int]
    PLUGINS_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    health: ClusterHealth
    api_success_rate: float
    cpu: Utilization
    memory: Utilization
    nodes: Utilization
    pods: Utilization
    accelerators: _containers.RepeatedCompositeFieldContainer[AcceleratorMetrics]
    versions: Versions
    node_pools: _containers.RepeatedCompositeFieldContainer[NodepoolUsage]
    component_health: _containers.RepeatedCompositeFieldContainer[ComponentHealth]
    connectors: _containers.RepeatedCompositeFieldContainer[ConnectorHealth]
    plugins: _containers.RepeatedCompositeFieldContainer[PluginHealth]
    config: ClusterConfig
    def __init__(self, health: _Optional[_Union[ClusterHealth, _Mapping]] = ..., api_success_rate: _Optional[float] = ..., cpu: _Optional[_Union[Utilization, _Mapping]] = ..., memory: _Optional[_Union[Utilization, _Mapping]] = ..., nodes: _Optional[_Union[Utilization, _Mapping]] = ..., pods: _Optional[_Union[Utilization, _Mapping]] = ..., accelerators: _Optional[_Iterable[_Union[AcceleratorMetrics, _Mapping]]] = ..., versions: _Optional[_Union[Versions, _Mapping]] = ..., node_pools: _Optional[_Iterable[_Union[NodepoolUsage, _Mapping]]] = ..., component_health: _Optional[_Iterable[_Union[ComponentHealth, _Mapping]]] = ..., connectors: _Optional[_Iterable[_Union[ConnectorHealth, _Mapping]]] = ..., plugins: _Optional[_Iterable[_Union[PluginHealth, _Mapping]]] = ..., config: _Optional[_Union[ClusterConfig, _Mapping]] = ...) -> None: ...

class ClusterSnapshot(_message.Message):
    __slots__ = ["observed_at", "detail", "environment", "components", "accelerator_types", "workload_mix", "footprint", "component_configs"]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    DETAIL_FIELD_NUMBER: _ClassVar[int]
    ENVIRONMENT_FIELD_NUMBER: _ClassVar[int]
    COMPONENTS_FIELD_NUMBER: _ClassVar[int]
    ACCELERATOR_TYPES_FIELD_NUMBER: _ClassVar[int]
    WORKLOAD_MIX_FIELD_NUMBER: _ClassVar[int]
    FOOTPRINT_FIELD_NUMBER: _ClassVar[int]
    COMPONENT_CONFIGS_FIELD_NUMBER: _ClassVar[int]
    observed_at: _timestamp_pb2.Timestamp
    detail: ClusterHealthDetail
    environment: ClusterEnvironmentInfo
    components: _containers.RepeatedCompositeFieldContainer[ComponentInfo]
    accelerator_types: _containers.RepeatedCompositeFieldContainer[AcceleratorType]
    workload_mix: WorkloadMix
    footprint: DataplaneFootprint
    component_configs: _containers.RepeatedCompositeFieldContainer[ComponentConfig]
    def __init__(self, observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., detail: _Optional[_Union[ClusterHealthDetail, _Mapping]] = ..., environment: _Optional[_Union[ClusterEnvironmentInfo, _Mapping]] = ..., components: _Optional[_Iterable[_Union[ComponentInfo, _Mapping]]] = ..., accelerator_types: _Optional[_Iterable[_Union[AcceleratorType, _Mapping]]] = ..., workload_mix: _Optional[_Union[WorkloadMix, _Mapping]] = ..., footprint: _Optional[_Union[DataplaneFootprint, _Mapping]] = ..., component_configs: _Optional[_Iterable[_Union[ComponentConfig, _Mapping]]] = ...) -> None: ...

class Utilization(_message.Message):
    __slots__ = ["used", "capacity"]
    USED_FIELD_NUMBER: _ClassVar[int]
    CAPACITY_FIELD_NUMBER: _ClassVar[int]
    used: _quantity_pb2.Quantity
    capacity: _quantity_pb2.Quantity
    def __init__(self, used: _Optional[_Union[_quantity_pb2.Quantity, _Mapping]] = ..., capacity: _Optional[_Union[_quantity_pb2.Quantity, _Mapping]] = ...) -> None: ...

class ClusterEnvironmentInfo(_message.Message):
    __slots__ = ["cloud_provider", "region", "metadata_bucket"]
    CLOUD_PROVIDER_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    METADATA_BUCKET_FIELD_NUMBER: _ClassVar[int]
    cloud_provider: _shared_definition_pb2.Cloud
    region: str
    metadata_bucket: str
    def __init__(self, cloud_provider: _Optional[_Union[_shared_definition_pb2.Cloud, str]] = ..., region: _Optional[str] = ..., metadata_bucket: _Optional[str] = ...) -> None: ...

class Versions(_message.Message):
    __slots__ = ["kubernetes_version", "bootstrap_chart_version", "operator_version", "operator_git_sha", "applied_desired_state_version", "channel"]
    KUBERNETES_VERSION_FIELD_NUMBER: _ClassVar[int]
    BOOTSTRAP_CHART_VERSION_FIELD_NUMBER: _ClassVar[int]
    OPERATOR_VERSION_FIELD_NUMBER: _ClassVar[int]
    OPERATOR_GIT_SHA_FIELD_NUMBER: _ClassVar[int]
    APPLIED_DESIRED_STATE_VERSION_FIELD_NUMBER: _ClassVar[int]
    CHANNEL_FIELD_NUMBER: _ClassVar[int]
    kubernetes_version: str
    bootstrap_chart_version: str
    operator_version: str
    operator_git_sha: str
    applied_desired_state_version: str
    channel: str
    def __init__(self, kubernetes_version: _Optional[str] = ..., bootstrap_chart_version: _Optional[str] = ..., operator_version: _Optional[str] = ..., operator_git_sha: _Optional[str] = ..., applied_desired_state_version: _Optional[str] = ..., channel: _Optional[str] = ...) -> None: ...

class NodepoolUsage(_message.Message):
    __slots__ = ["name", "instance_types", "nodes_active", "nodes_available", "pods_ready", "pods_total", "cpu", "memory", "accelerators", "accelerator_types", "labels", "taints"]
    class LabelsEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    NAME_FIELD_NUMBER: _ClassVar[int]
    INSTANCE_TYPES_FIELD_NUMBER: _ClassVar[int]
    NODES_ACTIVE_FIELD_NUMBER: _ClassVar[int]
    NODES_AVAILABLE_FIELD_NUMBER: _ClassVar[int]
    PODS_READY_FIELD_NUMBER: _ClassVar[int]
    PODS_TOTAL_FIELD_NUMBER: _ClassVar[int]
    CPU_FIELD_NUMBER: _ClassVar[int]
    MEMORY_FIELD_NUMBER: _ClassVar[int]
    ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    ACCELERATOR_TYPES_FIELD_NUMBER: _ClassVar[int]
    LABELS_FIELD_NUMBER: _ClassVar[int]
    TAINTS_FIELD_NUMBER: _ClassVar[int]
    name: str
    instance_types: _containers.RepeatedScalarFieldContainer[str]
    nodes_active: int
    nodes_available: int
    pods_ready: int
    pods_total: int
    cpu: Utilization
    memory: Utilization
    accelerators: _containers.RepeatedCompositeFieldContainer[AcceleratorMetrics]
    accelerator_types: _containers.RepeatedCompositeFieldContainer[AcceleratorType]
    labels: _containers.ScalarMap[str, str]
    taints: _containers.RepeatedCompositeFieldContainer[_shared_definition_pb2.Taint]
    def __init__(self, name: _Optional[str] = ..., instance_types: _Optional[_Iterable[str]] = ..., nodes_active: _Optional[int] = ..., nodes_available: _Optional[int] = ..., pods_ready: _Optional[int] = ..., pods_total: _Optional[int] = ..., cpu: _Optional[_Union[Utilization, _Mapping]] = ..., memory: _Optional[_Union[Utilization, _Mapping]] = ..., accelerators: _Optional[_Iterable[_Union[AcceleratorMetrics, _Mapping]]] = ..., accelerator_types: _Optional[_Iterable[_Union[AcceleratorType, _Mapping]]] = ..., labels: _Optional[_Mapping[str, str]] = ..., taints: _Optional[_Iterable[_Union[_shared_definition_pb2.Taint, _Mapping]]] = ...) -> None: ...

class ComponentInfo(_message.Message):
    __slots__ = ["name", "desired_replicas", "resources", "expected_config_hash", "pods"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    DESIRED_REPLICAS_FIELD_NUMBER: _ClassVar[int]
    RESOURCES_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_CONFIG_HASH_FIELD_NUMBER: _ClassVar[int]
    PODS_FIELD_NUMBER: _ClassVar[int]
    name: Component
    desired_replicas: int
    resources: ResourceRequests
    expected_config_hash: str
    pods: _containers.RepeatedCompositeFieldContainer[PodInstanceInfo]
    def __init__(self, name: _Optional[_Union[Component, str]] = ..., desired_replicas: _Optional[int] = ..., resources: _Optional[_Union[ResourceRequests, _Mapping]] = ..., expected_config_hash: _Optional[str] = ..., pods: _Optional[_Iterable[_Union[PodInstanceInfo, _Mapping]]] = ...) -> None: ...

class PodInstanceInfo(_message.Message):
    __slots__ = ["pod_name", "image", "image_digest", "config_hash", "restart_count", "ready", "started_at"]
    POD_NAME_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    IMAGE_DIGEST_FIELD_NUMBER: _ClassVar[int]
    CONFIG_HASH_FIELD_NUMBER: _ClassVar[int]
    RESTART_COUNT_FIELD_NUMBER: _ClassVar[int]
    READY_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    pod_name: str
    image: str
    image_digest: str
    config_hash: str
    restart_count: int
    ready: bool
    started_at: _timestamp_pb2.Timestamp
    def __init__(self, pod_name: _Optional[str] = ..., image: _Optional[str] = ..., image_digest: _Optional[str] = ..., config_hash: _Optional[str] = ..., restart_count: _Optional[int] = ..., ready: bool = ..., started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class ResourceRequests(_message.Message):
    __slots__ = ["cpu_request_millicores", "memory_request_bytes", "cpu_limit_millicores", "memory_limit_bytes"]
    CPU_REQUEST_MILLICORES_FIELD_NUMBER: _ClassVar[int]
    MEMORY_REQUEST_BYTES_FIELD_NUMBER: _ClassVar[int]
    CPU_LIMIT_MILLICORES_FIELD_NUMBER: _ClassVar[int]
    MEMORY_LIMIT_BYTES_FIELD_NUMBER: _ClassVar[int]
    cpu_request_millicores: int
    memory_request_bytes: int
    cpu_limit_millicores: int
    memory_limit_bytes: int
    def __init__(self, cpu_request_millicores: _Optional[int] = ..., memory_request_bytes: _Optional[int] = ..., cpu_limit_millicores: _Optional[int] = ..., memory_limit_bytes: _Optional[int] = ...) -> None: ...

class ComponentHealth(_message.Message):
    __slots__ = ["name", "category", "health", "error_message", "last_error_at", "consecutive_failures"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CATEGORY_FIELD_NUMBER: _ClassVar[int]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    LAST_ERROR_AT_FIELD_NUMBER: _ClassVar[int]
    CONSECUTIVE_FAILURES_FIELD_NUMBER: _ClassVar[int]
    name: Component
    category: ComponentCategory
    health: HealthStatus
    error_message: str
    last_error_at: _timestamp_pb2.Timestamp
    consecutive_failures: int
    def __init__(self, name: _Optional[_Union[Component, str]] = ..., category: _Optional[_Union[ComponentCategory, str]] = ..., health: _Optional[_Union[HealthStatus, str]] = ..., error_message: _Optional[str] = ..., last_error_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., consecutive_failures: _Optional[int] = ...) -> None: ...

class ConnectorHealth(_message.Message):
    __slots__ = ["name", "health", "error_message"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    name: str
    health: HealthStatus
    error_message: str
    def __init__(self, name: _Optional[str] = ..., health: _Optional[_Union[HealthStatus, str]] = ..., error_message: _Optional[str] = ...) -> None: ...

class PluginHealth(_message.Message):
    __slots__ = ["name", "health", "error_message", "dashboard_url", "footprint"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    DASHBOARD_URL_FIELD_NUMBER: _ClassVar[int]
    FOOTPRINT_FIELD_NUMBER: _ClassVar[int]
    name: Plugin
    health: HealthStatus
    error_message: str
    dashboard_url: str
    footprint: DataplaneFootprint
    def __init__(self, name: _Optional[_Union[Plugin, str]] = ..., health: _Optional[_Union[HealthStatus, str]] = ..., error_message: _Optional[str] = ..., dashboard_url: _Optional[str] = ..., footprint: _Optional[_Union[DataplaneFootprint, _Mapping]] = ...) -> None: ...

class AcceleratorType(_message.Message):
    __slots__ = ["accelerator_model", "node_selector", "tolerations"]
    class NodeSelectorEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    ACCELERATOR_MODEL_FIELD_NUMBER: _ClassVar[int]
    NODE_SELECTOR_FIELD_NUMBER: _ClassVar[int]
    TOLERATIONS_FIELD_NUMBER: _ClassVar[int]
    accelerator_model: str
    node_selector: _containers.ScalarMap[str, str]
    tolerations: _containers.RepeatedCompositeFieldContainer[Toleration]
    def __init__(self, accelerator_model: _Optional[str] = ..., node_selector: _Optional[_Mapping[str, str]] = ..., tolerations: _Optional[_Iterable[_Union[Toleration, _Mapping]]] = ...) -> None: ...

class AcceleratorMetrics(_message.Message):
    __slots__ = ["accelerator_model", "used", "capacity"]
    ACCELERATOR_MODEL_FIELD_NUMBER: _ClassVar[int]
    USED_FIELD_NUMBER: _ClassVar[int]
    CAPACITY_FIELD_NUMBER: _ClassVar[int]
    accelerator_model: str
    used: int
    capacity: int
    def __init__(self, accelerator_model: _Optional[str] = ..., used: _Optional[int] = ..., capacity: _Optional[int] = ...) -> None: ...

class Toleration(_message.Message):
    __slots__ = ["key", "operator", "value", "effect"]
    KEY_FIELD_NUMBER: _ClassVar[int]
    OPERATOR_FIELD_NUMBER: _ClassVar[int]
    VALUE_FIELD_NUMBER: _ClassVar[int]
    EFFECT_FIELD_NUMBER: _ClassVar[int]
    key: str
    operator: str
    value: str
    effect: _shared_definition_pb2.TaintEffect
    def __init__(self, key: _Optional[str] = ..., operator: _Optional[str] = ..., value: _Optional[str] = ..., effect: _Optional[_Union[_shared_definition_pb2.TaintEffect, str]] = ...) -> None: ...

class WorkloadMix(_message.Message):
    __slots__ = ["pods_by_queue"]
    class PodsByQueueEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: int
        def __init__(self, key: _Optional[str] = ..., value: _Optional[int] = ...) -> None: ...
    PODS_BY_QUEUE_FIELD_NUMBER: _ClassVar[int]
    pods_by_queue: _containers.ScalarMap[str, int]
    def __init__(self, pods_by_queue: _Optional[_Mapping[str, int]] = ...) -> None: ...

class DataplaneFootprint(_message.Message):
    __slots__ = ["total_cpu_request_millicores", "total_memory_request_bytes", "total_cpu_limit_millicores", "total_memory_limit_bytes", "pod_count"]
    TOTAL_CPU_REQUEST_MILLICORES_FIELD_NUMBER: _ClassVar[int]
    TOTAL_MEMORY_REQUEST_BYTES_FIELD_NUMBER: _ClassVar[int]
    TOTAL_CPU_LIMIT_MILLICORES_FIELD_NUMBER: _ClassVar[int]
    TOTAL_MEMORY_LIMIT_BYTES_FIELD_NUMBER: _ClassVar[int]
    POD_COUNT_FIELD_NUMBER: _ClassVar[int]
    total_cpu_request_millicores: int
    total_memory_request_bytes: int
    total_cpu_limit_millicores: int
    total_memory_limit_bytes: int
    pod_count: int
    def __init__(self, total_cpu_request_millicores: _Optional[int] = ..., total_memory_request_bytes: _Optional[int] = ..., total_cpu_limit_millicores: _Optional[int] = ..., total_memory_limit_bytes: _Optional[int] = ..., pod_count: _Optional[int] = ...) -> None: ...

class ComponentConfig(_message.Message):
    __slots__ = ["name", "config_hash"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CONFIG_HASH_FIELD_NUMBER: _ClassVar[int]
    name: Component
    config_hash: str
    def __init__(self, name: _Optional[_Union[Component, str]] = ..., config_hash: _Optional[str] = ...) -> None: ...

class ClusterConfig(_message.Message):
    __slots__ = ["code_bundle_bucket", "metadata_bucket", "container_registry", "log_link_configuration", "password_manager", "agent_memory", "agent_cpu"]
    CODE_BUNDLE_BUCKET_FIELD_NUMBER: _ClassVar[int]
    METADATA_BUCKET_FIELD_NUMBER: _ClassVar[int]
    CONTAINER_REGISTRY_FIELD_NUMBER: _ClassVar[int]
    LOG_LINK_CONFIGURATION_FIELD_NUMBER: _ClassVar[int]
    PASSWORD_MANAGER_FIELD_NUMBER: _ClassVar[int]
    AGENT_MEMORY_FIELD_NUMBER: _ClassVar[int]
    AGENT_CPU_FIELD_NUMBER: _ClassVar[int]
    code_bundle_bucket: str
    metadata_bucket: str
    container_registry: str
    log_link_configuration: str
    password_manager: str
    agent_memory: str
    agent_cpu: str
    def __init__(self, code_bundle_bucket: _Optional[str] = ..., metadata_bucket: _Optional[str] = ..., container_registry: _Optional[str] = ..., log_link_configuration: _Optional[str] = ..., password_manager: _Optional[str] = ..., agent_memory: _Optional[str] = ..., agent_cpu: _Optional[str] = ...) -> None: ...

class ClusterEvent(_message.Message):
    __slots__ = ["event_time", "message", "component", "type", "dedup_key"]
    EVENT_TIME_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    COMPONENT_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    DEDUP_KEY_FIELD_NUMBER: _ClassVar[int]
    event_time: _timestamp_pb2.Timestamp
    message: str
    component: str
    type: ClusterEventType
    dedup_key: str
    def __init__(self, event_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., message: _Optional[str] = ..., component: _Optional[str] = ..., type: _Optional[_Union[ClusterEventType, str]] = ..., dedup_key: _Optional[str] = ...) -> None: ...

class ClusterSummary(_message.Message):
    __slots__ = ["id", "cluster_pool", "health", "snapshot_at", "cpu", "memory", "nodes", "accelerators", "helm_version", "cloud_provider", "region", "drain_status", "deleted_at", "tunnel_status", "queues", "authorship", "kubernetes_version"]
    ID_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    HEALTH_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_AT_FIELD_NUMBER: _ClassVar[int]
    CPU_FIELD_NUMBER: _ClassVar[int]
    MEMORY_FIELD_NUMBER: _ClassVar[int]
    NODES_FIELD_NUMBER: _ClassVar[int]
    ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    HELM_VERSION_FIELD_NUMBER: _ClassVar[int]
    CLOUD_PROVIDER_FIELD_NUMBER: _ClassVar[int]
    REGION_FIELD_NUMBER: _ClassVar[int]
    DRAIN_STATUS_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    TUNNEL_STATUS_FIELD_NUMBER: _ClassVar[int]
    QUEUES_FIELD_NUMBER: _ClassVar[int]
    AUTHORSHIP_FIELD_NUMBER: _ClassVar[int]
    KUBERNETES_VERSION_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterIdentifier
    cluster_pool: _identifier_pb2.ClusterPoolIdentifier
    health: ClusterHealth
    snapshot_at: _timestamp_pb2.Timestamp
    cpu: Utilization
    memory: Utilization
    nodes: Utilization
    accelerators: _containers.RepeatedCompositeFieldContainer[AcceleratorMetrics]
    helm_version: str
    cloud_provider: _shared_definition_pb2.Cloud
    region: str
    drain_status: _definition_pb2.ClusterDrainStatus
    deleted_at: _timestamp_pb2.Timestamp
    tunnel_status: _definition_pb2.TunnelStatus
    queues: _containers.RepeatedCompositeFieldContainer[_identifier_pb2.QueueIdentifier]
    authorship: _identity_pb2.Authorship
    kubernetes_version: str
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., cluster_pool: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ..., health: _Optional[_Union[ClusterHealth, _Mapping]] = ..., snapshot_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., cpu: _Optional[_Union[Utilization, _Mapping]] = ..., memory: _Optional[_Union[Utilization, _Mapping]] = ..., nodes: _Optional[_Union[Utilization, _Mapping]] = ..., accelerators: _Optional[_Iterable[_Union[AcceleratorMetrics, _Mapping]]] = ..., helm_version: _Optional[str] = ..., cloud_provider: _Optional[_Union[_shared_definition_pb2.Cloud, str]] = ..., region: _Optional[str] = ..., drain_status: _Optional[_Union[_definition_pb2.ClusterDrainStatus, _Mapping]] = ..., deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., tunnel_status: _Optional[_Union[_definition_pb2.TunnelStatus, str]] = ..., queues: _Optional[_Iterable[_Union[_identifier_pb2.QueueIdentifier, _Mapping]]] = ..., authorship: _Optional[_Union[_identity_pb2.Authorship, _Mapping]] = ..., kubernetes_version: _Optional[str] = ...) -> None: ...

class ClusterHealthSnapshot(_message.Message):
    __slots__ = ["id", "observed_at", "detail", "components", "workload_mix", "footprint"]
    ID_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    DETAIL_FIELD_NUMBER: _ClassVar[int]
    COMPONENTS_FIELD_NUMBER: _ClassVar[int]
    WORKLOAD_MIX_FIELD_NUMBER: _ClassVar[int]
    FOOTPRINT_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterIdentifier
    observed_at: _timestamp_pb2.Timestamp
    detail: ClusterHealthDetail
    components: _containers.RepeatedCompositeFieldContainer[ComponentInfo]
    workload_mix: WorkloadMix
    footprint: DataplaneFootprint
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., detail: _Optional[_Union[ClusterHealthDetail, _Mapping]] = ..., components: _Optional[_Iterable[_Union[ComponentInfo, _Mapping]]] = ..., workload_mix: _Optional[_Union[WorkloadMix, _Mapping]] = ..., footprint: _Optional[_Union[DataplaneFootprint, _Mapping]] = ...) -> None: ...
