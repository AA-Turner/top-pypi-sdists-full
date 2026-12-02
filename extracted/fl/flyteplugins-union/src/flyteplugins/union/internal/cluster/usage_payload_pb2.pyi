from flyteplugins.union.internal.cluster import usage_definition_pb2 as _usage_definition_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class WatchClusterUsageRequest(_message.Message):
    __slots__ = ["cluster_names"]
    CLUSTER_NAMES_FIELD_NUMBER: _ClassVar[int]
    cluster_names: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, cluster_names: _Optional[_Iterable[str]] = ...) -> None: ...

class WatchClusterUsageResponse(_message.Message):
    __slots__ = ["usage"]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    usage: _containers.RepeatedCompositeFieldContainer[_usage_definition_pb2.ClusterUsage]
    def __init__(self, usage: _Optional[_Iterable[_Union[_usage_definition_pb2.ClusterUsage, _Mapping]]] = ...) -> None: ...
