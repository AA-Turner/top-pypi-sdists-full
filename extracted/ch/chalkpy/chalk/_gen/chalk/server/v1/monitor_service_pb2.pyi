from chalk._gen.chalk.artifacts.v1 import monitor_pb2 as _monitor_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.server.v1 import monitor_pb2 as _monitor_pb2_1
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import field_mask_pb2 as _field_mask_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import (
    ClassVar as _ClassVar,
    Iterable as _Iterable,
    Mapping as _Mapping,
    Optional as _Optional,
    Union as _Union,
)

DESCRIPTOR: _descriptor.FileDescriptor

class MonitorStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    MONITOR_STATUS_UNSPECIFIED: _ClassVar[MonitorStatus]
    MONITOR_STATUS_OK: _ClassVar[MonitorStatus]
    MONITOR_STATUS_FAILING: _ClassVar[MonitorStatus]
    MONITOR_STATUS_MUTED: _ClassVar[MonitorStatus]

MONITOR_STATUS_UNSPECIFIED: MonitorStatus
MONITOR_STATUS_OK: MonitorStatus
MONITOR_STATUS_FAILING: MonitorStatus
MONITOR_STATUS_MUTED: MonitorStatus

class GetMonitorRequest(_message.Message):
    __slots__ = ("monitor_id", "read_mask")
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    READ_MASK_FIELD_NUMBER: _ClassVar[int]
    monitor_id: str
    read_mask: _field_mask_pb2.FieldMask
    def __init__(
        self, monitor_id: _Optional[str] = ..., read_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...
    ) -> None: ...

class MonitorIncidentRef(_message.Message):
    __slots__ = ("id",)
    ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    def __init__(self, id: _Optional[str] = ...) -> None: ...

class GetMonitorResponse(_message.Message):
    __slots__ = ("monitor", "has_active_incident", "current_incident")
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    HAS_ACTIVE_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    CURRENT_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.Monitor
    has_active_incident: bool
    current_incident: MonitorIncidentRef
    def __init__(
        self,
        monitor: _Optional[_Union[_monitor_pb2.Monitor, _Mapping]] = ...,
        has_active_incident: bool = ...,
        current_incident: _Optional[_Union[MonitorIncidentRef, _Mapping]] = ...,
    ) -> None: ...

class GetMonitorEventsRequest(_message.Message):
    __slots__ = ("monitor_id",)
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    monitor_id: str
    def __init__(self, monitor_id: _Optional[str] = ...) -> None: ...

class GetMonitorEventsResponse(_message.Message):
    __slots__ = ("events",)
    EVENTS_FIELD_NUMBER: _ClassVar[int]
    events: _containers.RepeatedCompositeFieldContainer[_monitor_pb2_1.MonitorEvent]
    def __init__(self, events: _Optional[_Iterable[_Union[_monitor_pb2_1.MonitorEvent, _Mapping]]] = ...) -> None: ...

class GetMonitorEvaluationRequest(_message.Message):
    __slots__ = ("monitor_id",)
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    monitor_id: str
    def __init__(self, monitor_id: _Optional[str] = ...) -> None: ...

class GetMonitorEvaluationResponse(_message.Message):
    __slots__ = ("evaluation",)
    EVALUATION_FIELD_NUMBER: _ClassVar[int]
    evaluation: _containers.RepeatedCompositeFieldContainer[_monitor_pb2_1.MonitorEvaluation]
    def __init__(
        self, evaluation: _Optional[_Iterable[_Union[_monitor_pb2_1.MonitorEvaluation, _Mapping]]] = ...
    ) -> None: ...

class CreateMonitorRequest(_message.Message):
    __slots__ = ("monitor",)
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.Monitor
    def __init__(self, monitor: _Optional[_Union[_monitor_pb2.Monitor, _Mapping]] = ...) -> None: ...

class CreateMonitorResponse(_message.Message):
    __slots__ = ("monitor",)
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.Monitor
    def __init__(self, monitor: _Optional[_Union[_monitor_pb2.Monitor, _Mapping]] = ...) -> None: ...

class UpdateMonitorRequest(_message.Message):
    __slots__ = ("monitor", "update_mask")
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    UPDATE_MASK_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.Monitor
    update_mask: _field_mask_pb2.FieldMask
    def __init__(
        self,
        monitor: _Optional[_Union[_monitor_pb2.Monitor, _Mapping]] = ...,
        update_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...,
    ) -> None: ...

class UpdateMonitorResponse(_message.Message):
    __slots__ = ("monitor",)
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.Monitor
    def __init__(self, monitor: _Optional[_Union[_monitor_pb2.Monitor, _Mapping]] = ...) -> None: ...

