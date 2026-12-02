from buf.validate import validate_pb2 as _validate_pb2
from flyteidl2.logs.dataplane import payload_pb2 as _payload_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class Application(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    APPLICATION_UNSPECIFIED: _ClassVar[Application]
    APPLICATION_UNION_OPERATOR: _ClassVar[Application]
    APPLICATION_FLYTE_PROPELLER: _ClassVar[Application]
    APPLICATION_LEASEWORKER: _ClassVar[Application]
    APPLICATION_UNION_OPERATOR_PROXY: _ClassVar[Application]
APPLICATION_UNSPECIFIED: Application
APPLICATION_UNION_OPERATOR: Application
APPLICATION_FLYTE_PROPELLER: Application
APPLICATION_LEASEWORKER: Application
APPLICATION_UNION_OPERATOR_PROXY: Application

class TailSystemLogsRequest(_message.Message):
    __slots__ = ["cluster_name", "namespace", "application", "pod_label_selector", "start_time", "node_name", "source"]
    CLUSTER_NAME_FIELD_NUMBER: _ClassVar[int]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    APPLICATION_FIELD_NUMBER: _ClassVar[int]
    POD_LABEL_SELECTOR_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    NODE_NAME_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FIELD_NUMBER: _ClassVar[int]
    cluster_name: str
    namespace: str
    application: Application
    pod_label_selector: str
    start_time: _timestamp_pb2.Timestamp
    node_name: str
    source: _payload_pb2.LogsSource
    def __init__(self, cluster_name: _Optional[str] = ..., namespace: _Optional[str] = ..., application: _Optional[_Union[Application, str]] = ..., pod_label_selector: _Optional[str] = ..., start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., node_name: _Optional[str] = ..., source: _Optional[_Union[_payload_pb2.LogsSource, str]] = ...) -> None: ...

class TailSystemLogsResponse(_message.Message):
    __slots__ = ["containers", "log_lines_batch"]
    CONTAINERS_FIELD_NUMBER: _ClassVar[int]
    LOG_LINES_BATCH_FIELD_NUMBER: _ClassVar[int]
    containers: _payload_pb2.LogContainersList
    log_lines_batch: _payload_pb2.LogLinesBatch
    def __init__(self, containers: _Optional[_Union[_payload_pb2.LogContainersList, _Mapping]] = ..., log_lines_batch: _Optional[_Union[_payload_pb2.LogLinesBatch, _Mapping]] = ...) -> None: ...

class GetClusterConfigRequest(_message.Message):
    __slots__ = ["cluster_name"]
    CLUSTER_NAME_FIELD_NUMBER: _ClassVar[int]
    cluster_name: str
    def __init__(self, cluster_name: _Optional[str] = ...) -> None: ...

class GetClusterConfigResponse(_message.Message):
    __slots__ = ["config_maps", "omitted"]
    class ConfigMapsEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: ConfigMapData
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[ConfigMapData, _Mapping]] = ...) -> None: ...
    class OmittedEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    CONFIG_MAPS_FIELD_NUMBER: _ClassVar[int]
    OMITTED_FIELD_NUMBER: _ClassVar[int]
    config_maps: _containers.MessageMap[str, ConfigMapData]
    omitted: _containers.ScalarMap[str, str]
    def __init__(self, config_maps: _Optional[_Mapping[str, ConfigMapData]] = ..., omitted: _Optional[_Mapping[str, str]] = ...) -> None: ...

class ConfigMapData(_message.Message):
    __slots__ = ["data"]
    class DataEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: _containers.ScalarMap[str, str]
    def __init__(self, data: _Optional[_Mapping[str, str]] = ...) -> None: ...
