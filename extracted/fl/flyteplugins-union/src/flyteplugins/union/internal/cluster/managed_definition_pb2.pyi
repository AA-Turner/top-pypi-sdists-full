from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import shared_definition_pb2 as _shared_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import quantity_pb2 as _quantity_pb2
from flyteplugins.union.internal.flyteidl.core import tasks_pb2 as _tasks_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ClusterType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    CLUSTER_TYPE_UNSPECIFIED: _ClassVar[ClusterType]
    CLUSTER_TYPE_BYOK: _ClassVar[ClusterType]
    CLUSTER_TYPE_MANAGED_PLUS: _ClassVar[ClusterType]
    CLUSTER_TYPE_FLEET: _ClassVar[ClusterType]
CLUSTER_TYPE_UNSPECIFIED: ClusterType
CLUSTER_TYPE_BYOK: ClusterType
CLUSTER_TYPE_MANAGED_PLUS: ClusterType
CLUSTER_TYPE_FLEET: ClusterType

class NodeGroup(_message.Message):
    __slots__ = ["name", "min_nodes", "max_nodes", "node_disk_size_gbs", "node_instance_types", "spot_instances", "allocatable_resources", "labels", "taints", "display_info", "accelerators", "architecture", "capacity_types", "weight", "max_pods", "limits"]
    class LabelsEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    class LimitsEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    NAME_FIELD_NUMBER: _ClassVar[int]
    MIN_NODES_FIELD_NUMBER: _ClassVar[int]
    MAX_NODES_FIELD_NUMBER: _ClassVar[int]
    NODE_DISK_SIZE_GBS_FIELD_NUMBER: _ClassVar[int]
    NODE_INSTANCE_TYPES_FIELD_NUMBER: _ClassVar[int]
    SPOT_INSTANCES_FIELD_NUMBER: _ClassVar[int]
    ALLOCATABLE_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    LABELS_FIELD_NUMBER: _ClassVar[int]
    TAINTS_FIELD_NUMBER: _ClassVar[int]
    DISPLAY_INFO_FIELD_NUMBER: _ClassVar[int]
    ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    ARCHITECTURE_FIELD_NUMBER: _ClassVar[int]
    CAPACITY_TYPES_FIELD_NUMBER: _ClassVar[int]
    WEIGHT_FIELD_NUMBER: _ClassVar[int]
    MAX_PODS_FIELD_NUMBER: _ClassVar[int]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    name: str
    min_nodes: int
    max_nodes: int
    node_disk_size_gbs: int
    node_instance_types: _containers.RepeatedScalarFieldContainer[str]
    spot_instances: bool
    allocatable_resources: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    labels: _containers.ScalarMap[str, str]
    taints: _containers.RepeatedCompositeFieldContainer[_shared_definition_pb2.Taint]
    display_info: NodeDisplayInfo
    accelerators: _containers.RepeatedCompositeFieldContainer[NodeGroupAccelerator]
    architecture: _shared_definition_pb2.NodeArchitecture
    capacity_types: _containers.RepeatedScalarFieldContainer[_shared_definition_pb2.CapacityType]
    weight: int
    max_pods: int
    limits: _containers.ScalarMap[str, str]
    def __init__(self, name: _Optional[str] = ..., min_nodes: _Optional[int] = ..., max_nodes: _Optional[int] = ..., node_disk_size_gbs: _Optional[int] = ..., node_instance_types: _Optional[_Iterable[str]] = ..., spot_instances: bool = ..., allocatable_resources: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., labels: _Optional[_Mapping[str, str]] = ..., taints: _Optional[_Iterable[_Union[_shared_definition_pb2.Taint, _Mapping]]] = ..., display_info: _Optional[_Union[NodeDisplayInfo, _Mapping]] = ..., accelerators: _Optional[_Iterable[_Union[NodeGroupAccelerator, _Mapping]]] = ..., architecture: _Optional[_Union[_shared_definition_pb2.NodeArchitecture, str]] = ..., capacity_types: _Optional[_Iterable[_Union[_shared_definition_pb2.CapacityType, str]]] = ..., weight: _Optional[int] = ..., max_pods: _Optional[int] = ..., limits: _Optional[_Mapping[str, str]] = ...) -> None: ...

