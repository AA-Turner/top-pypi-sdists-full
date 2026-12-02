from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import quantity_pb2 as _quantity_pb2
from flyteplugins.union.internal.flyteidl.core import tasks_pb2 as _tasks_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Quota(_message.Message):
    __slots__ = ["namespace", "resource_quota_entries"]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_QUOTA_ENTRIES_FIELD_NUMBER: _ClassVar[int]
    namespace: Namespace
    resource_quota_entries: _containers.RepeatedCompositeFieldContainer[ResourceQuotaEntry]
    def __init__(self, namespace: _Optional[_Union[Namespace, _Mapping]] = ..., resource_quota_entries: _Optional[_Iterable[_Union[ResourceQuotaEntry, _Mapping]]] = ...) -> None: ...

class Namespace(_message.Message):
    __slots__ = ["name", "mappings"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    MAPPINGS_FIELD_NUMBER: _ClassVar[int]
    name: str
    mappings: _containers.RepeatedCompositeFieldContainer[FlyteNamespaceMapping]
    def __init__(self, name: _Optional[str] = ..., mappings: _Optional[_Iterable[_Union[FlyteNamespaceMapping, _Mapping]]] = ...) -> None: ...

class FlyteNamespaceMapping(_message.Message):
    __slots__ = ["domain", "project"]
    DOMAIN_FIELD_NUMBER: _ClassVar[int]
    PROJECT_FIELD_NUMBER: _ClassVar[int]
    domain: str
    project: str
    def __init__(self, domain: _Optional[str] = ..., project: _Optional[str] = ...) -> None: ...

class ResourceQuotaUtilization(_message.Message):
    __slots__ = ["hard", "used", "utilization"]
    HARD_FIELD_NUMBER: _ClassVar[int]
    USED_FIELD_NUMBER: _ClassVar[int]
    UTILIZATION_FIELD_NUMBER: _ClassVar[int]
    hard: _quantity_pb2.DisplayQuantity
    used: _quantity_pb2.DisplayQuantity
    utilization: float
    def __init__(self, hard: _Optional[_Union[_quantity_pb2.DisplayQuantity, _Mapping]] = ..., used: _Optional[_Union[_quantity_pb2.DisplayQuantity, _Mapping]] = ..., utilization: _Optional[float] = ...) -> None: ...

class ResourceQuotaEntry(_message.Message):
    __slots__ = ["name", "requests", "limits"]
    NAME_FIELD_NUMBER: _ClassVar[int]
    REQUESTS_FIELD_NUMBER: _ClassVar[int]
    LIMITS_FIELD_NUMBER: _ClassVar[int]
    name: _tasks_pb2.Resources.ResourceName
    requests: ResourceQuotaUtilization
    limits: ResourceQuotaUtilization
    def __init__(self, name: _Optional[_Union[_tasks_pb2.Resources.ResourceName, str]] = ..., requests: _Optional[_Union[ResourceQuotaUtilization, _Mapping]] = ..., limits: _Optional[_Union[ResourceQuotaUtilization, _Mapping]] = ...) -> None: ...
