from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import managed_definition_pb2 as _managed_definition_pb2
from flyteplugins.union.internal.cluster import shared_definition_pb2 as _shared_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import list_pb2 as _list_pb2
from flyteplugins.union.internal.fleet import definition_pb2 as _definition_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ManagedClusterServiceCreateRequest(_message.Message):
    __slots__ = ["info"]
    INFO_FIELD_NUMBER: _ClassVar[int]
    info: _managed_definition_pb2.ManagedClusterInfo
    def __init__(self, info: _Optional[_Union[_managed_definition_pb2.ManagedClusterInfo, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceCreateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class CreateFleetManagedClusterRequest(_message.Message):
    __slots__ = ["name", "credentials_secret_ref", "cluster_pool_name", "namespace", "aws", "gcp", "azure", "metal", "oci"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CREDENTIALS_SECRET_REF_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_NAME_FIELD_NUMBER: _ClassVar[int]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    AWS_FIELD_NUMBER: _ClassVar[int]
    GCP_FIELD_NUMBER: _ClassVar[int]
    AZURE_FIELD_NUMBER: _ClassVar[int]
    METAL_FIELD_NUMBER: _ClassVar[int]
    OCI_FIELD_NUMBER: _ClassVar[int]
    name: str
    credentials_secret_ref: str
    cluster_pool_name: str
    namespace: str
    aws: _shared_definition_pb2.AWSVendor
    gcp: _shared_definition_pb2.GCPVendor
    azure: _shared_definition_pb2.AzureVendor
    metal: _shared_definition_pb2.MetalVendor
    oci: _shared_definition_pb2.OCIVendor
    def __init__(self, name: _Optional[str] = ..., credentials_secret_ref: _Optional[str] = ..., cluster_pool_name: _Optional[str] = ..., namespace: _Optional[str] = ..., aws: _Optional[_Union[_shared_definition_pb2.AWSVendor, _Mapping]] = ..., gcp: _Optional[_Union[_shared_definition_pb2.GCPVendor, _Mapping]] = ..., azure: _Optional[_Union[_shared_definition_pb2.AzureVendor, _Mapping]] = ..., metal: _Optional[_Union[_shared_definition_pb2.MetalVendor, _Mapping]] = ..., oci: _Optional[_Union[_shared_definition_pb2.OCIVendor, _Mapping]] = ...) -> None: ...

class CreateFleetManagedClusterResponse(_message.Message):
    __slots__ = ["cluster", "values_render"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    VALUES_RENDER_FIELD_NUMBER: _ClassVar[int]
    cluster: _managed_definition_pb2.ManagedCluster
    values_render: _definition_pb2.ValuesRenderStatus
    def __init__(self, cluster: _Optional[_Union[_managed_definition_pb2.ManagedCluster, _Mapping]] = ..., values_render: _Optional[_Union[_definition_pb2.ValuesRenderStatus, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceGetRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ManagedClusterIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ManagedClusterIdentifier, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceGetResponse(_message.Message):
    __slots__ = ["cluster"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    cluster: _managed_definition_pb2.ManagedCluster
    def __init__(self, cluster: _Optional[_Union[_managed_definition_pb2.ManagedCluster, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceListRequest(_message.Message):
    __slots__ = ["request", "host"]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    HOST_FIELD_NUMBER: _ClassVar[int]
    request: _list_pb2.ListRequest
    host: str
    def __init__(self, request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ..., host: _Optional[str] = ...) -> None: ...

class ManagedClusterServiceListResponse(_message.Message):
    __slots__ = ["clusters", "token"]
    CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    clusters: _containers.RepeatedCompositeFieldContainer[_managed_definition_pb2.ManagedCluster]
    token: str
    def __init__(self, clusters: _Optional[_Iterable[_Union[_managed_definition_pb2.ManagedCluster, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class ManagedClusterServiceListDisplayInfoRequest(_message.Message):
    __slots__ = ["request"]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    request: _list_pb2.ListRequest
    def __init__(self, request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceListDisplayInfoResponse(_message.Message):
    __slots__ = ["clusters", "token"]
    CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    clusters: _containers.RepeatedCompositeFieldContainer[_managed_definition_pb2.ManagedCluster]
    token: str
    def __init__(self, clusters: _Optional[_Iterable[_Union[_managed_definition_pb2.ManagedCluster, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class ManagedClusterServiceDeleteRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ManagedClusterIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ManagedClusterIdentifier, _Mapping]] = ...) -> None: ...

class ManagedClusterServiceDeleteResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class SetNodeGroupsRequest(_message.Message):
    __slots__ = ["id", "node_groups", "expected_generation"]
    ID_FIELD_NUMBER: _ClassVar[int]
    NODE_GROUPS_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_GENERATION_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ManagedClusterIdentifier
    node_groups: _containers.RepeatedCompositeFieldContainer[_managed_definition_pb2.NodeGroup]
    expected_generation: int
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ManagedClusterIdentifier, _Mapping]] = ..., node_groups: _Optional[_Iterable[_Union[_managed_definition_pb2.NodeGroup, _Mapping]]] = ..., expected_generation: _Optional[int] = ...) -> None: ...

class SetNodeGroupsResponse(_message.Message):
    __slots__ = ["generation"]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    generation: int
    def __init__(self, generation: _Optional[int] = ...) -> None: ...

class GetNodeGroupsRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ManagedClusterIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ManagedClusterIdentifier, _Mapping]] = ...) -> None: ...

class GetNodeGroupsResponse(_message.Message):
    __slots__ = ["node_groups", "generation"]
    NODE_GROUPS_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    node_groups: _containers.RepeatedCompositeFieldContainer[_managed_definition_pb2.NodeGroup]
    generation: int
    def __init__(self, node_groups: _Optional[_Iterable[_Union[_managed_definition_pb2.NodeGroup, _Mapping]]] = ..., generation: _Optional[int] = ...) -> None: ...
