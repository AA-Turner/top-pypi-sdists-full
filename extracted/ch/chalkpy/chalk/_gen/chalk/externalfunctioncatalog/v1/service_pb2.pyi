from chalk._gen.chalk.arrow.v1 import arrow_pb2 as _arrow_pb2
from chalk._gen.chalk.auth.v1 import permissions_pb2 as _permissions_pb2
from chalk._gen.chalk.common.v1 import tag_filter_pb2 as _tag_filter_pb2
from chalk._gen.chalk.flags.v1 import flags_pb2 as _flags_pb2
from chalk._gen.chalk.runtime.v1 import remote_python_call_pb2 as _remote_python_call_pb2
from chalk._gen.chalk.sandbox.v1 import service_pb2 as _service_pb2
from chalk._gen.chalk.scalinggroup.v1 import service_pb2 as _service_pb2_1
from chalk._gen.chalk.utils.v1 import sensitive_pb2 as _sensitive_pb2
from chalk._gen.chalk.volume.v2 import volume_pb2 as _volume_pb2
from google.api import field_behavior_pb2 as _field_behavior_pb2
from google.protobuf import empty_pb2 as _empty_pb2
from google.protobuf import field_mask_pb2 as _field_mask_pb2
from google.protobuf import struct_pb2 as _struct_pb2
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