class DeleteMonitorRequest(_message.Message):
    __slots__ = ("monitor_id",)
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    monitor_id: str
    def __init__(self, monitor_id: _Optional[str] = ...) -> None: ...

class DeleteMonitorResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class MuteMonitorRequest(_message.Message):
    __slots__ = ("monitor_id", "mute_duration")
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    MUTE_DURATION_FIELD_NUMBER: _ClassVar[int]
    monitor_id: str
    mute_duration: _duration_pb2.Duration
    def __init__(
        self, monitor_id: _Optional[str] = ..., mute_duration: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...
    ) -> None: ...

class MuteMonitorResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ListMonitorsFilters(_message.Message):
    __slots__ = ("name_search", "types", "created_by", "statuses")
    NAME_SEARCH_FIELD_NUMBER: _ClassVar[int]
    TYPES_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    STATUSES_FIELD_NUMBER: _ClassVar[int]
    name_search: str
    types: _containers.RepeatedScalarFieldContainer[_monitor_pb2.MonitorType]
    created_by: _containers.RepeatedScalarFieldContainer[str]
    statuses: _containers.RepeatedScalarFieldContainer[MonitorStatus]
    def __init__(
        self,
        name_search: _Optional[str] = ...,
        types: _Optional[_Iterable[_Union[_monitor_pb2.MonitorType, str]]] = ...,
        created_by: _Optional[_Iterable[str]] = ...,
        statuses: _Optional[_Iterable[_Union[MonitorStatus, str]]] = ...,
    ) -> None: ...

class ListMonitorsRequest(_message.Message):
    __slots__ = ("limit", "cursor", "read_mask", "filters")
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    READ_MASK_FIELD_NUMBER: _ClassVar[int]
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    limit: int
    cursor: str
    read_mask: _field_mask_pb2.FieldMask
    filters: ListMonitorsFilters
    def __init__(
        self,
        limit: _Optional[int] = ...,
        cursor: _Optional[str] = ...,
        read_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...,
        filters: _Optional[_Union[ListMonitorsFilters, _Mapping]] = ...,
    ) -> None: ...

class ListMonitorsResponse(_message.Message):
    __slots__ = ("monitors", "cursor", "monitor_has_active_incident", "monitor_incidents")
    class MonitorHasActiveIncidentEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: bool
        def __init__(self, key: _Optional[str] = ..., value: bool = ...) -> None: ...

    class MonitorIncidentsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: MonitorIncidentRef
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[MonitorIncidentRef, _Mapping]] = ...
        ) -> None: ...

    MONITORS_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    MONITOR_HAS_ACTIVE_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    MONITOR_INCIDENTS_FIELD_NUMBER: _ClassVar[int]
    monitors: _containers.RepeatedCompositeFieldContainer[_monitor_pb2.Monitor]
    cursor: str
    monitor_has_active_incident: _containers.ScalarMap[str, bool]
    monitor_incidents: _containers.MessageMap[str, MonitorIncidentRef]
    def __init__(
        self,
        monitors: _Optional[_Iterable[_Union[_monitor_pb2.Monitor, _Mapping]]] = ...,
        cursor: _Optional[str] = ...,
        monitor_has_active_incident: _Optional[_Mapping[str, bool]] = ...,
        monitor_incidents: _Optional[_Mapping[str, MonitorIncidentRef]] = ...,
    ) -> None: ...

class PreviewFeatureDriftMonitorRequest(_message.Message):
    __slots__ = ("monitor", "start_time", "end_time")
    MONITOR_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    monitor: _monitor_pb2.FeatureDriftMonitor
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    def __init__(
        self,
        monitor: _Optional[_Union[_monitor_pb2.FeatureDriftMonitor, _Mapping]] = ...,
        start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...

class PreviewFeatureDriftMonitorResponse(_message.Message):
    __slots__ = ("baseline_revision_id", "points")
    BASELINE_REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    POINTS_FIELD_NUMBER: _ClassVar[int]
    baseline_revision_id: str
    points: _containers.RepeatedCompositeFieldContainer[FeatureDriftPreviewPoint]
    def __init__(
        self,
        baseline_revision_id: _Optional[str] = ...,
        points: _Optional[_Iterable[_Union[FeatureDriftPreviewPoint, _Mapping]]] = ...,
    ) -> None: ...

class FeatureDriftPreviewPoint(_message.Message):
    __slots__ = ("window_end", "result")
    WINDOW_END_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    window_end: _timestamp_pb2.Timestamp
    result: _monitor_pb2.FeatureDriftTestResult
    def __init__(
        self,
        window_end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        result: _Optional[_Union[_monitor_pb2.FeatureDriftTestResult, _Mapping]] = ...,
    ) -> None: ...
