from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import cluster_pb2 as _cluster_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import identity_pb2 as _identity_pb2
from flyteplugins.union.internal.common import list_pb2 as _list_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ClusterPool(_message.Message):
    __slots__ = ["id", "member_clusters", "config", "deleted_at", "authorship"]
    ID_FIELD_NUMBER: _ClassVar[int]
    MEMBER_CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    AUTHORSHIP_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterPoolIdentifier
    member_clusters: _containers.RepeatedCompositeFieldContainer[_identifier_pb2.ClusterIdentifier]
    config: _cluster_pb2.ClusterPoolConfig
    deleted_at: _timestamp_pb2.Timestamp
    authorship: _identity_pb2.Authorship
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ..., member_clusters: _Optional[_Iterable[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]]] = ..., config: _Optional[_Union[_cluster_pb2.ClusterPoolConfig, _Mapping]] = ..., deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., authorship: _Optional[_Union[_identity_pb2.Authorship, _Mapping]] = ...) -> None: ...

class CreateRequest(_message.Message):
    __slots__ = ["cluster_pool"]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    cluster_pool: ClusterPool
    def __init__(self, cluster_pool: _Optional[_Union[ClusterPool, _Mapping]] = ...) -> None: ...

class CreateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class UpdateRequest(_message.Message):
    __slots__ = ["cluster_pool"]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    cluster_pool: ClusterPool
    def __init__(self, cluster_pool: _Optional[_Union[ClusterPool, _Mapping]] = ...) -> None: ...

class UpdateResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class GetRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterPoolIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ...) -> None: ...

class GetResponse(_message.Message):
    __slots__ = ["cluster_pool"]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    cluster_pool: ClusterPool
    def __init__(self, cluster_pool: _Optional[_Union[ClusterPool, _Mapping]] = ...) -> None: ...

class ListRequest(_message.Message):
    __slots__ = ["organization", "request"]
    ORGANIZATION_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    organization: str
    request: _list_pb2.ListRequest
    def __init__(self, organization: _Optional[str] = ..., request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ListResponse(_message.Message):
    __slots__ = ["cluster_pools", "token"]
    CLUSTER_POOLS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    cluster_pools: _containers.RepeatedCompositeFieldContainer[ClusterPool]
    token: str
    def __init__(self, cluster_pools: _Optional[_Iterable[_Union[ClusterPool, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class DeleteRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterPoolIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ...) -> None: ...

class DeleteResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class UndeleteRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterPoolIdentifier
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterPoolIdentifier, _Mapping]] = ...) -> None: ...

class UndeleteResponse(_message.Message):
    __slots__ = ["cluster_pool"]
    CLUSTER_POOL_FIELD_NUMBER: _ClassVar[int]
    cluster_pool: ClusterPool
    def __init__(self, cluster_pool: _Optional[_Union[ClusterPool, _Mapping]] = ...) -> None: ...
