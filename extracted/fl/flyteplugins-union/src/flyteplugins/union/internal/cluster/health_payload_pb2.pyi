from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.cluster import health_definition_pb2 as _health_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import list_pb2 as _list_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ReportClusterSnapshotRequest(_message.Message):
    __slots__ = ["cluster_id", "snapshot"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    snapshot: _health_definition_pb2.ClusterSnapshot
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., snapshot: _Optional[_Union[_health_definition_pb2.ClusterSnapshot, _Mapping]] = ...) -> None: ...

class ReportClusterSnapshotResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class ReportClusterEventRequest(_message.Message):
    __slots__ = ["cluster_id", "events"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    EVENTS_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    events: _containers.RepeatedCompositeFieldContainer[_health_definition_pb2.ClusterEvent]
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., events: _Optional[_Iterable[_Union[_health_definition_pb2.ClusterEvent, _Mapping]]] = ...) -> None: ...

class ReportClusterEventResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class WatchClustersRequest(_message.Message):
    __slots__ = ["filters"]
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    filters: _containers.RepeatedCompositeFieldContainer[_list_pb2.Filter]
    def __init__(self, filters: _Optional[_Iterable[_Union[_list_pb2.Filter, _Mapping]]] = ...) -> None: ...

class WatchClustersResponse(_message.Message):
    __slots__ = ["clusters"]
    CLUSTERS_FIELD_NUMBER: _ClassVar[int]
    clusters: _containers.RepeatedCompositeFieldContainer[_health_definition_pb2.ClusterSummary]
    def __init__(self, clusters: _Optional[_Iterable[_Union[_health_definition_pb2.ClusterSummary, _Mapping]]] = ...) -> None: ...

class WatchClusterHealthRequest(_message.Message):
    __slots__ = ["cluster_id"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ...) -> None: ...

class WatchClusterHealthResponse(_message.Message):
    __slots__ = ["snapshot"]
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    snapshot: _health_definition_pb2.ClusterHealthSnapshot
    def __init__(self, snapshot: _Optional[_Union[_health_definition_pb2.ClusterHealthSnapshot, _Mapping]] = ...) -> None: ...

class GetClusterSnapshotRequest(_message.Message):
    __slots__ = ["cluster_id"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ...) -> None: ...

class GetClusterSnapshotResponse(_message.Message):
    __slots__ = ["id", "snapshot"]
    ID_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterIdentifier
    snapshot: _health_definition_pb2.ClusterSnapshot
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., snapshot: _Optional[_Union[_health_definition_pb2.ClusterSnapshot, _Mapping]] = ...) -> None: ...
