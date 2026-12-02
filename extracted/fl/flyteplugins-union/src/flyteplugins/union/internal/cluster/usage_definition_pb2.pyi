from flyteplugins.union.internal.cluster import accelerator_definition_pb2 as _accelerator_definition_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteidl2.core import tasks_pb2 as _tasks_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ClusterUsage(_message.Message):
    __slots__ = ["id", "observed_at", "actions_in_flight", "in_flight_resources", "in_flight_accelerators", "unknown_demand_actions"]
    ID_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    ACTIONS_IN_FLIGHT_FIELD_NUMBER: _ClassVar[int]
    IN_FLIGHT_RESOURCES_FIELD_NUMBER: _ClassVar[int]
    IN_FLIGHT_ACCELERATORS_FIELD_NUMBER: _ClassVar[int]
    UNKNOWN_DEMAND_ACTIONS_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2.ClusterIdentifier
    observed_at: _timestamp_pb2.Timestamp
    actions_in_flight: int
    in_flight_resources: _containers.RepeatedCompositeFieldContainer[_tasks_pb2.Resources.ResourceEntry]
    in_flight_accelerators: _containers.RepeatedCompositeFieldContainer[_accelerator_definition_pb2.AcceleratorCapacity]
    unknown_demand_actions: int
    def __init__(self, id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., observed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., actions_in_flight: _Optional[int] = ..., in_flight_resources: _Optional[_Iterable[_Union[_tasks_pb2.Resources.ResourceEntry, _Mapping]]] = ..., in_flight_accelerators: _Optional[_Iterable[_Union[_accelerator_definition_pb2.AcceleratorCapacity, _Mapping]]] = ..., unknown_demand_actions: _Optional[int] = ...) -> None: ...
