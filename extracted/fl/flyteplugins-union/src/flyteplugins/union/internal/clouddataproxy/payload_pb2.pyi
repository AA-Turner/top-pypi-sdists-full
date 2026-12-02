from buf.validate import validate_pb2 as _validate_pb2
from flyteplugins.union.internal.common import identifier_pb2 as _identifier_pb2
from flyteplugins.union.internal.common import quota_pb2 as _quota_pb2
from flyteplugins.union.internal.flyteidl.core import identifier_pb2 as _identifier_pb2_1
from flyteidl2.app import app_definition_pb2 as _app_definition_pb2
from flyteidl2.artifact import artifact_pb2 as _artifact_pb2
from flyteidl2.common import identifier_pb2 as _identifier_pb2_1_1
from flyteidl2.task import task_definition_pb2 as _task_definition_pb2
from flyteidl2.workflow import run_definition_pb2 as _run_definition_pb2
from google.protobuf import duration_pb2 as _duration_pb2
from google.protobuf import struct_pb2 as _struct_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ArtifactType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    ARTIFACT_TYPE_UNSPECIFIED: _ClassVar[ArtifactType]
    ARTIFACT_TYPE_REPORT: _ClassVar[ArtifactType]
    ARTIFACT_TYPE_CODE_BUNDLE: _ClassVar[ArtifactType]
    ARTIFACT_TYPE_CARD: _ClassVar[ArtifactType]

