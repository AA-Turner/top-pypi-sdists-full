from chalk._gen.chalk.chart.v3 import chart_pb2 as _chart_pb2
from chalk._gen.chalk.kubernetes.v1 import nodes_pb2 as _nodes_pb2
from chalk._gen.chalk.kubernetes.v1 import pods_pb2 as _pods_pb2
from chalk._gen.chalk.server.v1 import incident_pb2 as _incident_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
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

class MetricIncidentBody(_message.Message):
    __slots__ = ("groups",)
    GROUPS_FIELD_NUMBER: _ClassVar[int]
    groups: _containers.RepeatedCompositeFieldContainer[_incident_pb2.IncidentGroup]
    def __init__(self, groups: _Optional[_Iterable[_Union[_incident_pb2.IncidentGroup, _Mapping]]] = ...) -> None: ...

class HealthcheckIncidentBody(_message.Message):
    __slots__ = ("metadata",)
    class MetadataEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    METADATA_FIELD_NUMBER: _ClassVar[int]
    metadata: _containers.ScalarMap[str, str]
    def __init__(self, metadata: _Optional[_Mapping[str, str]] = ...) -> None: ...

class LogsIncidentBody(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SqlBadRowsIncidentBody(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DataSourceIncidentBody(_message.Message):
    __slots__ = ("summary", "failing_findings")
    SUMMARY_FIELD_NUMBER: _ClassVar[int]
    FAILING_FINDINGS_FIELD_NUMBER: _ClassVar[int]
    summary: str
    failing_findings: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, summary: _Optional[str] = ..., failing_findings: _Optional[_Iterable[str]] = ...) -> None: ...

class FeatureDriftCdfPoint(_message.Message):
    __slots__ = ("value", "cumulative_probability")
    VALUE_FIELD_NUMBER: _ClassVar[int]
    CUMULATIVE_PROBABILITY_FIELD_NUMBER: _ClassVar[int]
    value: float
    cumulative_probability: float
    def __init__(self, value: _Optional[float] = ..., cumulative_probability: _Optional[float] = ...) -> None: ...

class FeatureDriftIncidentBody(_message.Message):
    __slots__ = (
        "failing_value",
        "observed_cdf",
        "p_value",
        "baseline_cdf",
        "window_sample_count",
        "baseline_sample_count",
        "cdf_chart",
    )
    FAILING_VALUE_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_CDF_FIELD_NUMBER: _ClassVar[int]
    P_VALUE_FIELD_NUMBER: _ClassVar[int]
    BASELINE_CDF_FIELD_NUMBER: _ClassVar[int]
    WINDOW_SAMPLE_COUNT_FIELD_NUMBER: _ClassVar[int]
    BASELINE_SAMPLE_COUNT_FIELD_NUMBER: _ClassVar[int]
    CDF_CHART_FIELD_NUMBER: _ClassVar[int]
    failing_value: float
    observed_cdf: _containers.RepeatedCompositeFieldContainer[FeatureDriftCdfPoint]
    p_value: float
    baseline_cdf: _containers.RepeatedCompositeFieldContainer[FeatureDriftCdfPoint]
    window_sample_count: int
    baseline_sample_count: int
    cdf_chart: _chart_pb2.TabularChart
    def __init__(
        self,
        failing_value: _Optional[float] = ...,
        observed_cdf: _Optional[_Iterable[_Union[FeatureDriftCdfPoint, _Mapping]]] = ...,
        p_value: _Optional[float] = ...,
        baseline_cdf: _Optional[_Iterable[_Union[FeatureDriftCdfPoint, _Mapping]]] = ...,
        window_sample_count: _Optional[int] = ...,
        baseline_sample_count: _Optional[int] = ...,
        cdf_chart: _Optional[_Union[_chart_pb2.TabularChart, _Mapping]] = ...,
    ) -> None: ...

class IncidentSnapshot(_message.Message):
    __slots__ = (
        "metric_monitor",
        "healthcheck_monitor",
        "data_source_monitor",
        "feature_drift_monitor",
        "active_deployment_id",
        "cluster_snapshot",
        "items",
    )
    METRIC_MONITOR_FIELD_NUMBER: _ClassVar[int]
    HEALTHCHECK_MONITOR_FIELD_NUMBER: _ClassVar[int]
    DATA_SOURCE_MONITOR_FIELD_NUMBER: _ClassVar[int]
    FEATURE_DRIFT_MONITOR_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_DEPLOYMENT_ID_FIELD_NUMBER: _ClassVar[int]
    CLUSTER_SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    ITEMS_FIELD_NUMBER: _ClassVar[int]
    metric_monitor: MetricIncidentBody
    healthcheck_monitor: HealthcheckIncidentBody
    data_source_monitor: DataSourceIncidentBody
    feature_drift_monitor: FeatureDriftIncidentBody
    active_deployment_id: str
    cluster_snapshot: IncidentClusterSnapshot
    items: _containers.RepeatedCompositeFieldContainer[IncidentSnapshotItem]
    def __init__(
        self,
        metric_monitor: _Optional[_Union[MetricIncidentBody, _Mapping]] = ...,
        healthcheck_monitor: _Optional[_Union[HealthcheckIncidentBody, _Mapping]] = ...,
        data_source_monitor: _Optional[_Union[DataSourceIncidentBody, _Mapping]] = ...,
        feature_drift_monitor: _Optional[_Union[FeatureDriftIncidentBody, _Mapping]] = ...,
        active_deployment_id: _Optional[str] = ...,
        cluster_snapshot: _Optional[_Union[IncidentClusterSnapshot, _Mapping]] = ...,
        items: _Optional[_Iterable[_Union[IncidentSnapshotItem, _Mapping]]] = ...,
    ) -> None: ...

class IncidentSnapshotItem(_message.Message):
    __slots__ = ("external_function",)
    EXTERNAL_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    external_function: IncidentExternalFunctionSnapshotItem
    def __init__(
        self, external_function: _Optional[_Union[IncidentExternalFunctionSnapshotItem, _Mapping]] = ...
    ) -> None: ...

class IncidentExternalFunctionSnapshotItem(_message.Message):
    __slots__ = ("version_id", "function_name")
    VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    version_id: str
    function_name: str
    def __init__(self, version_id: _Optional[str] = ..., function_name: _Optional[str] = ...) -> None: ...

class IncidentClusterSnapshot(_message.Message):
    __slots__ = ("nodes", "pods", "total_pods")
    NODES_FIELD_NUMBER: _ClassVar[int]
    PODS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_PODS_FIELD_NUMBER: _ClassVar[int]
    nodes: _containers.RepeatedCompositeFieldContainer[_nodes_pb2.KubernetesNodeData]
    pods: _containers.RepeatedCompositeFieldContainer[_pods_pb2.KubernetesPodData]
    total_pods: int
    def __init__(
        self,
        nodes: _Optional[_Iterable[_Union[_nodes_pb2.KubernetesNodeData, _Mapping]]] = ...,
        pods: _Optional[_Iterable[_Union[_pods_pb2.KubernetesPodData, _Mapping]]] = ...,
        total_pods: _Optional[int] = ...,
    ) -> None: ...

class MonitorIncident(_message.Message):
    __slots__ = (
        "id",
        "monitor_id",
        "started_at",
        "closed_at",
        "dedupe_key",
        "linked_entities",
        "metric_incident",
        "health_incident",
        "logs_incident",
        "sql_bad_rows_incident",
        "data_source_incident",
        "feature_drift_incident",
        "name",
        "snapshot",
        "archived_at",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    MONITOR_ID_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    CLOSED_AT_FIELD_NUMBER: _ClassVar[int]
    DEDUPE_KEY_FIELD_NUMBER: _ClassVar[int]
    LINKED_ENTITIES_FIELD_NUMBER: _ClassVar[int]
    METRIC_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    HEALTH_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    LOGS_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    SQL_BAD_ROWS_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    DATA_SOURCE_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    FEATURE_DRIFT_INCIDENT_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    ARCHIVED_AT_FIELD_NUMBER: _ClassVar[int]
    id: str
    monitor_id: str
    started_at: _timestamp_pb2.Timestamp
    closed_at: _timestamp_pb2.Timestamp
    dedupe_key: str
    linked_entities: _containers.RepeatedCompositeFieldContainer[_incident_pb2.IncidentLinkedEntity]
    metric_incident: MetricIncidentBody
    health_incident: HealthcheckIncidentBody
    logs_incident: LogsIncidentBody
    sql_bad_rows_incident: SqlBadRowsIncidentBody
    data_source_incident: DataSourceIncidentBody
    feature_drift_incident: FeatureDriftIncidentBody
    name: str
    snapshot: IncidentSnapshot
    archived_at: _timestamp_pb2.Timestamp
    def __init__(
        self,
        id: _Optional[str] = ...,
        monitor_id: _Optional[str] = ...,
        started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        closed_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        dedupe_key: _Optional[str] = ...,
        linked_entities: _Optional[_Iterable[_Union[_incident_pb2.IncidentLinkedEntity, _Mapping]]] = ...,
        metric_incident: _Optional[_Union[MetricIncidentBody, _Mapping]] = ...,
        health_incident: _Optional[_Union[HealthcheckIncidentBody, _Mapping]] = ...,
        logs_incident: _Optional[_Union[LogsIncidentBody, _Mapping]] = ...,
        sql_bad_rows_incident: _Optional[_Union[SqlBadRowsIncidentBody, _Mapping]] = ...,
        data_source_incident: _Optional[_Union[DataSourceIncidentBody, _Mapping]] = ...,
        feature_drift_incident: _Optional[_Union[FeatureDriftIncidentBody, _Mapping]] = ...,
        name: _Optional[str] = ...,
        snapshot: _Optional[_Union[IncidentSnapshot, _Mapping]] = ...,
        archived_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
    ) -> None: ...
