from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import definition_pb2 as _definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import list_pb2 as _list_pb2
from google.api import field_behavior_pb2 as _field_behavior_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class HeartbeatRequest(_message.Message):
    __slots__ = ["cluster_id"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ...) -> None: ...

class HeartbeatRequestResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class CreateClusterRequest(_message.Message):
    __slots__ = ["cluster_id", "cluster_pool_name"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_NAME_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    cluster_pool_name: str
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., cluster_pool_name: _Optional[str] = ...) -> None: ...

class CreateClusterResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class UpdateStatusRequest(_message.Message):
    __slots__ = ["cluster_id", "status"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    status: _definition_pb2.Status
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., status: _Optional[_Union[_definition_pb2.Status, _Mapping]] = ...) -> None: ...

class UpdateStatusResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class DeleteRequest(_message.Message):
    __slots__ = ["cluster_id", "expected_generation"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_GENERATION_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    expected_generation: int
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., expected_generation: _Optional[int] = ...) -> None: ...

class DeleteResponse(_message.Message):
    __slots__ = ["cluster"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    cluster: _definition_pb2.Cluster
    def __init__(self, cluster: _Optional[_Union[_definition_pb2.Cluster, _Mapping]] = ...) -> None: ...

class UndeleteRequest(_message.Message):
    __slots__ = ["cluster_id"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ...) -> None: ...

class UndeleteResponse(_message.Message):
    __slots__ = ["cluster"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    cluster: _definition_pb2.Cluster
    def __init__(self, cluster: _Optional[_Union[_definition_pb2.Cluster, _Mapping]] = ...) -> None: ...

class GetRequest(_message.Message):
    __slots__ = ["cluster_id", "include_deleted"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    include_deleted: bool
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., include_deleted: bool = ...) -> None: ...

class GetResponse(_message.Message):
    __slots__ = ["cluster"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    cluster: _definition_pb2.Cluster
    def __init__(self, cluster: _Optional[_Union[_definition_pb2.Cluster, _Mapping]] = ...) -> None: ...

class ListRequest(_message.Message):
    __slots__ = ["organization", "request"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    organization: str
    request: _list_pb2.ListRequest
    def __init__(self, organization: _Optional[str] = ..., request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ListResponse(_message.Message):
    __slots__ = ["clusters", "token"]
    CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    clusters: _containers.RepeatedCompositeFieldContainer[_definition_pb2.Cluster]
    token: str
    def __init__(self, clusters: _Optional[_Iterable[_Union[_definition_pb2.Cluster, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class CountRequest(_message.Message):
    __slots__ = ["organization", "filters", "raw_filters"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    RAW_FILTERS_FIELD_NUMBER: _ClassVar[int]
    organization: str
    filters: _containers.RepeatedCompositeFieldContainer[_list_pb2.Filter]
    raw_filters: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, organization: _Optional[str] = ..., filters: _Optional[_Iterable[_Union[_list_pb2.Filter, _Mapping]]] = ..., raw_filters: _Optional[_Iterable[str]] = ...) -> None: ...

class CountResponse(_message.Message):
    __slots__ = ["count"]
    COUNT_FIELD_NUMBER: _ClassVar[int]
    count: int
    def __init__(self, count: _Optional[int] = ...) -> None: ...

class UpdateClusterStateRequest(_message.Message):
    __slots__ = ["cluster_id", "state", "expected_generation"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_GENERATION_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    state: _definition_pb2.ClusterState
    expected_generation: int
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., state: _Optional[_Union[_definition_pb2.ClusterState, str]] = ..., expected_generation: _Optional[int] = ...) -> None: ...

class UpdateClusterStateResponse(_message.Message):
    __slots__ = ["cluster"]
    CLUSTER_FIELD_NUMBER: _ClassVar[int]
    cluster: _definition_pb2.Cluster
    def __init__(self, cluster: _Optional[_Union[_definition_pb2.Cluster, _Mapping]] = ...) -> None: ...

class UpdateClusterRequest(_message.Message):
    __slots__ = ["cluster_id", "cluster_pool_name"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_POOL_NAME_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    cluster_pool_name: str
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., cluster_pool_name: _Optional[str] = ...) -> None: ...

class UpdateClusterResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class CreateTunnelRequest(_message.Message):
    __slots__ = ["cluster_id", "enable_app_ingress", "enable_dataplane_ingress", "app_ingress_origin_url", "dataplane_ingress_origin_url"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    ENABLE_APP_INGRESS_FIELD_NUMBER: _ClassVar[int]
    ENABLE_DATAPLANE_INGRESS_FIELD_NUMBER: _ClassVar[int]
    APP_INGRESS_ORIGIN_URL_FIELD_NUMBER: _ClassVar[int]
    DATAPLANE_INGRESS_ORIGIN_URL_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    enable_app_ingress: bool
    enable_dataplane_ingress: bool
    app_ingress_origin_url: str
    dataplane_ingress_origin_url: str
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., enable_app_ingress: bool = ..., enable_dataplane_ingress: bool = ..., app_ingress_origin_url: _Optional[str] = ..., dataplane_ingress_origin_url: _Optional[str] = ...) -> None: ...

class CreateTunnelResponse(_message.Message):
    __slots__ = ["tunnel_id", "tunnel_token", "public_url"]
    TUNNEL_ID_FIELD_NUMBER: _ClassVar[int]
    TUNNEL_TOKEN_FIELD_NUMBER: _ClassVar[int]
    PUBLIC_URL_FIELD_NUMBER: _ClassVar[int]
    tunnel_id: str
    tunnel_token: str
    public_url: str
    def __init__(self, tunnel_id: _Optional[str] = ..., tunnel_token: _Optional[str] = ..., public_url: _Optional[str] = ...) -> None: ...