class NodeGroupAccelerator(_message.Message):
    __slots__ = ["device", "manufacturer", "count", "partition_size"]
    DEVICE_FIELD_NUMBER: _ClassVar[int]
    MANUFACTURER_FIELD_NUMBER: _ClassVar[int]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    PARTITION_SIZE_FIELD_NUMBER: _ClassVar[int]
    device: str
    manufacturer: str
    count: int
    partition_size: str
    def __init__(self, device: _Optional[str] = ..., manufacturer: _Optional[str] = ..., count: _Optional[int] = ..., partition_size: _Optional[str] = ...) -> None: ...

class ManagedClusterInfo(_message.Message):
    __slots__ = ["id", "node_groups", "type", "cloud_type", "aws", "credentials_secret_ref", "gcp", "azure", "metal", "oci", "namespace"]
    ID_FIELD_NUMBER: _ClassVar[int]
    NODE_GROUPS_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    CLOUD_TYPE_FIELD_NUMBER: _ClassVar[int]
    AWS_FIELD_NUMBER: _ClassVar[int]
    CREDENTIALS_SECRET_REF_FIELD_NUMBER: _ClassVar[int]
    GCP_FIELD_NUMBER: _ClassVar[int]
    AZURE_FIELD_NUMBER: _ClassVar[int]
    METAL_FIELD_NUMBER: _ClassVar[int]
    OCI_FIELD_NUMBER: _ClassVar[int]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ManagedClusterIdentifier
    node_groups: _containers.RepeatedCompositeFieldContainer[NodeGroup]
    type: ClusterType
    cloud_type: _shared_definition_pb2.Cloud
    aws: _shared_definition_pb2.AWSVendor
    credentials_secret_ref: str
    gcp: _shared_definition_pb2.GCPVendor
    azure: _shared_definition_pb2.AzureVendor
    metal: _shared_definition_pb2.MetalVendor
    oci: _shared_definition_pb2.OCIVendor
    namespace: str
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ManagedClusterIdentifier, _Mapping]] = ..., node_groups: _Optional[_Iterable[_Union[NodeGroup, _Mapping]]] = ..., type: _Optional[_Union[ClusterType, str]] = ..., cloud_type: _Optional[_Union[_shared_definition_pb2.Cloud, str]] = ..., aws: _Optional[_Union[_shared_definition_pb2.AWSVendor, _Mapping]] = ..., credentials_secret_ref: _Optional[str] = ..., gcp: _Optional[_Union[_shared_definition_pb2.GCPVendor, _Mapping]] = ..., azure: _Optional[_Union[_shared_definition_pb2.AzureVendor, _Mapping]] = ..., metal: _Optional[_Union[_shared_definition_pb2.MetalVendor, _Mapping]] = ..., oci: _Optional[_Union[_shared_definition_pb2.OCIVendor, _Mapping]] = ..., namespace: _Optional[str] = ...) -> None: ...

class ManagedCluster(_message.Message):
    __slots__ = ["info", "pools", "pool"]
    INFO_FIELD_NUMBER: _ClassVar[int]
    POOLS_FIELD_NUMBER: _ClassVar[int]
    POOL_FIELD_NUMBER: _ClassVar[int]
    info: ManagedClusterInfo
    pools: _containers.RepeatedCompositeFieldContainer[_identifier_pb2.ClusterPoolIdentifier]
    pool: _identifier_pb2.ClusterPoolIdentifier
    def __init__(self, info: _Optional[_Union[ManagedClusterInfo, _Mapping]] = ..., pools: _Optional[_Iterable[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]]] = ..., pool: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ...) -> None: ...

class NodeDisplayInfo(_message.Message):
    __slots__ = ["displayable_resources"]
    DISPLAYABLE_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    displayable_resources: _containers.RepeatedCompositeFieldContainer[DisplayResource]
    def __init__(self, displayable_resources: _Optional[_Iterable[_Union[DisplayResource, _Mapping]]] = ...) -> None: ...

class DisplayResource(_message.Message):
    __slots__ = ["name", "quantity"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    QUANTITY_FIELD_NUMBER: _ClassVar[int]
    name: _tasks_pb2.Resources.ResourceName
    quantity: _quantity_pb2.DisplayQuantity
    def __init__(self, name: _Optional[_Union[_tasks_pb2.Resources.ResourceName, str]] = ..., quantity: _Optional[_Union[_quantity_pb2.DisplayQuantity, _Mapping]] = ...) -> None: ...