class ExecutionMetric(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    EXECUTION_METRIC_UNSPECIFIED: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_USED_MEMORY_BYTES_AVG: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_ALLOCATED_MEMORY_BYTES_AVG: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_REQUEST_MEMORY_BYTES: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_LIMIT_MEMORY_BYTES: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_MEMORY_UTILIZATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_USED_CPU_AVG: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_ALLOCATED_CPU_AVG: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_REQUEST_CPU: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_LIMIT_CPU: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_CPU_UTILIZATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_MEMORY_UTILIZATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_UTILIZATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_FRAME_BUFFER_UTILIZATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_SM_ACTIVE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_SM_OCCUPANCY: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_APP_REQUESTS: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_APP_RESPONSE_TIME_P50: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_APP_RESPONSE_TIME_P90: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_APP_RESPONSE_TIME_P95: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_APP_REPLICA_COUNT: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_TEMPERATURE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_MEMORY_TEMPERATURE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_POWER_USAGE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_SM_CLOCK: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_MEMORY_CLOCK: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_TENSOR_ACTIVE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_DRAM_ACTIVE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_PCIE_TX_BYTES: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_PCIE_RX_BYTES: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_NVLINK_BANDWIDTH: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_XID_LAST_ERROR: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_POWER_VIOLATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_THERMAL_VIOLATION: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_ECC_DBE_VOLATILE: _ClassVar[ExecutionMetric]
    EXECUTION_METRIC_GPU_UNCORRECTABLE_REMAPPED_ROWS: _ClassVar[ExecutionMetric]
ARTIFACT_TYPE_UNSPECIFIED: ArtifactType
ARTIFACT_TYPE_REPORT: ArtifactType
ARTIFACT_TYPE_CODE_BUNDLE: ArtifactType
ARTIFACT_TYPE_CARD: ArtifactType
EXECUTION_METRIC_UNSPECIFIED: ExecutionMetric
EXECUTION_METRIC_USED_MEMORY_BYTES_AVG: ExecutionMetric
EXECUTION_METRIC_ALLOCATED_MEMORY_BYTES_AVG: ExecutionMetric
EXECUTION_METRIC_REQUEST_MEMORY_BYTES: ExecutionMetric
EXECUTION_METRIC_LIMIT_MEMORY_BYTES: ExecutionMetric
EXECUTION_METRIC_MEMORY_UTILIZATION: ExecutionMetric
EXECUTION_METRIC_USED_CPU_AVG: ExecutionMetric
EXECUTION_METRIC_ALLOCATED_CPU_AVG: ExecutionMetric
EXECUTION_METRIC_REQUEST_CPU: ExecutionMetric
EXECUTION_METRIC_LIMIT_CPU: ExecutionMetric
EXECUTION_METRIC_CPU_UTILIZATION: ExecutionMetric
EXECUTION_METRIC_GPU_MEMORY_UTILIZATION: ExecutionMetric
EXECUTION_METRIC_GPU_UTILIZATION: ExecutionMetric
EXECUTION_METRIC_GPU_FRAME_BUFFER_UTILIZATION: ExecutionMetric
EXECUTION_METRIC_GPU_SM_ACTIVE: ExecutionMetric
EXECUTION_METRIC_GPU_SM_OCCUPANCY: ExecutionMetric
EXECUTION_METRIC_APP_REQUESTS: ExecutionMetric
EXECUTION_METRIC_APP_RESPONSE_TIME_P50: ExecutionMetric
EXECUTION_METRIC_APP_RESPONSE_TIME_P90: ExecutionMetric
EXECUTION_METRIC_APP_RESPONSE_TIME_P95: ExecutionMetric
EXECUTION_METRIC_APP_REPLICA_COUNT: ExecutionMetric
EXECUTION_METRIC_GPU_TEMPERATURE: ExecutionMetric
EXECUTION_METRIC_GPU_MEMORY_TEMPERATURE: ExecutionMetric
EXECUTION_METRIC_GPU_POWER_USAGE: ExecutionMetric
EXECUTION_METRIC_GPU_SM_CLOCK: ExecutionMetric
EXECUTION_METRIC_GPU_MEMORY_CLOCK: ExecutionMetric
EXECUTION_METRIC_GPU_TENSOR_ACTIVE: ExecutionMetric
EXECUTION_METRIC_GPU_DRAM_ACTIVE: ExecutionMetric
EXECUTION_METRIC_GPU_PCIE_TX_BYTES: ExecutionMetric
EXECUTION_METRIC_GPU_PCIE_RX_BYTES: ExecutionMetric
EXECUTION_METRIC_GPU_NVLINK_BANDWIDTH: ExecutionMetric
EXECUTION_METRIC_GPU_XID_LAST_ERROR: ExecutionMetric
EXECUTION_METRIC_GPU_POWER_VIOLATION: ExecutionMetric
EXECUTION_METRIC_GPU_THERMAL_VIOLATION: ExecutionMetric
EXECUTION_METRIC_GPU_ECC_DBE_VOLATILE: ExecutionMetric
EXECUTION_METRIC_GPU_UNCORRECTABLE_REMAPPED_ROWS: ExecutionMetric

class MetricRangeQueryProxyRequest(_message.Message):
    __slots__ = ["cluster_id", "range_query_request", "task_execution_id", "action_attempt_id", "app_id"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    RANGE_QUERY_REQUEST_FIELD_NUMBER: _ClassVar[int]
    TASK_EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    ACTION_ATTEMPT_ID_FIELD_NUMBER: _ClassVar[int]
    APP_ID_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    range_query_request: MetricRangeQueryRequest
    task_execution_id: _identifier_pb2_1.TaskExecutionIdentifier
    action_attempt_id: _identifier_pb2_1_1.ActionAttemptIdentifier
    app_id: _app_definition_pb2.Identifier
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., range_query_request: _Optional[_Union[MetricRangeQueryRequest, _Mapping]] = ..., task_execution_id: _Optional[_Union[_identifier_pb2_1.TaskExecutionIdentifier, _Mapping]] = ..., action_attempt_id: _Optional[_Union[_identifier_pb2_1_1.ActionAttemptIdentifier, _Mapping]] = ..., app_id: _Optional[_Union[_app_definition_pb2.Identifier, _Mapping]] = ...) -> None: ...

class MetricRangeQueryRequest(_message.Message):
    __slots__ = ["query", "start", "end", "step"]
    QUERY_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    END_FIELD_NUMBER: _ClassVar[int]
    STEP_FIELD_NUMBER: _ClassVar[int]
    query: str
    start: _timestamp_pb2.Timestamp
    end: _timestamp_pb2.Timestamp
    step: _duration_pb2.Duration
    def __init__(self, query: _Optional[str] = ..., start: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., end: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., step: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ...) -> None: ...

class MetricRangeQueryProxyResponse(_message.Message):
    __slots__ = ["data"]
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: _struct_pb2.Struct
    def __init__(self, data: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class GetResourceQuotaRequest(_message.Message):
    __slots__ = ["namespace"]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    namespace: str
    def __init__(self, namespace: _Optional[str] = ...) -> None: ...

class GetResourceQuotaProxyRequest(_message.Message):
    __slots__ = ["cluster_id", "namespace"]
    CLUSTER_ID_FIELD_NUMBER: _ClassVar[int]
    NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    cluster_id: _identifier_pb2.ClusterIdentifier
    namespace: _quota_pb2.Namespace
    def __init__(self, cluster_id: _Optional[_Union[_identifier_pb2.ClusterIdentifier, _Mapping]] = ..., namespace: _Optional[_Union[_quota_pb2.Namespace, _Mapping]] = ...) -> None: ...

class GetResourceQuotaProxyResponse(_message.Message):
    __slots__ = ["data"]
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    def __init__(self, data: _Optional[bytes] = ...) -> None: ...

class CreateDownloadLinkV2Request(_message.Message):
    __slots__ = ["artifact_type", "expires_in", "action_attempt_id", "app_id", "task_id", "artifact_id", "run_source"]
    ARTIFACT_TYPE_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_IN_FIELD_NUMBER: _ClassVar[int]
    ACTION_ATTEMPT_ID_FIELD_NUMBER: _ClassVar[int]
    APP_ID_FIELD_NUMBER: _ClassVar[int]
    TASK_ID_FIELD_NUMBER: _ClassVar[int]
    ARTIFACT_ID_FIELD_NUMBER: _ClassVar[int]
    RUN_SOURCE_FIELD_NUMBER: _ClassVar[int]
    artifact_type: ArtifactType
    expires_in: _duration_pb2.Duration
    action_attempt_id: _identifier_pb2_1_1.ActionAttemptIdentifier
    app_id: _app_definition_pb2.Identifier
    task_id: _task_definition_pb2.TaskIdentifier
    artifact_id: _artifact_pb2.ArtifactIdentifier
    run_source: _run_definition_pb2.RunSource
    def __init__(self, artifact_type: _Optional[_Union[ArtifactType, str]] = ..., expires_in: _Optional[_Union[_duration_pb2.Duration, _Mapping]] = ..., action_attempt_id: _Optional[_Union[_identifier_pb2_1_1.ActionAttemptIdentifier, _Mapping]] = ..., app_id: _Optional[_Union[_app_definition_pb2.Identifier, _Mapping]] = ..., task_id: _Optional[_Union[_task_definition_pb2.TaskIdentifier, _Mapping]] = ..., artifact_id: _Optional[_Union[_artifact_pb2.ArtifactIdentifier, _Mapping]] = ..., run_source: _Optional[_Union[_run_definition_pb2.RunSource, str]] = ...) -> None: ...

class CreateDownloadLinkV2Response(_message.Message):
    __slots__ = ["pre_signed_urls"]
    PRE_SIGNED_URLS_FIELD_NUMBER: _ClassVar[int]
    pre_signed_urls: PreSignedURLs
    def __init__(self, pre_signed_urls: _Optional[_Union[PreSignedURLs, _Mapping]] = ...) -> None: ...

class PreSignedURLs(_message.Message):
    __slots__ = ["signed_url", "expires_at"]
    SIGNED_URL_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    signed_url: _containers.RepeatedScalarFieldContainer[str]
    expires_at: _timestamp_pb2.Timestamp
    def __init__(self, signed_url: _Optional[_Iterable[str]] = ..., expires_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class GetActionAttemptMetricsRequest(_message.Message):
    __slots__ = ["id", "metrics"]
    ID_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    id: _identifier_pb2_1_1.ActionAttemptIdentifier
    metrics: _containers.RepeatedScalarFieldContainer[ExecutionMetric]
    def __init__(self, id: _Optional[_Union[_identifier_pb2_1_1.ActionAttemptIdentifier, _Mapping]] = ..., metrics: _Optional[_Iterable[_Union[ExecutionMetric, str]]] = ...) -> None: ...

class GetActionAttemptMetricsResponse(_message.Message):
    __slots__ = ["results"]
    RESULTS_FIELD_NUMBER: _ClassVar[int]
    results: _containers.RepeatedCompositeFieldContainer[ExecutionMetricResult]
    def __init__(self, results: _Optional[_Iterable[_Union[ExecutionMetricResult, _Mapping]]] = ...) -> None: ...

class ExecutionMetricResult(_message.Message):
    __slots__ = ["metric", "data", "error"]
    METRIC_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    metric: ExecutionMetric
    data: _struct_pb2.Struct
    error: str
    def __init__(self, metric: _Optional[_Union[ExecutionMetric, str]] = ..., data: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ..., error: _Optional[str] = ...) -> None: ...

class GetAppMetricsRequest(_message.Message):
    __slots__ = ["id", "metrics", "start_time", "end_time"]
    ID_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    START_TIME_FIELD_NUMBER: _ClassVar[int]
    END_TIME_FIELD_NUMBER: _ClassVar[int]
    id: _app_definition_pb2.Identifier
    metrics: _containers.RepeatedScalarFieldContainer[ExecutionMetric]
    start_time: _timestamp_pb2.Timestamp
    end_time: _timestamp_pb2.Timestamp
    def __init__(self, id: _Optional[_Union[_app_definition_pb2.Identifier, _Mapping]] = ..., metrics: _Optional[_Iterable[_Union[ExecutionMetric, str]]] = ..., start_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., end_time: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class GetAppMetricsResponse(_message.Message):
    __slots__ = ["results"]
    RESULTS_FIELD_NUMBER: _ClassVar[int]
    results: _containers.RepeatedCompositeFieldContainer[ExecutionMetricResult]
    def __init__(self, results: _Optional[_Iterable[_Union[ExecutionMetricResult, _Mapping]]] = ...) -> None: ...