class RateLimitPer(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    RATE_LIMIT_PER_UNSPECIFIED: _ClassVar[RateLimitPer]
    RATE_LIMIT_PER_SECOND: _ClassVar[RateLimitPer]
    RATE_LIMIT_PER_MINUTE: _ClassVar[RateLimitPer]
    RATE_LIMIT_PER_HOUR: _ClassVar[RateLimitPer]

class SerializationFormat(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SERIALIZATION_FORMAT_UNSPECIFIED: _ClassVar[SerializationFormat]
    SERIALIZATION_FORMAT_PYARROW: _ClassVar[SerializationFormat]

class TracingMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    TRACING_MODE_UNSPECIFIED: _ClassVar[TracingMode]
    TRACING_MODE_PARENT_BASED_ALWAYS_OFF: _ClassVar[TracingMode]
    TRACING_MODE_PARENT_BASED_TRACE_ID_RATIO: _ClassVar[TracingMode]
    TRACING_MODE_ALWAYS_OFF: _ClassVar[TracingMode]

class ExternalFunctionSortColumn(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXTERNAL_FUNCTION_SORT_COLUMN_UNSPECIFIED: _ClassVar[ExternalFunctionSortColumn]
    EXTERNAL_FUNCTION_SORT_COLUMN_CREATED_AT: _ClassVar[ExternalFunctionSortColumn]
    EXTERNAL_FUNCTION_SORT_COLUMN_UPDATED_AT: _ClassVar[ExternalFunctionSortColumn]

class ExternalFunctionSortOrder(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXTERNAL_FUNCTION_SORT_ORDER_UNSPECIFIED: _ClassVar[ExternalFunctionSortOrder]
    EXTERNAL_FUNCTION_SORT_ORDER_DESC: _ClassVar[ExternalFunctionSortOrder]
    EXTERNAL_FUNCTION_SORT_ORDER_ASC: _ClassVar[ExternalFunctionSortOrder]

class ExternalFunctionVisibility(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXTERNAL_FUNCTION_VISIBILITY_UNSPECIFIED: _ClassVar[ExternalFunctionVisibility]
    EXTERNAL_FUNCTION_VISIBILITY_ACTIVE: _ClassVar[ExternalFunctionVisibility]
    EXTERNAL_FUNCTION_VISIBILITY_ARCHIVED: _ClassVar[ExternalFunctionVisibility]

class ExternalFunctionScheduledRunStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_UNSPECIFIED: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_SCHEDULED: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_RUNNING: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_COMPLETED: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_FAILED: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_CANCELED: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_NOT_READY: _ClassVar[ExternalFunctionScheduledRunStatus]
    EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_WAITING: _ClassVar[ExternalFunctionScheduledRunStatus]

RATE_LIMIT_PER_UNSPECIFIED: RateLimitPer
RATE_LIMIT_PER_SECOND: RateLimitPer
RATE_LIMIT_PER_MINUTE: RateLimitPer
RATE_LIMIT_PER_HOUR: RateLimitPer
SERIALIZATION_FORMAT_UNSPECIFIED: SerializationFormat
SERIALIZATION_FORMAT_PYARROW: SerializationFormat
TRACING_MODE_UNSPECIFIED: TracingMode
TRACING_MODE_PARENT_BASED_ALWAYS_OFF: TracingMode
TRACING_MODE_PARENT_BASED_TRACE_ID_RATIO: TracingMode
TRACING_MODE_ALWAYS_OFF: TracingMode
EXTERNAL_FUNCTION_SORT_COLUMN_UNSPECIFIED: ExternalFunctionSortColumn
EXTERNAL_FUNCTION_SORT_COLUMN_CREATED_AT: ExternalFunctionSortColumn
EXTERNAL_FUNCTION_SORT_COLUMN_UPDATED_AT: ExternalFunctionSortColumn
EXTERNAL_FUNCTION_SORT_ORDER_UNSPECIFIED: ExternalFunctionSortOrder
EXTERNAL_FUNCTION_SORT_ORDER_DESC: ExternalFunctionSortOrder
EXTERNAL_FUNCTION_SORT_ORDER_ASC: ExternalFunctionSortOrder
EXTERNAL_FUNCTION_VISIBILITY_UNSPECIFIED: ExternalFunctionVisibility
EXTERNAL_FUNCTION_VISIBILITY_ACTIVE: ExternalFunctionVisibility
EXTERNAL_FUNCTION_VISIBILITY_ARCHIVED: ExternalFunctionVisibility
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_UNSPECIFIED: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_SCHEDULED: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_RUNNING: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_COMPLETED: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_FAILED: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_CANCELED: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_NOT_READY: ExternalFunctionScheduledRunStatus
EXTERNAL_FUNCTION_SCHEDULED_RUN_STATUS_WAITING: ExternalFunctionScheduledRunStatus

class RetryPolicy(_message.Message):
    __slots__ = ("max_retries", "initial_backoff_ms", "backoff_multiplier", "max_backoff_ms", "key", "jitter")
    MAX_RETRIES_FIELD_NUMBER: _ClassVar[int]
    INITIAL_BACKOFF_MS_FIELD_NUMBER: _ClassVar[int]
    BACKOFF_MULTIPLIER_FIELD_NUMBER: _ClassVar[int]
    MAX_BACKOFF_MS_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    JITTER_FIELD_NUMBER: _ClassVar[int]
    max_retries: int
    initial_backoff_ms: int
    backoff_multiplier: float
    max_backoff_ms: int
    key: str
    jitter: bool
    def __init__(
        self,
        max_retries: _Optional[int] = ...,
        initial_backoff_ms: _Optional[int] = ...,
        backoff_multiplier: _Optional[float] = ...,
        max_backoff_ms: _Optional[int] = ...,
        key: _Optional[str] = ...,
        jitter: bool = ...,
    ) -> None: ...

class RateLimitPolicy(_message.Message):
    __slots__ = ("rate", "per", "key")
    RATE_FIELD_NUMBER: _ClassVar[int]
    PER_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    rate: int
    per: RateLimitPer
    key: str
    def __init__(
        self, rate: _Optional[int] = ..., per: _Optional[_Union[RateLimitPer, str]] = ..., key: _Optional[str] = ...
    ) -> None: ...

class ConcurrencyPolicy(_message.Message):
    __slots__ = ("max_concurrent", "key")
    MAX_CONCURRENT_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    max_concurrent: int
    key: str
    def __init__(self, max_concurrent: _Optional[int] = ..., key: _Optional[str] = ...) -> None: ...

class QueuePolicy(_message.Message):
    __slots__ = ("max_items", "key", "result_ttl_seconds")
    MAX_ITEMS_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    RESULT_TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    max_items: int
    key: str
    result_ttl_seconds: int
    def __init__(
        self, max_items: _Optional[int] = ..., key: _Optional[str] = ..., result_ttl_seconds: _Optional[int] = ...
    ) -> None: ...

class TracingPolicy(_message.Message):
    __slots__ = ("mode", "sample_rate")
    MODE_FIELD_NUMBER: _ClassVar[int]
    SAMPLE_RATE_FIELD_NUMBER: _ClassVar[int]
    mode: TracingMode
    sample_rate: float
    def __init__(
        self, mode: _Optional[_Union[TracingMode, str]] = ..., sample_rate: _Optional[float] = ...
    ) -> None: ...

class FunctionSourceLocation(_message.Message):
    __slots__ = ("path", "line_number", "column_number")
    PATH_FIELD_NUMBER: _ClassVar[int]
    LINE_NUMBER_FIELD_NUMBER: _ClassVar[int]
    COLUMN_NUMBER_FIELD_NUMBER: _ClassVar[int]
    path: str
    line_number: int
    column_number: int
    def __init__(
        self, path: _Optional[str] = ..., line_number: _Optional[int] = ..., column_number: _Optional[int] = ...
    ) -> None: ...

class FunctionConfig(_message.Message):
    __slots__ = (
        "serialization_format",
        "options",
        "max_buffer_duration",
        "max_batching_size",
        "retry_policy",
        "rate_limit",
        "concurrency",
        "queue",
        "schedule",
        "tracing",
        "source_location",
    )
    class OptionsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    SERIALIZATION_FORMAT_FIELD_NUMBER: _ClassVar[int]
    OPTIONS_FIELD_NUMBER: _ClassVar[int]
    MAX_BUFFER_DURATION_FIELD_NUMBER: _ClassVar[int]
    MAX_BATCHING_SIZE_FIELD_NUMBER: _ClassVar[int]
    RETRY_POLICY_FIELD_NUMBER: _ClassVar[int]
    RATE_LIMIT_FIELD_NUMBER: _ClassVar[int]
    CONCURRENCY_FIELD_NUMBER: _ClassVar[int]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    TRACING_FIELD_NUMBER: _ClassVar[int]
    SOURCE_LOCATION_FIELD_NUMBER: _ClassVar[int]
    serialization_format: SerializationFormat
    options: _containers.ScalarMap[str, str]
    max_buffer_duration: int
    max_batching_size: int
    retry_policy: RetryPolicy
    rate_limit: RateLimitPolicy
    concurrency: ConcurrencyPolicy
    queue: QueuePolicy
    schedule: str
    tracing: TracingPolicy
    source_location: FunctionSourceLocation
    def __init__(
        self,
        serialization_format: _Optional[_Union[SerializationFormat, str]] = ...,
        options: _Optional[_Mapping[str, str]] = ...,
        max_buffer_duration: _Optional[int] = ...,
        max_batching_size: _Optional[int] = ...,
        retry_policy: _Optional[_Union[RetryPolicy, _Mapping]] = ...,
        rate_limit: _Optional[_Union[RateLimitPolicy, _Mapping]] = ...,
        concurrency: _Optional[_Union[ConcurrencyPolicy, _Mapping]] = ...,
        queue: _Optional[_Union[QueuePolicy, _Mapping]] = ...,
        schedule: _Optional[str] = ...,
        tracing: _Optional[_Union[TracingPolicy, _Mapping]] = ...,
        source_location: _Optional[_Union[FunctionSourceLocation, _Mapping]] = ...,
    ) -> None: ...

class ExternalFunctionVersion(_message.Message):
    __slots__ = (
        "id",
        "function_id",
        "function_name",
        "version",
        "input_arrow_schema",
        "output_arrow_schema",
        "scaling_group_name",
        "scaling_group_revision_id",
        "created_at",
        "config",
        "deleted_at",
        "created_by",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    INPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_NAME_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_REVISION_ID_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    id: str
    function_id: str
    function_name: str
    version: int
    input_arrow_schema: _arrow_pb2.Schema
    output_arrow_schema: _arrow_pb2.Schema
    scaling_group_name: str
    scaling_group_revision_id: str
    created_at: _timestamp_pb2.Timestamp
    config: FunctionConfig
    deleted_at: _timestamp_pb2.Timestamp
    created_by: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        function_id: _Optional[str] = ...,
        function_name: _Optional[str] = ...,
        version: _Optional[int] = ...,
        input_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        output_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        scaling_group_name: _Optional[str] = ...,
        scaling_group_revision_id: _Optional[str] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        config: _Optional[_Union[FunctionConfig, _Mapping]] = ...,
        deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        created_by: _Optional[str] = ...,
    ) -> None: ...

class CreateExternalFunctionVersionRequest(_message.Message):
    __slots__ = ("function_name", "input_arrow_schema", "output_arrow_schema", "spec", "config", "volume_commits")
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    INPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    VOLUME_COMMITS_FIELD_NUMBER: _ClassVar[int]
    function_name: str
    input_arrow_schema: _arrow_pb2.Schema
    output_arrow_schema: _arrow_pb2.Schema
    spec: _service_pb2_1.ScalingGroupSpec
    config: FunctionConfig
    volume_commits: _containers.RepeatedCompositeFieldContainer[_volume_pb2.CommitIntent]
    def __init__(
        self,
        function_name: _Optional[str] = ...,
        input_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        output_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        spec: _Optional[_Union[_service_pb2_1.ScalingGroupSpec, _Mapping]] = ...,
        config: _Optional[_Union[FunctionConfig, _Mapping]] = ...,
        volume_commits: _Optional[_Iterable[_Union[_volume_pb2.CommitIntent, _Mapping]]] = ...,
    ) -> None: ...

class CreateExternalFunctionVersionResponse(_message.Message):
    __slots__ = ("external_function_version", "scaling_group")
    EXTERNAL_FUNCTION_VERSION_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    external_function_version: ExternalFunctionVersion
    scaling_group: _service_pb2_1.ScalingGroupResponse
    def __init__(
        self,
        external_function_version: _Optional[_Union[ExternalFunctionVersion, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
    ) -> None: ...

class ExternalFunctionVersionSpec(_message.Message):
    __slots__ = ("input_arrow_schema", "output_arrow_schema", "spec", "config", "volume_commits")
    INPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_ARROW_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    VOLUME_COMMITS_FIELD_NUMBER: _ClassVar[int]
    input_arrow_schema: _arrow_pb2.Schema
    output_arrow_schema: _arrow_pb2.Schema
    spec: _service_pb2_1.ScalingGroupSpec
    config: FunctionConfig
    volume_commits: _containers.RepeatedCompositeFieldContainer[_volume_pb2.CommitIntent]
    def __init__(
        self,
        input_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        output_arrow_schema: _Optional[_Union[_arrow_pb2.Schema, _Mapping]] = ...,
        spec: _Optional[_Union[_service_pb2_1.ScalingGroupSpec, _Mapping]] = ...,
        config: _Optional[_Union[FunctionConfig, _Mapping]] = ...,
        volume_commits: _Optional[_Iterable[_Union[_volume_pb2.CommitIntent, _Mapping]]] = ...,
    ) -> None: ...

class DesiredFunctionSpec(_message.Message):
    __slots__ = ("version_spec", "image", "sources", "local_secrets")
    class LocalSecretsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    VERSION_SPEC_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    SOURCES_FIELD_NUMBER: _ClassVar[int]
    LOCAL_SECRETS_FIELD_NUMBER: _ClassVar[int]
    version_spec: ExternalFunctionVersionSpec
    image: _service_pb2.ImageSpec
    sources: _containers.RepeatedCompositeFieldContainer[FunctionSourceMount]
    local_secrets: _containers.ScalarMap[str, str]
    def __init__(
        self,
        version_spec: _Optional[_Union[ExternalFunctionVersionSpec, _Mapping]] = ...,
        image: _Optional[_Union[_service_pb2.ImageSpec, _Mapping]] = ...,
        sources: _Optional[_Iterable[_Union[FunctionSourceMount, _Mapping]]] = ...,
        local_secrets: _Optional[_Mapping[str, str]] = ...,
    ) -> None: ...

class FunctionSourceMount(_message.Message):
    __slots__ = ("tree_digest", "mount_path")
    TREE_DIGEST_FIELD_NUMBER: _ClassVar[int]
    MOUNT_PATH_FIELD_NUMBER: _ClassVar[int]
    tree_digest: str
    mount_path: str
    def __init__(self, tree_digest: _Optional[str] = ..., mount_path: _Optional[str] = ...) -> None: ...

class FunctionSourceFile(_message.Message):
    __slots__ = ("path", "content_digest", "size", "mode")
    PATH_FIELD_NUMBER: _ClassVar[int]
    CONTENT_DIGEST_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    path: str
    content_digest: str
    size: int
    mode: int
    def __init__(
        self,
        path: _Optional[str] = ...,
        content_digest: _Optional[str] = ...,
        size: _Optional[int] = ...,
        mode: _Optional[int] = ...,
    ) -> None: ...

class FunctionSourceManifest(_message.Message):
    __slots__ = ("tree_digest", "files")
    TREE_DIGEST_FIELD_NUMBER: _ClassVar[int]
    FILES_FIELD_NUMBER: _ClassVar[int]
    tree_digest: str
    files: _containers.RepeatedCompositeFieldContainer[FunctionSourceFile]
    def __init__(
        self, tree_digest: _Optional[str] = ..., files: _Optional[_Iterable[_Union[FunctionSourceFile, _Mapping]]] = ...
    ) -> None: ...

class FunctionDeploymentInputs(_message.Message):
    __slots__ = ("manifests", "files", "uploaded_objects", "upload_volume")
    MANIFESTS_FIELD_NUMBER: _ClassVar[int]
    FILES_FIELD_NUMBER: _ClassVar[int]
    UPLOADED_OBJECTS_FIELD_NUMBER: _ClassVar[int]
    UPLOAD_VOLUME_FIELD_NUMBER: _ClassVar[int]
    manifests: _containers.RepeatedCompositeFieldContainer[FunctionSourceManifest]
    files: _containers.RepeatedCompositeFieldContainer[_volume_pb2.PathFileDelta]
    uploaded_objects: _containers.RepeatedCompositeFieldContainer[_volume_pb2.UploadedObjectReference]
    upload_volume: _volume_pb2.VolumeRef
    def __init__(
        self,
        manifests: _Optional[_Iterable[_Union[FunctionSourceManifest, _Mapping]]] = ...,
        files: _Optional[_Iterable[_Union[_volume_pb2.PathFileDelta, _Mapping]]] = ...,
        uploaded_objects: _Optional[_Iterable[_Union[_volume_pb2.UploadedObjectReference, _Mapping]]] = ...,
        upload_volume: _Optional[_Union[_volume_pb2.VolumeRef, _Mapping]] = ...,
    ) -> None: ...

class EnsureExternalFunctionRequest(_message.Message):
    __slots__ = ("request_id", "function_name", "spec", "force_new_version", "supplied_inputs")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    FORCE_NEW_VERSION_FIELD_NUMBER: _ClassVar[int]
    SUPPLIED_INPUTS_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    function_name: str
    spec: DesiredFunctionSpec
    force_new_version: bool
    supplied_inputs: FunctionDeploymentInputs
    def __init__(
        self,
        request_id: _Optional[str] = ...,
        function_name: _Optional[str] = ...,
        spec: _Optional[_Union[DesiredFunctionSpec, _Mapping]] = ...,
        force_new_version: bool = ...,
        supplied_inputs: _Optional[_Union[FunctionDeploymentInputs, _Mapping]] = ...,
    ) -> None: ...

class MissingFunctionDeploymentInputs(_message.Message):
    __slots__ = ("tree_digests", "file_digests", "upload_volume")
    TREE_DIGESTS_FIELD_NUMBER: _ClassVar[int]
    FILE_DIGESTS_FIELD_NUMBER: _ClassVar[int]
    UPLOAD_VOLUME_FIELD_NUMBER: _ClassVar[int]
    tree_digests: _containers.RepeatedScalarFieldContainer[str]
    file_digests: _containers.RepeatedScalarFieldContainer[str]
    upload_volume: _volume_pb2.VolumeRef
    def __init__(
        self,
        tree_digests: _Optional[_Iterable[str]] = ...,
        file_digests: _Optional[_Iterable[str]] = ...,
        upload_volume: _Optional[_Union[_volume_pb2.VolumeRef, _Mapping]] = ...,
    ) -> None: ...

class EnsuredExternalFunction(_message.Message):
    __slots__ = ("external_function", "scaling_group", "reused_version")
    EXTERNAL_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    REUSED_VERSION_FIELD_NUMBER: _ClassVar[int]
    external_function: ExternalFunction
    scaling_group: _service_pb2_1.ScalingGroupResponse
    reused_version: bool
    def __init__(
        self,
        external_function: _Optional[_Union[ExternalFunction, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
        reused_version: bool = ...,
    ) -> None: ...

class EnsureExternalFunctionResponse(_message.Message):
    __slots__ = ("complete", "missing_inputs", "pending_image_build")
    COMPLETE_FIELD_NUMBER: _ClassVar[int]
    MISSING_INPUTS_FIELD_NUMBER: _ClassVar[int]
    PENDING_IMAGE_BUILD_FIELD_NUMBER: _ClassVar[int]
    complete: EnsuredExternalFunction
    missing_inputs: MissingFunctionDeploymentInputs
    pending_image_build: _service_pb2.GetOrBuildCustomImageResponse
    def __init__(
        self,
        complete: _Optional[_Union[EnsuredExternalFunction, _Mapping]] = ...,
        missing_inputs: _Optional[_Union[MissingFunctionDeploymentInputs, _Mapping]] = ...,
        pending_image_build: _Optional[_Union[_service_pb2.GetOrBuildCustomImageResponse, _Mapping]] = ...,
    ) -> None: ...

class ExternalFunctionTraffic(_message.Message):
    __slots__ = ("targets",)
    TARGETS_FIELD_NUMBER: _ClassVar[int]
    targets: _containers.RepeatedCompositeFieldContainer[ExternalFunctionTrafficTarget]
    def __init__(
        self, targets: _Optional[_Iterable[_Union[ExternalFunctionTrafficTarget, _Mapping]]] = ...
    ) -> None: ...

class ExternalFunctionTrafficTarget(_message.Message):
    __slots__ = ("external_function_version_id", "latest_version", "percent")
    EXTERNAL_FUNCTION_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    LATEST_VERSION_FIELD_NUMBER: _ClassVar[int]
    PERCENT_FIELD_NUMBER: _ClassVar[int]
    external_function_version_id: str
    latest_version: _empty_pb2.Empty
    percent: int
    def __init__(
        self,
        external_function_version_id: _Optional[str] = ...,
        latest_version: _Optional[_Union[_empty_pb2.Empty, _Mapping]] = ...,
        percent: _Optional[int] = ...,
    ) -> None: ...

class CreateExternalFunctionRequest(_message.Message):
    __slots__ = ("function_name", "spec")
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    function_name: str
    spec: ExternalFunctionVersionSpec
    def __init__(
        self, function_name: _Optional[str] = ..., spec: _Optional[_Union[ExternalFunctionVersionSpec, _Mapping]] = ...
    ) -> None: ...

class CreateExternalFunctionResponse(_message.Message):
    __slots__ = ("external_function",)
    EXTERNAL_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    external_function: ExternalFunction
    def __init__(self, external_function: _Optional[_Union[ExternalFunction, _Mapping]] = ...) -> None: ...

class UpdateExternalFunctionRequest(_message.Message):
    __slots__ = ("external_function_id", "spec", "traffic", "update_mask")
    EXTERNAL_FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    SPEC_FIELD_NUMBER: _ClassVar[int]
    TRAFFIC_FIELD_NUMBER: _ClassVar[int]
    UPDATE_MASK_FIELD_NUMBER: _ClassVar[int]
    external_function_id: str
    spec: ExternalFunctionVersionSpec
    traffic: ExternalFunctionTraffic
    update_mask: _field_mask_pb2.FieldMask
    def __init__(
        self,
        external_function_id: _Optional[str] = ...,
        spec: _Optional[_Union[ExternalFunctionVersionSpec, _Mapping]] = ...,
        traffic: _Optional[_Union[ExternalFunctionTraffic, _Mapping]] = ...,
        update_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...,
    ) -> None: ...

class UpdateExternalFunctionResponse(_message.Message):
    __slots__ = ("external_function",)
    EXTERNAL_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    external_function: ExternalFunction
    def __init__(self, external_function: _Optional[_Union[ExternalFunction, _Mapping]] = ...) -> None: ...

class ExternalFunction(_message.Message):
    __slots__ = ("id", "name", "current_version", "created_at", "updated_at", "deleted_at", "created_by")
    ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CURRENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    DELETED_AT_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    id: str
    name: str
    current_version: ExternalFunctionVersion
    created_at: _timestamp_pb2.Timestamp
    updated_at: _timestamp_pb2.Timestamp
    deleted_at: _timestamp_pb2.Timestamp
    created_by: str
    def __init__(
        self,
        id: _Optional[str] = ...,
        name: _Optional[str] = ...,
        current_version: _Optional[_Union[ExternalFunctionVersion, _Mapping]] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        deleted_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        created_by: _Optional[str] = ...,
    ) -> None: ...

class GetExternalFunctionRequest(_message.Message):
    __slots__ = ("function_id", "function_name", "include_active_schedule", "include_scaling_group", "include_deleted")
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    function_id: str
    function_name: str
    include_active_schedule: bool
    include_scaling_group: bool
    include_deleted: bool
    def __init__(
        self,
        function_id: _Optional[str] = ...,
        function_name: _Optional[str] = ...,
        include_active_schedule: bool = ...,
        include_scaling_group: bool = ...,
        include_deleted: bool = ...,
    ) -> None: ...

class GetExternalFunctionResponse(_message.Message):
    __slots__ = ("external_function", "active_schedule", "scaling_group")
    EXTERNAL_FUNCTION_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    external_function: ExternalFunction
    active_schedule: ActiveSchedule
    scaling_group: _service_pb2_1.ScalingGroupResponse
    def __init__(
        self,
        external_function: _Optional[_Union[ExternalFunction, _Mapping]] = ...,
        active_schedule: _Optional[_Union[ActiveSchedule, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
    ) -> None: ...

class ExternalFunctionVersionKey(_message.Message):
    __slots__ = ("function_id", "function_name", "version")
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    function_id: str
    function_name: str
    version: int
    def __init__(
        self, function_id: _Optional[str] = ..., function_name: _Optional[str] = ..., version: _Optional[int] = ...
    ) -> None: ...

class GetExternalFunctionVersionRequest(_message.Message):
    __slots__ = (
        "id",
        "key",
        "include_scaling_group",
        "include_active_schedule",
        "visibility",
        "include_deleted",
        "include_scaling_group_revision",
    )
    ID_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    VISIBILITY_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCALING_GROUP_REVISION_FIELD_NUMBER: _ClassVar[int]
    id: str
    key: ExternalFunctionVersionKey
    include_scaling_group: bool
    include_active_schedule: bool
    visibility: _containers.RepeatedScalarFieldContainer[ExternalFunctionVisibility]
    include_deleted: bool
    include_scaling_group_revision: bool
    def __init__(
        self,
        id: _Optional[str] = ...,
        key: _Optional[_Union[ExternalFunctionVersionKey, _Mapping]] = ...,
        include_scaling_group: bool = ...,
        include_active_schedule: bool = ...,
        visibility: _Optional[_Iterable[_Union[ExternalFunctionVisibility, str]]] = ...,
        include_deleted: bool = ...,
        include_scaling_group_revision: bool = ...,
    ) -> None: ...

class GetExternalFunctionVersionResponse(_message.Message):
    __slots__ = ("external_function_version", "scaling_group", "active_schedule", "scaling_group_revision")
    EXTERNAL_FUNCTION_VERSION_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_REVISION_FIELD_NUMBER: _ClassVar[int]
    external_function_version: ExternalFunctionVersion
    scaling_group: _service_pb2_1.ScalingGroupResponse
    active_schedule: ActiveSchedule
    scaling_group_revision: _service_pb2_1.ScalingGroupRevisionResponse
    def __init__(
        self,
        external_function_version: _Optional[_Union[ExternalFunctionVersion, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
        active_schedule: _Optional[_Union[ActiveSchedule, _Mapping]] = ...,
        scaling_group_revision: _Optional[_Union[_service_pb2_1.ScalingGroupRevisionResponse, _Mapping]] = ...,
    ) -> None: ...

class ExternalFunctionVersionSourceFile(_message.Message):
    __slots__ = ("path", "size")
    PATH_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    path: str
    size: int
    def __init__(self, path: _Optional[str] = ..., size: _Optional[int] = ...) -> None: ...

class GetExternalFunctionVersionSourceRequest(_message.Message):
    __slots__ = ("function_version_id",)
    FUNCTION_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    function_version_id: str
    def __init__(self, function_version_id: _Optional[str] = ...) -> None: ...

class GetExternalFunctionVersionSourceResponse(_message.Message):
    __slots__ = ("volume_name", "volume_version_id", "primary_path", "source_files", "best_effort")
    VOLUME_NAME_FIELD_NUMBER: _ClassVar[int]
    VOLUME_VERSION_ID_FIELD_NUMBER: _ClassVar[int]
    PRIMARY_PATH_FIELD_NUMBER: _ClassVar[int]
    SOURCE_FILES_FIELD_NUMBER: _ClassVar[int]
    BEST_EFFORT_FIELD_NUMBER: _ClassVar[int]
    volume_name: str
    volume_version_id: int
    primary_path: str
    source_files: _containers.RepeatedCompositeFieldContainer[ExternalFunctionVersionSourceFile]
    best_effort: bool
    def __init__(
        self,
        volume_name: _Optional[str] = ...,
        volume_version_id: _Optional[int] = ...,
        primary_path: _Optional[str] = ...,
        source_files: _Optional[_Iterable[_Union[ExternalFunctionVersionSourceFile, _Mapping]]] = ...,
        best_effort: bool = ...,
    ) -> None: ...

class ActiveSchedule(_message.Message):
    __slots__ = ("cron",)
    CRON_FIELD_NUMBER: _ClassVar[int]
    cron: str
    def __init__(self, cron: _Optional[str] = ...) -> None: ...

class ListExternalFunctionVersionsRequest(_message.Message):
    __slots__ = (
        "function_id",
        "function_name",
        "ids",
        "cursor",
        "limit",
        "include_scaling_group",
        "include_deleted",
        "filters",
        "read_mask",
    )
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    IDS_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    READ_MASK_FIELD_NUMBER: _ClassVar[int]
    function_id: str
    function_name: str
    ids: _containers.RepeatedScalarFieldContainer[str]
    cursor: str
    limit: int
    include_scaling_group: bool
    include_deleted: bool
    filters: ListExternalFunctionVersionsFilters
    read_mask: _field_mask_pb2.FieldMask
    def __init__(
        self,
        function_id: _Optional[str] = ...,
        function_name: _Optional[str] = ...,
        ids: _Optional[_Iterable[str]] = ...,
        cursor: _Optional[str] = ...,
        limit: _Optional[int] = ...,
        include_scaling_group: bool = ...,
        include_deleted: bool = ...,
        filters: _Optional[_Union[ListExternalFunctionVersionsFilters, _Mapping]] = ...,
        read_mask: _Optional[_Union[_field_mask_pb2.FieldMask, _Mapping]] = ...,
    ) -> None: ...

class ListExternalFunctionVersionsFilters(_message.Message):
    __slots__ = ("visibility",)
    VISIBILITY_FIELD_NUMBER: _ClassVar[int]
    visibility: _containers.RepeatedScalarFieldContainer[ExternalFunctionVisibility]
    def __init__(self, visibility: _Optional[_Iterable[_Union[ExternalFunctionVisibility, str]]] = ...) -> None: ...

class ListExternalFunctionVersionsEntry(_message.Message):
    __slots__ = ("external_function_version", "scaling_group")
    EXTERNAL_FUNCTION_VERSION_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    external_function_version: ExternalFunctionVersion
    scaling_group: _service_pb2_1.ScalingGroupResponse
    def __init__(
        self,
        external_function_version: _Optional[_Union[ExternalFunctionVersion, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
    ) -> None: ...

class ListExternalFunctionVersionsResponse(_message.Message):
    __slots__ = ("entries", "next_cursor")
    ENTRIES_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    entries: _containers.RepeatedCompositeFieldContainer[ListExternalFunctionVersionsEntry]
    next_cursor: str
    def __init__(
        self,
        entries: _Optional[_Iterable[_Union[ListExternalFunctionVersionsEntry, _Mapping]]] = ...,
        next_cursor: _Optional[str] = ...,
    ) -> None: ...

class DeleteExternalFunctionVersionRequest(_message.Message):
    __slots__ = ("id", "key")
    ID_FIELD_NUMBER: _ClassVar[int]
    KEY_FIELD_NUMBER: _ClassVar[int]
    id: str
    key: ExternalFunctionVersionKey
    def __init__(
        self, id: _Optional[str] = ..., key: _Optional[_Union[ExternalFunctionVersionKey, _Mapping]] = ...
    ) -> None: ...

class DeleteExternalFunctionVersionResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class DeleteExternalFunctionRequest(_message.Message):
    __slots__ = ("function_id", "function_name")
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    function_id: str
    function_name: str
    def __init__(self, function_id: _Optional[str] = ..., function_name: _Optional[str] = ...) -> None: ...

class DeleteExternalFunctionResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ExternalFunctionSummary(_message.Message):
    __slots__ = (
        "name",
        "latest_version",
        "latest_scaling_group_name",
        "latest_updated_at",
        "config",
        "scaling_group",
        "active_schedule",
        "visibility",
        "created_at",
        "current_version",
        "function_id",
        "created_by",
        "has_expression",
    )
    NAME_FIELD_NUMBER: _ClassVar[int]
    LATEST_VERSION_FIELD_NUMBER: _ClassVar[int]
    LATEST_SCALING_GROUP_NAME_FIELD_NUMBER: _ClassVar[int]
    LATEST_UPDATED_AT_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    VISIBILITY_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    CURRENT_VERSION_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    HAS_EXPRESSION_FIELD_NUMBER: _ClassVar[int]
    name: str
    latest_version: int
    latest_scaling_group_name: str
    latest_updated_at: _timestamp_pb2.Timestamp
    config: FunctionConfig
    scaling_group: _service_pb2_1.ScalingGroupResponse
    active_schedule: ActiveSchedule
    visibility: _service_pb2_1.ScalingGroupVisibility
    created_at: _timestamp_pb2.Timestamp
    current_version: int
    function_id: str
    created_by: str
    has_expression: bool
    def __init__(
        self,
        name: _Optional[str] = ...,
        latest_version: _Optional[int] = ...,
        latest_scaling_group_name: _Optional[str] = ...,
        latest_updated_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        config: _Optional[_Union[FunctionConfig, _Mapping]] = ...,
        scaling_group: _Optional[_Union[_service_pb2_1.ScalingGroupResponse, _Mapping]] = ...,
        active_schedule: _Optional[_Union[ActiveSchedule, _Mapping]] = ...,
        visibility: _Optional[_Union[_service_pb2_1.ScalingGroupVisibility, str]] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        current_version: _Optional[int] = ...,
        function_id: _Optional[str] = ...,
        created_by: _Optional[str] = ...,
        has_expression: bool = ...,
    ) -> None: ...

class ListExternalFunctionsRequest(_message.Message):
    __slots__ = (
        "cursor",
        "limit",
        "include_scaling_group",
        "include_active_schedule",
        "include_deleted",
        "filters",
        "search",
        "sort_column",
        "sort_order",
    )
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_SCALING_GROUP_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_ACTIVE_SCHEDULE_FIELD_NUMBER: _ClassVar[int]
    INCLUDE_DELETED_FIELD_NUMBER: _ClassVar[int]
    FILTERS_FIELD_NUMBER: _ClassVar[int]
    SEARCH_FIELD_NUMBER: _ClassVar[int]
    SORT_COLUMN_FIELD_NUMBER: _ClassVar[int]
    SORT_ORDER_FIELD_NUMBER: _ClassVar[int]
    cursor: str
    limit: int
    include_scaling_group: bool
    include_active_schedule: bool
    include_deleted: bool
    filters: ListExternalFunctionsFilters
    search: str
    sort_column: ExternalFunctionSortColumn
    sort_order: ExternalFunctionSortOrder
    def __init__(
        self,
        cursor: _Optional[str] = ...,
        limit: _Optional[int] = ...,
        include_scaling_group: bool = ...,
        include_active_schedule: bool = ...,
        include_deleted: bool = ...,
        filters: _Optional[_Union[ListExternalFunctionsFilters, _Mapping]] = ...,
        search: _Optional[str] = ...,
        sort_column: _Optional[_Union[ExternalFunctionSortColumn, str]] = ...,
        sort_order: _Optional[_Union[ExternalFunctionSortOrder, str]] = ...,
    ) -> None: ...

class ListExternalFunctionsFilters(_message.Message):
    __slots__ = ("visibility", "statuses", "created_by", "tags", "tag_filter")
    class TagsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...

    VISIBILITY_FIELD_NUMBER: _ClassVar[int]
    STATUSES_FIELD_NUMBER: _ClassVar[int]
    CREATED_BY_FIELD_NUMBER: _ClassVar[int]
    TAGS_FIELD_NUMBER: _ClassVar[int]
    TAG_FILTER_FIELD_NUMBER: _ClassVar[int]
    visibility: _containers.RepeatedScalarFieldContainer[ExternalFunctionVisibility]
    statuses: _containers.RepeatedScalarFieldContainer[str]
    created_by: _containers.RepeatedScalarFieldContainer[str]
    tags: _containers.ScalarMap[str, str]
    tag_filter: _tag_filter_pb2.TagFilter
    def __init__(
        self,
        visibility: _Optional[_Iterable[_Union[ExternalFunctionVisibility, str]]] = ...,
        statuses: _Optional[_Iterable[str]] = ...,
        created_by: _Optional[_Iterable[str]] = ...,
        tags: _Optional[_Mapping[str, str]] = ...,
        tag_filter: _Optional[_Union[_tag_filter_pb2.TagFilter, _Mapping]] = ...,
    ) -> None: ...

class ListExternalFunctionsResponse(_message.Message):
    __slots__ = ("functions", "next_cursor")
    FUNCTIONS_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    functions: _containers.RepeatedCompositeFieldContainer[ExternalFunctionSummary]
    next_cursor: str
    def __init__(
        self,
        functions: _Optional[_Iterable[_Union[ExternalFunctionSummary, _Mapping]]] = ...,
        next_cursor: _Optional[str] = ...,
    ) -> None: ...

class ListExternalFunctionScheduledRunsRequest(_message.Message):
    __slots__ = ("function_id", "function_name", "cursor", "limit")
    FUNCTION_ID_FIELD_NUMBER: _ClassVar[int]
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    CURSOR_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    function_id: str
    function_name: str
    cursor: str
    limit: int
    def __init__(
        self,
        function_id: _Optional[str] = ...,
        function_name: _Optional[str] = ...,
        cursor: _Optional[str] = ...,
        limit: _Optional[int] = ...,
    ) -> None: ...

class ExternalFunctionScheduledRun(_message.Message):
    __slots__ = ("id", "status", "created_at", "metadata")
    class MetadataEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: _struct_pb2.Value
        def __init__(
            self, key: _Optional[str] = ..., value: _Optional[_Union[_struct_pb2.Value, _Mapping]] = ...
        ) -> None: ...

    ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    METADATA_FIELD_NUMBER: _ClassVar[int]
    id: int
    status: ExternalFunctionScheduledRunStatus
    created_at: _timestamp_pb2.Timestamp
    metadata: _containers.MessageMap[str, _struct_pb2.Value]
    def __init__(
        self,
        id: _Optional[int] = ...,
        status: _Optional[_Union[ExternalFunctionScheduledRunStatus, str]] = ...,
        created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ...,
        metadata: _Optional[_Mapping[str, _struct_pb2.Value]] = ...,
    ) -> None: ...

class ListExternalFunctionScheduledRunsResponse(_message.Message):
    __slots__ = ("runs", "next_cursor")
    RUNS_FIELD_NUMBER: _ClassVar[int]
    NEXT_CURSOR_FIELD_NUMBER: _ClassVar[int]
    runs: _containers.RepeatedCompositeFieldContainer[ExternalFunctionScheduledRun]
    next_cursor: str
    def __init__(
        self,
        runs: _Optional[_Iterable[_Union[ExternalFunctionScheduledRun, _Mapping]]] = ...,
        next_cursor: _Optional[str] = ...,
    ) -> None: ...

class CallExternalFunctionRequest(_message.Message):
    __slots__ = ("function", "remote_call_request", "enqueue_remote_call_request")
    FUNCTION_FIELD_NUMBER: _ClassVar[int]
    REMOTE_CALL_REQUEST_FIELD_NUMBER: _ClassVar[int]
    ENQUEUE_REMOTE_CALL_REQUEST_FIELD_NUMBER: _ClassVar[int]
    function: ExternalFunctionVersionKey
    remote_call_request: _remote_python_call_pb2.CallFunctionRequest
    enqueue_remote_call_request: _remote_python_call_pb2.EnqueueRemoteCallRequest
    def __init__(
        self,
        function: _Optional[_Union[ExternalFunctionVersionKey, _Mapping]] = ...,
        remote_call_request: _Optional[_Union[_remote_python_call_pb2.CallFunctionRequest, _Mapping]] = ...,
        enqueue_remote_call_request: _Optional[
            _Union[_remote_python_call_pb2.EnqueueRemoteCallRequest, _Mapping]
        ] = ...,
    ) -> None: ...

class CallExternalFunctionResponse(_message.Message):
    __slots__ = ("remote_call_response", "enqueue_remote_call_response")
    REMOTE_CALL_RESPONSE_FIELD_NUMBER: _ClassVar[int]
    ENQUEUE_REMOTE_CALL_RESPONSE_FIELD_NUMBER: _ClassVar[int]
    remote_call_response: _remote_python_call_pb2.CallFunctionResponse
    enqueue_remote_call_response: _remote_python_call_pb2.EnqueueRemoteCallResponse
    def __init__(
        self,
        remote_call_response: _Optional[_Union[_remote_python_call_pb2.CallFunctionResponse, _Mapping]] = ...,
        enqueue_remote_call_response: _Optional[
            _Union[_remote_python_call_pb2.EnqueueRemoteCallResponse, _Mapping]
        ] = ...,
    ) -> None: ...

class DescribeExternalFunctionJsonRequest(_message.Message):
    __slots__ = ("function",)
    FUNCTION_FIELD_NUMBER: _ClassVar[int]
    function: ExternalFunctionVersionKey
    def __init__(self, function: _Optional[_Union[ExternalFunctionVersionKey, _Mapping]] = ...) -> None: ...

class DescribeExternalFunctionJsonResponse(_message.Message):
    __slots__ = ("function_name", "version", "input_json_schema", "output_json_schema")
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    INPUT_JSON_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_JSON_SCHEMA_FIELD_NUMBER: _ClassVar[int]
    function_name: str
    version: int
    input_json_schema: _struct_pb2.Struct
    output_json_schema: _struct_pb2.Struct
    def __init__(
        self,
        function_name: _Optional[str] = ...,
        version: _Optional[int] = ...,
        input_json_schema: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...,
        output_json_schema: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...,
    ) -> None: ...

class CallExternalFunctionJsonRequest(_message.Message):
    __slots__ = ("function", "args")
    FUNCTION_FIELD_NUMBER: _ClassVar[int]
    ARGS_FIELD_NUMBER: _ClassVar[int]
    function: ExternalFunctionVersionKey
    args: _struct_pb2.Struct
    def __init__(
        self,
        function: _Optional[_Union[ExternalFunctionVersionKey, _Mapping]] = ...,
        args: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...,
    ) -> None: ...

class CallExternalFunctionJsonResponse(_message.Message):
    __slots__ = ("function_name", "version", "result")
    FUNCTION_NAME_FIELD_NUMBER: _ClassVar[int]
    VERSION_FIELD_NUMBER: _ClassVar[int]
    RESULT_FIELD_NUMBER: _ClassVar[int]
    function_name: str
    version: int
    result: _struct_pb2.Struct
    def __init__(
        self,
        function_name: _Optional[str] = ...,
        version: _Optional[int] = ...,
        result: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...,
    ) -> None: ...
