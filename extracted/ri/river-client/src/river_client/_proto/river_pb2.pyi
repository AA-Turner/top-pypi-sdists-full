import datetime

from . import top_logprobs_pb2 as _top_logprobs_pb2
from google.protobuf import struct_pb2 as _struct_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SamplingPolicySelection(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SAMPLING_POLICY_SELECTION_ORDERED: _ClassVar[SamplingPolicySelection]
    SAMPLING_POLICY_SELECTION_LATEST_SNAPSHOT: _ClassVar[SamplingPolicySelection]

class PtqMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    PTQ_MODE_UNSPECIFIED: _ClassVar[PtqMode]
    PTQ_MODE_RTN: _ClassVar[PtqMode]
    PTQ_MODE_GPTQ: _ClassVar[PtqMode]

class PtqJobStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    PTQ_JOB_STATUS_UNSPECIFIED: _ClassVar[PtqJobStatus]
    PTQ_JOB_STATUS_QUEUED: _ClassVar[PtqJobStatus]
    PTQ_JOB_STATUS_RUNNING: _ClassVar[PtqJobStatus]
    PTQ_JOB_STATUS_SUCCEEDED: _ClassVar[PtqJobStatus]
    PTQ_JOB_STATUS_FAILED: _ClassVar[PtqJobStatus]
    PTQ_JOB_STATUS_CANCELLED: _ClassVar[PtqJobStatus]
SAMPLING_POLICY_SELECTION_ORDERED: SamplingPolicySelection
SAMPLING_POLICY_SELECTION_LATEST_SNAPSHOT: SamplingPolicySelection
PTQ_MODE_UNSPECIFIED: PtqMode
PTQ_MODE_RTN: PtqMode
PTQ_MODE_GPTQ: PtqMode
PTQ_JOB_STATUS_UNSPECIFIED: PtqJobStatus
PTQ_JOB_STATUS_QUEUED: PtqJobStatus
PTQ_JOB_STATUS_RUNNING: PtqJobStatus
PTQ_JOB_STATUS_SUCCEEDED: PtqJobStatus
PTQ_JOB_STATUS_FAILED: PtqJobStatus
PTQ_JOB_STATUS_CANCELLED: PtqJobStatus

class AsyncResponse(_message.Message):
    __slots__ = ("request_id", "type")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    type: str
    def __init__(self, request_id: _Optional[str] = ..., type: _Optional[str] = ...) -> None: ...

class TensorData(_message.Message):
    __slots__ = ("data",)
    DATA_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    def __init__(self, data: _Optional[bytes] = ...) -> None: ...

class ModelInputChunk(_message.Message):
    __slots__ = ("encoded_text", "image", "image_asset_pointer")
    ENCODED_TEXT_FIELD_NUMBER: _ClassVar[int]
    IMAGE_FIELD_NUMBER: _ClassVar[int]
    IMAGE_ASSET_POINTER_FIELD_NUMBER: _ClassVar[int]
    encoded_text: EncodedTextChunk
    image: ImageChunk
    image_asset_pointer: ImageAssetPointerChunk
    def __init__(self, encoded_text: _Optional[_Union[EncodedTextChunk, _Mapping]] = ..., image: _Optional[_Union[ImageChunk, _Mapping]] = ..., image_asset_pointer: _Optional[_Union[ImageAssetPointerChunk, _Mapping]] = ...) -> None: ...

class EncodedTextChunk(_message.Message):
    __slots__ = ("tokens",)
    TOKENS_FIELD_NUMBER: _ClassVar[int]
    tokens: _containers.RepeatedScalarFieldContainer[int]
    def __init__(self, tokens: _Optional[_Iterable[int]] = ...) -> None: ...

class ImageChunk(_message.Message):
    __slots__ = ("data", "format", "expected_tokens")
    DATA_FIELD_NUMBER: _ClassVar[int]
    FORMAT_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_TOKENS_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    format: str
    expected_tokens: int
    def __init__(self, data: _Optional[bytes] = ..., format: _Optional[str] = ..., expected_tokens: _Optional[int] = ...) -> None: ...

class ImageAssetPointerChunk(_message.Message):
    __slots__ = ("location", "format", "expected_tokens")
    LOCATION_FIELD_NUMBER: _ClassVar[int]
    FORMAT_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_TOKENS_FIELD_NUMBER: _ClassVar[int]
    location: str
    format: str
    expected_tokens: int
    def __init__(self, location: _Optional[str] = ..., format: _Optional[str] = ..., expected_tokens: _Optional[int] = ...) -> None: ...

class ModelInput(_message.Message):
    __slots__ = ("chunks",)
    CHUNKS_FIELD_NUMBER: _ClassVar[int]
    chunks: _containers.RepeatedCompositeFieldContainer[ModelInputChunk]
    def __init__(self, chunks: _Optional[_Iterable[_Union[ModelInputChunk, _Mapping]]] = ...) -> None: ...

class LoraConfig(_message.Message):
    __slots__ = ("rank", "seed", "train_unembed", "train_mlp", "train_attn", "alpha")
    RANK_FIELD_NUMBER: _ClassVar[int]
    SEED_FIELD_NUMBER: _ClassVar[int]
    TRAIN_UNEMBED_FIELD_NUMBER: _ClassVar[int]
    TRAIN_MLP_FIELD_NUMBER: _ClassVar[int]
    TRAIN_ATTN_FIELD_NUMBER: _ClassVar[int]
    ALPHA_FIELD_NUMBER: _ClassVar[int]
    rank: int
    seed: int
    train_unembed: bool
    train_mlp: bool
    train_attn: bool
    alpha: float
    def __init__(self, rank: _Optional[int] = ..., seed: _Optional[int] = ..., train_unembed: bool = ..., train_mlp: bool = ..., train_attn: bool = ..., alpha: _Optional[float] = ...) -> None: ...

class AdamParams(_message.Message):
    __slots__ = ("learning_rate", "beta1", "beta2", "eps", "weight_decay", "grad_clip_norm", "gradient_scale")
    LEARNING_RATE_FIELD_NUMBER: _ClassVar[int]
    BETA1_FIELD_NUMBER: _ClassVar[int]
    BETA2_FIELD_NUMBER: _ClassVar[int]
    EPS_FIELD_NUMBER: _ClassVar[int]
    WEIGHT_DECAY_FIELD_NUMBER: _ClassVar[int]
    GRAD_CLIP_NORM_FIELD_NUMBER: _ClassVar[int]
    GRADIENT_SCALE_FIELD_NUMBER: _ClassVar[int]
    learning_rate: float
    beta1: float
    beta2: float
    eps: float
    weight_decay: float
    grad_clip_norm: float
    gradient_scale: float
    def __init__(self, learning_rate: _Optional[float] = ..., beta1: _Optional[float] = ..., beta2: _Optional[float] = ..., eps: _Optional[float] = ..., weight_decay: _Optional[float] = ..., grad_clip_norm: _Optional[float] = ..., gradient_scale: _Optional[float] = ...) -> None: ...

class Datum(_message.Message):
    __slots__ = ("data", "resolved_image_handles")
    DATA_FIELD_NUMBER: _ClassVar[int]
    RESOLVED_IMAGE_HANDLES_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    resolved_image_handles: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, data: _Optional[bytes] = ..., resolved_image_handles: _Optional[_Iterable[str]] = ...) -> None: ...

class Checkpoint(_message.Message):
    __slots__ = ("checkpoint_id", "checkpoint_type", "time", "river_path", "size_bytes", "public", "training_run_id")
    CHECKPOINT_ID_FIELD_NUMBER: _ClassVar[int]
    CHECKPOINT_TYPE_FIELD_NUMBER: _ClassVar[int]
    TIME_FIELD_NUMBER: _ClassVar[int]
    RIVER_PATH_FIELD_NUMBER: _ClassVar[int]
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    PUBLIC_FIELD_NUMBER: _ClassVar[int]
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    checkpoint_id: str
    checkpoint_type: str
    time: _timestamp_pb2.Timestamp
    river_path: str
    size_bytes: int
    public: bool
    training_run_id: str
    def __init__(self, checkpoint_id: _Optional[str] = ..., checkpoint_type: _Optional[str] = ..., time: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., river_path: _Optional[str] = ..., size_bytes: _Optional[int] = ..., public: bool = ..., training_run_id: _Optional[str] = ...) -> None: ...

class TrainingRun(_message.Message):
    __slots__ = ("training_run_id", "base_model", "model_owner", "is_lora", "corrupted", "lora_rank", "last_request_time", "last_checkpoint", "last_inference_checkpoint", "user_metadata")
    class UserMetadataEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    MODEL_OWNER_FIELD_NUMBER: _ClassVar[int]
    IS_LORA_FIELD_NUMBER: _ClassVar[int]
    CORRUPTED_FIELD_NUMBER: _ClassVar[int]
    LORA_RANK_FIELD_NUMBER: _ClassVar[int]
    LAST_REQUEST_TIME_FIELD_NUMBER: _ClassVar[int]
    LAST_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    LAST_INFERENCE_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    USER_METADATA_FIELD_NUMBER: _ClassVar[int]
    training_run_id: str
    base_model: str
    model_owner: str
    is_lora: bool
    corrupted: bool
    lora_rank: int
    last_request_time: _timestamp_pb2.Timestamp
    last_checkpoint: Checkpoint
    last_inference_checkpoint: Checkpoint
    user_metadata: _containers.ScalarMap[str, str]
    def __init__(self, training_run_id: _Optional[str] = ..., base_model: _Optional[str] = ..., model_owner: _Optional[str] = ..., is_lora: bool = ..., corrupted: bool = ..., lora_rank: _Optional[int] = ..., last_request_time: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., last_checkpoint: _Optional[_Union[Checkpoint, _Mapping]] = ..., last_inference_checkpoint: _Optional[_Union[Checkpoint, _Mapping]] = ..., user_metadata: _Optional[_Mapping[str, str]] = ...) -> None: ...

class HealthCheckRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class HealthCheckResponse(_message.Message):
    __slots__ = ("status",)
    STATUS_FIELD_NUMBER: _ClassVar[int]
    status: str
    def __init__(self, status: _Optional[str] = ...) -> None: ...

class GetServerCapabilitiesRequest(_message.Message):
    __slots__ = ("model_name",)
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    model_name: str
    def __init__(self, model_name: _Optional[str] = ...) -> None: ...

class SupportedModel(_message.Message):
    __slots__ = ("model_name", "features")
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    FEATURES_FIELD_NUMBER: _ClassVar[int]
    model_name: str
    features: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, model_name: _Optional[str] = ..., features: _Optional[_Iterable[str]] = ...) -> None: ...

class GetServerCapabilitiesResponse(_message.Message):
    __slots__ = ("supported_models", "features")
    SUPPORTED_MODELS_FIELD_NUMBER: _ClassVar[int]
    FEATURES_FIELD_NUMBER: _ClassVar[int]
    supported_models: _containers.RepeatedCompositeFieldContainer[SupportedModel]
    features: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, supported_models: _Optional[_Iterable[_Union[SupportedModel, _Mapping]]] = ..., features: _Optional[_Iterable[str]] = ...) -> None: ...

class PrepareLossRequest(_message.Message):
    __slots__ = ("model_name", "graph", "model_id")
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    GRAPH_FIELD_NUMBER: _ClassVar[int]
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    model_name: str
    graph: bytes
    model_id: str
    def __init__(self, model_name: _Optional[str] = ..., graph: _Optional[bytes] = ..., model_id: _Optional[str] = ...) -> None: ...

class PrepareLossResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CreateSessionRequest(_message.Message):
    __slots__ = ("tags", "sdk_version", "user_metadata")
    class TagsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    class UserMetadataEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    TAGS_FIELD_NUMBER: _ClassVar[int]
    SDK_VERSION_FIELD_NUMBER: _ClassVar[int]
    USER_METADATA_FIELD_NUMBER: _ClassVar[int]
    tags: _containers.ScalarMap[str, str]
    sdk_version: str
    user_metadata: _containers.ScalarMap[str, str]
    def __init__(self, tags: _Optional[_Mapping[str, str]] = ..., sdk_version: _Optional[str] = ..., user_metadata: _Optional[_Mapping[str, str]] = ...) -> None: ...

class CreateSessionResponse(_message.Message):
    __slots__ = ("session_id", "info_message", "warning_message", "error_message")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    INFO_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    WARNING_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    info_message: str
    warning_message: str
    error_message: str
    def __init__(self, session_id: _Optional[str] = ..., info_message: _Optional[str] = ..., warning_message: _Optional[str] = ..., error_message: _Optional[str] = ...) -> None: ...

class SessionHeartbeatRequest(_message.Message):
    __slots__ = ("session_id",)
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    def __init__(self, session_id: _Optional[str] = ...) -> None: ...

class SessionHeartbeatResponse(_message.Message):
    __slots__ = ("success", "capacity_status")
    SUCCESS_FIELD_NUMBER: _ClassVar[int]
    CAPACITY_STATUS_FIELD_NUMBER: _ClassVar[int]
    success: bool
    capacity_status: _containers.RepeatedCompositeFieldContainer[CapacityStatus]
    def __init__(self, success: bool = ..., capacity_status: _Optional[_Iterable[_Union[CapacityStatus, _Mapping]]] = ...) -> None: ...

class CapacityStatus(_message.Message):
    __slots__ = ("training_run_id", "workload", "state", "capacity_wait", "observed_at")
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    WORKLOAD_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    CAPACITY_WAIT_FIELD_NUMBER: _ClassVar[int]
    OBSERVED_AT_FIELD_NUMBER: _ClassVar[int]
    training_run_id: str
    workload: str
    state: str
    capacity_wait: bool
    observed_at: _timestamp_pb2.Timestamp
    def __init__(self, training_run_id: _Optional[str] = ..., workload: _Optional[str] = ..., state: _Optional[str] = ..., capacity_wait: bool = ..., observed_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class CreateModelRequest(_message.Message):
    __slots__ = ("session_id", "model_seq_id", "base_model", "lora_config", "user_metadata", "training_data_attestation_id", "full_weight", "train_router")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    LORA_CONFIG_FIELD_NUMBER: _ClassVar[int]
    USER_METADATA_FIELD_NUMBER: _ClassVar[int]
    TRAINING_DATA_ATTESTATION_ID_FIELD_NUMBER: _ClassVar[int]
    FULL_WEIGHT_FIELD_NUMBER: _ClassVar[int]
    TRAIN_ROUTER_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    model_seq_id: int
    base_model: str
    lora_config: LoraConfig
    user_metadata: _struct_pb2.Struct
    training_data_attestation_id: str
    full_weight: bool
    train_router: bool
    def __init__(self, session_id: _Optional[str] = ..., model_seq_id: _Optional[int] = ..., base_model: _Optional[str] = ..., lora_config: _Optional[_Union[LoraConfig, _Mapping]] = ..., user_metadata: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ..., training_data_attestation_id: _Optional[str] = ..., full_weight: bool = ..., train_router: bool = ...) -> None: ...

class TrainingDataArtifact(_message.Message):
    __slots__ = ("name", "expected_sha256", "content")
    NAME_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_SHA256_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    name: str
    expected_sha256: str
    content: bytes
    def __init__(self, name: _Optional[str] = ..., expected_sha256: _Optional[str] = ..., content: _Optional[bytes] = ...) -> None: ...

class AttestedTrainingDataArtifact(_message.Message):
    __slots__ = ("name", "sha256", "size_bytes")
    NAME_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    name: str
    sha256: str
    size_bytes: int
    def __init__(self, name: _Optional[str] = ..., sha256: _Optional[str] = ..., size_bytes: _Optional[int] = ...) -> None: ...

class CreateTrainingDataAttestationRequest(_message.Message):
    __slots__ = ("session_id", "artifacts")
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    ARTIFACTS_FIELD_NUMBER: _ClassVar[int]
    session_id: str
    artifacts: _containers.RepeatedCompositeFieldContainer[TrainingDataArtifact]
    def __init__(self, session_id: _Optional[str] = ..., artifacts: _Optional[_Iterable[_Union[TrainingDataArtifact, _Mapping]]] = ...) -> None: ...

class CreateTrainingDataAttestationResponse(_message.Message):
    __slots__ = ("training_data_attestation_id", "artifacts")
    TRAINING_DATA_ATTESTATION_ID_FIELD_NUMBER: _ClassVar[int]
    ARTIFACTS_FIELD_NUMBER: _ClassVar[int]
    training_data_attestation_id: str
    artifacts: _containers.RepeatedCompositeFieldContainer[AttestedTrainingDataArtifact]
    def __init__(self, training_data_attestation_id: _Optional[str] = ..., artifacts: _Optional[_Iterable[_Union[AttestedTrainingDataArtifact, _Mapping]]] = ...) -> None: ...

class GetInfoRequest(_message.Message):
    __slots__ = ("model_id",)
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    def __init__(self, model_id: _Optional[str] = ...) -> None: ...

class ModelData(_message.Message):
    __slots__ = ("arch", "model_name", "tokenizer_id")
    ARCH_FIELD_NUMBER: _ClassVar[int]
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    TOKENIZER_ID_FIELD_NUMBER: _ClassVar[int]
    arch: str
    model_name: str
    tokenizer_id: str
    def __init__(self, arch: _Optional[str] = ..., model_name: _Optional[str] = ..., tokenizer_id: _Optional[str] = ...) -> None: ...

class PolicyVersion(_message.Message):
    __slots__ = ("id", "lineage_id", "step", "parent_id")
    ID_FIELD_NUMBER: _ClassVar[int]
    LINEAGE_ID_FIELD_NUMBER: _ClassVar[int]
    STEP_FIELD_NUMBER: _ClassVar[int]
    PARENT_ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    lineage_id: str
    step: int
    parent_id: str
    def __init__(self, id: _Optional[str] = ..., lineage_id: _Optional[str] = ..., step: _Optional[int] = ..., parent_id: _Optional[str] = ...) -> None: ...

class GetInfoResponse(_message.Message):
    __slots__ = ("type", "model_data", "model_id", "is_lora", "lora_rank", "model_name", "policy_version", "latest_auto_checkpoint", "last_auto_checkpoint_error", "run_storage_bytes")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    MODEL_DATA_FIELD_NUMBER: _ClassVar[int]
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    IS_LORA_FIELD_NUMBER: _ClassVar[int]
    LORA_RANK_FIELD_NUMBER: _ClassVar[int]
    MODEL_NAME_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    LATEST_AUTO_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    LAST_AUTO_CHECKPOINT_ERROR_FIELD_NUMBER: _ClassVar[int]
    RUN_STORAGE_BYTES_FIELD_NUMBER: _ClassVar[int]
    type: str
    model_data: ModelData
    model_id: str
    is_lora: bool
    lora_rank: int
    model_name: str
    policy_version: PolicyVersion
    latest_auto_checkpoint: AutoCheckpoint
    last_auto_checkpoint_error: str
    run_storage_bytes: int
    def __init__(self, type: _Optional[str] = ..., model_data: _Optional[_Union[ModelData, _Mapping]] = ..., model_id: _Optional[str] = ..., is_lora: bool = ..., lora_rank: _Optional[int] = ..., model_name: _Optional[str] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ..., latest_auto_checkpoint: _Optional[_Union[AutoCheckpoint, _Mapping]] = ..., last_auto_checkpoint_error: _Optional[str] = ..., run_storage_bytes: _Optional[int] = ...) -> None: ...

class AutoCheckpoint(_message.Message):
    __slots__ = ("path", "policy_version", "size_bytes", "created_at")
    PATH_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    path: str
    policy_version: PolicyVersion
    size_bytes: int
    created_at: _timestamp_pb2.Timestamp
    def __init__(self, path: _Optional[str] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ..., size_bytes: _Optional[int] = ..., created_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class UnloadModelRequest(_message.Message):
    __slots__ = ("model_id", "seq_id")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ...) -> None: ...

class ForwardBackwardInput(_message.Message):
    __slots__ = ("data", "loss_fn", "loss_fn_config", "gradient_accumulation", "init_gradients", "compute_expert_flip_metric", "force_routing_replay", "resolved_images", "routing_replay_fallback", "allow_routing_fallback", "routing_chunks")
    class LossFnConfigEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: float
        def __init__(self, key: _Optional[str] = ..., value: _Optional[float] = ...) -> None: ...
    class ResolvedImagesEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: bytes
        def __init__(self, key: _Optional[str] = ..., value: _Optional[bytes] = ...) -> None: ...
    class RoutingChunksEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: int
        value: RoutingChunkList
        def __init__(self, key: _Optional[int] = ..., value: _Optional[_Union[RoutingChunkList, _Mapping]] = ...) -> None: ...
    DATA_FIELD_NUMBER: _ClassVar[int]
    LOSS_FN_FIELD_NUMBER: _ClassVar[int]
    LOSS_FN_CONFIG_FIELD_NUMBER: _ClassVar[int]
    GRADIENT_ACCUMULATION_FIELD_NUMBER: _ClassVar[int]
    INIT_GRADIENTS_FIELD_NUMBER: _ClassVar[int]
    COMPUTE_EXPERT_FLIP_METRIC_FIELD_NUMBER: _ClassVar[int]
    FORCE_ROUTING_REPLAY_FIELD_NUMBER: _ClassVar[int]
    RESOLVED_IMAGES_FIELD_NUMBER: _ClassVar[int]
    ROUTING_REPLAY_FALLBACK_FIELD_NUMBER: _ClassVar[int]
    ALLOW_ROUTING_FALLBACK_FIELD_NUMBER: _ClassVar[int]
    ROUTING_CHUNKS_FIELD_NUMBER: _ClassVar[int]
    data: _containers.RepeatedCompositeFieldContainer[Datum]
    loss_fn: str
    loss_fn_config: _containers.ScalarMap[str, float]
    gradient_accumulation: bool
    init_gradients: bool
    compute_expert_flip_metric: bool
    force_routing_replay: str
    resolved_images: _containers.ScalarMap[str, bytes]
    routing_replay_fallback: RoutingReplayFallback
    allow_routing_fallback: bool
    routing_chunks: _containers.MessageMap[int, RoutingChunkList]
    def __init__(self, data: _Optional[_Iterable[_Union[Datum, _Mapping]]] = ..., loss_fn: _Optional[str] = ..., loss_fn_config: _Optional[_Mapping[str, float]] = ..., gradient_accumulation: bool = ..., init_gradients: bool = ..., compute_expert_flip_metric: bool = ..., force_routing_replay: _Optional[str] = ..., resolved_images: _Optional[_Mapping[str, bytes]] = ..., routing_replay_fallback: _Optional[_Union[RoutingReplayFallback, _Mapping]] = ..., allow_routing_fallback: bool = ..., routing_chunks: _Optional[_Mapping[int, RoutingChunkList]] = ...) -> None: ...

class RoutingChunkList(_message.Message):
    __slots__ = ("handles",)
    HANDLES_FIELD_NUMBER: _ClassVar[int]
    handles: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, handles: _Optional[_Iterable[str]] = ...) -> None: ...

class RoutingReplayFallback(_message.Message):
    __slots__ = ("force_routing_replay", "compute_expert_flip_metric")
    FORCE_ROUTING_REPLAY_FIELD_NUMBER: _ClassVar[int]
    COMPUTE_EXPERT_FLIP_METRIC_FIELD_NUMBER: _ClassVar[int]
    force_routing_replay: str
    compute_expert_flip_metric: bool
    def __init__(self, force_routing_replay: _Optional[str] = ..., compute_expert_flip_metric: bool = ...) -> None: ...

class ForwardRequest(_message.Message):
    __slots__ = ("model_id", "seq_id", "forward_input", "expected_policy_id")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    FORWARD_INPUT_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    forward_input: ForwardBackwardInput
    expected_policy_id: str
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ..., forward_input: _Optional[_Union[ForwardBackwardInput, _Mapping]] = ..., expected_policy_id: _Optional[str] = ...) -> None: ...

class ForwardBackwardRequest(_message.Message):
    __slots__ = ("model_id", "seq_id", "forward_backward_input", "upload_id", "expected_policy_id")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    FORWARD_BACKWARD_INPUT_FIELD_NUMBER: _ClassVar[int]
    UPLOAD_ID_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    forward_backward_input: ForwardBackwardInput
    upload_id: str
    expected_policy_id: str
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ..., forward_backward_input: _Optional[_Union[ForwardBackwardInput, _Mapping]] = ..., upload_id: _Optional[str] = ..., expected_policy_id: _Optional[str] = ...) -> None: ...

class CreateUploadRequest(_message.Message):
    __slots__ = ("model_id", "total_size", "chunk_count")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    TOTAL_SIZE_FIELD_NUMBER: _ClassVar[int]
    CHUNK_COUNT_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    total_size: int
    chunk_count: int
    def __init__(self, model_id: _Optional[str] = ..., total_size: _Optional[int] = ..., chunk_count: _Optional[int] = ...) -> None: ...

class CreateUploadResponse(_message.Message):
    __slots__ = ("upload_id", "max_parallelism")
    UPLOAD_ID_FIELD_NUMBER: _ClassVar[int]
    MAX_PARALLELISM_FIELD_NUMBER: _ClassVar[int]
    upload_id: str
    max_parallelism: int
    def __init__(self, upload_id: _Optional[str] = ..., max_parallelism: _Optional[int] = ...) -> None: ...

class UploadChunkRequest(_message.Message):
    __slots__ = ("upload_id", "chunk_index", "data")
    UPLOAD_ID_FIELD_NUMBER: _ClassVar[int]
    CHUNK_INDEX_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    upload_id: str
    chunk_index: int
    data: bytes
    def __init__(self, upload_id: _Optional[str] = ..., chunk_index: _Optional[int] = ..., data: _Optional[bytes] = ...) -> None: ...

class UploadChunkResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class OptimStepRequest(_message.Message):
    __slots__ = ("model_id", "seq_id", "adam_params", "expected_policy_id", "idempotency_key")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    ADAM_PARAMS_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    adam_params: AdamParams
    expected_policy_id: str
    idempotency_key: str
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ..., adam_params: _Optional[_Union[AdamParams, _Mapping]] = ..., expected_policy_id: _Optional[str] = ..., idempotency_key: _Optional[str] = ...) -> None: ...

class LoadWeightsRequest(_message.Message):
    __slots__ = ("model_id", "seq_id", "path", "optimizer", "drop_untrainable_modules")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    OPTIMIZER_FIELD_NUMBER: _ClassVar[int]
    DROP_UNTRAINABLE_MODULES_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    path: str
    optimizer: bool
    drop_untrainable_modules: bool
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ..., path: _Optional[str] = ..., optimizer: bool = ..., drop_untrainable_modules: bool = ...) -> None: ...

class SaveWeightsRequest(_message.Message):
    __slots__ = ("model_id", "seq_id", "path", "mode", "ttl_seconds", "immutable", "expected_policy_id", "durable")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    SEQ_ID_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    IMMUTABLE_FIELD_NUMBER: _ClassVar[int]
    EXPECTED_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    DURABLE_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    seq_id: int
    path: str
    mode: str
    ttl_seconds: int
    immutable: bool
    expected_policy_id: str
    durable: bool
    def __init__(self, model_id: _Optional[str] = ..., seq_id: _Optional[int] = ..., path: _Optional[str] = ..., mode: _Optional[str] = ..., ttl_seconds: _Optional[int] = ..., immutable: bool = ..., expected_policy_id: _Optional[str] = ..., durable: bool = ...) -> None: ...

class RetrieveFutureRequest(_message.Message):
    __slots__ = ("request_id", "model_id")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    model_id: str
    def __init__(self, request_id: _Optional[str] = ..., model_id: _Optional[str] = ...) -> None: ...

class RetrieveFutureResponse(_message.Message):
    __slots__ = ("try_again", "failed", "create_model", "forward_backward", "optim_step", "load_weights", "save_weights", "unload_model", "inference", "chat_complete")
    TRY_AGAIN_FIELD_NUMBER: _ClassVar[int]
    FAILED_FIELD_NUMBER: _ClassVar[int]
    CREATE_MODEL_FIELD_NUMBER: _ClassVar[int]
    FORWARD_BACKWARD_FIELD_NUMBER: _ClassVar[int]
    OPTIM_STEP_FIELD_NUMBER: _ClassVar[int]
    LOAD_WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    SAVE_WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    UNLOAD_MODEL_FIELD_NUMBER: _ClassVar[int]
    INFERENCE_FIELD_NUMBER: _ClassVar[int]
    CHAT_COMPLETE_FIELD_NUMBER: _ClassVar[int]
    try_again: TryAgainResponse
    failed: RequestFailedResponse
    create_model: CreateModelResponse
    forward_backward: ForwardBackwardOutput
    optim_step: OptimStepResponse
    load_weights: LoadWeightsResponse
    save_weights: SaveWeightsResponse
    unload_model: UnloadModelResponse
    inference: InferenceResponse
    chat_complete: ChatCompleteResponse
    def __init__(self, try_again: _Optional[_Union[TryAgainResponse, _Mapping]] = ..., failed: _Optional[_Union[RequestFailedResponse, _Mapping]] = ..., create_model: _Optional[_Union[CreateModelResponse, _Mapping]] = ..., forward_backward: _Optional[_Union[ForwardBackwardOutput, _Mapping]] = ..., optim_step: _Optional[_Union[OptimStepResponse, _Mapping]] = ..., load_weights: _Optional[_Union[LoadWeightsResponse, _Mapping]] = ..., save_weights: _Optional[_Union[SaveWeightsResponse, _Mapping]] = ..., unload_model: _Optional[_Union[UnloadModelResponse, _Mapping]] = ..., inference: _Optional[_Union[InferenceResponse, _Mapping]] = ..., chat_complete: _Optional[_Union[ChatCompleteResponse, _Mapping]] = ...) -> None: ...

class TryAgainResponse(_message.Message):
    __slots__ = ("request_id", "queue_state")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    QUEUE_STATE_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    queue_state: str
    def __init__(self, request_id: _Optional[str] = ..., queue_state: _Optional[str] = ...) -> None: ...

class RequestFailedResponse(_message.Message):
    __slots__ = ("error_category", "message", "details")
    ERROR_CATEGORY_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    DETAILS_FIELD_NUMBER: _ClassVar[int]
    error_category: str
    message: str
    details: _struct_pb2.Struct
    def __init__(self, error_category: _Optional[str] = ..., message: _Optional[str] = ..., details: _Optional[_Union[_struct_pb2.Struct, _Mapping]] = ...) -> None: ...

class CreateModelResponse(_message.Message):
    __slots__ = ("type", "model_id", "training_run_id")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    type: str
    model_id: str
    training_run_id: str
    def __init__(self, type: _Optional[str] = ..., model_id: _Optional[str] = ..., training_run_id: _Optional[str] = ...) -> None: ...

class Usage(_message.Message):
    __slots__ = ("prompt_tokens", "completion_tokens", "total_tokens", "training_tokens")
    PROMPT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    COMPLETION_TOKENS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_TOKENS_FIELD_NUMBER: _ClassVar[int]
    TRAINING_TOKENS_FIELD_NUMBER: _ClassVar[int]
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    training_tokens: int
    def __init__(self, prompt_tokens: _Optional[int] = ..., completion_tokens: _Optional[int] = ..., total_tokens: _Optional[int] = ..., training_tokens: _Optional[int] = ...) -> None: ...

class ForwardBackwardOutput(_message.Message):
    __slots__ = ("type", "loss_fn_output_type", "loss_fn_outputs", "metrics", "usage")
    class LossFnOutputsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: TensorData
        def __init__(self, key: _Optional[str] = ..., value: _Optional[_Union[TensorData, _Mapping]] = ...) -> None: ...
    class MetricsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: float
        def __init__(self, key: _Optional[str] = ..., value: _Optional[float] = ...) -> None: ...
    TYPE_FIELD_NUMBER: _ClassVar[int]
    LOSS_FN_OUTPUT_TYPE_FIELD_NUMBER: _ClassVar[int]
    LOSS_FN_OUTPUTS_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    type: str
    loss_fn_output_type: str
    loss_fn_outputs: _containers.MessageMap[str, TensorData]
    metrics: _containers.ScalarMap[str, float]
    usage: Usage
    def __init__(self, type: _Optional[str] = ..., loss_fn_output_type: _Optional[str] = ..., loss_fn_outputs: _Optional[_Mapping[str, TensorData]] = ..., metrics: _Optional[_Mapping[str, float]] = ..., usage: _Optional[_Union[Usage, _Mapping]] = ...) -> None: ...

class OptimStepResponse(_message.Message):
    __slots__ = ("type", "metrics", "policy_version")
    class MetricsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: float
        def __init__(self, key: _Optional[str] = ..., value: _Optional[float] = ...) -> None: ...
    TYPE_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    type: str
    metrics: _containers.ScalarMap[str, float]
    policy_version: PolicyVersion
    def __init__(self, type: _Optional[str] = ..., metrics: _Optional[_Mapping[str, float]] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ...) -> None: ...

class LoadWeightsResponse(_message.Message):
    __slots__ = ("type", "path", "policy_version", "import_report")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    IMPORT_REPORT_FIELD_NUMBER: _ClassVar[int]
    type: str
    path: str
    policy_version: PolicyVersion
    import_report: LoadWeightsImportReport
    def __init__(self, type: _Optional[str] = ..., path: _Optional[str] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ..., import_report: _Optional[_Union[LoadWeightsImportReport, _Mapping]] = ...) -> None: ...

class LoadWeightsImportReport(_message.Message):
    __slots__ = ("covered_modules", "newly_trained_modules", "dropped_modules")
    COVERED_MODULES_FIELD_NUMBER: _ClassVar[int]
    NEWLY_TRAINED_MODULES_FIELD_NUMBER: _ClassVar[int]
    DROPPED_MODULES_FIELD_NUMBER: _ClassVar[int]
    covered_modules: int
    newly_trained_modules: int
    dropped_modules: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, covered_modules: _Optional[int] = ..., newly_trained_modules: _Optional[int] = ..., dropped_modules: _Optional[_Iterable[str]] = ...) -> None: ...

class ImportFileManifest(_message.Message):
    __slots__ = ("size_bytes", "crc32c", "sha256")
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    CRC32C_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    size_bytes: int
    crc32c: int
    sha256: str
    def __init__(self, size_bytes: _Optional[int] = ..., crc32c: _Optional[int] = ..., sha256: _Optional[str] = ...) -> None: ...

class SignedUpload(_message.Message):
    __slots__ = ("url", "headers")
    class HeadersEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    URL_FIELD_NUMBER: _ClassVar[int]
    HEADERS_FIELD_NUMBER: _ClassVar[int]
    url: str
    headers: _containers.ScalarMap[str, str]
    def __init__(self, url: _Optional[str] = ..., headers: _Optional[_Mapping[str, str]] = ...) -> None: ...

class CreateCheckpointImportRequest(_message.Message):
    __slots__ = ("model_id", "name", "config", "weights", "ttl_seconds", "idempotency_key")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    CONFIG_FIELD_NUMBER: _ClassVar[int]
    WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    name: str
    config: ImportFileManifest
    weights: ImportFileManifest
    ttl_seconds: int
    idempotency_key: str
    def __init__(self, model_id: _Optional[str] = ..., name: _Optional[str] = ..., config: _Optional[_Union[ImportFileManifest, _Mapping]] = ..., weights: _Optional[_Union[ImportFileManifest, _Mapping]] = ..., ttl_seconds: _Optional[int] = ..., idempotency_key: _Optional[str] = ...) -> None: ...

class CreateCheckpointImportResponse(_message.Message):
    __slots__ = ("import_id", "config_upload", "weights_upload", "expires_at")
    IMPORT_ID_FIELD_NUMBER: _ClassVar[int]
    CONFIG_UPLOAD_FIELD_NUMBER: _ClassVar[int]
    WEIGHTS_UPLOAD_FIELD_NUMBER: _ClassVar[int]
    EXPIRES_AT_FIELD_NUMBER: _ClassVar[int]
    import_id: str
    config_upload: SignedUpload
    weights_upload: SignedUpload
    expires_at: _timestamp_pb2.Timestamp
    def __init__(self, import_id: _Optional[str] = ..., config_upload: _Optional[_Union[SignedUpload, _Mapping]] = ..., weights_upload: _Optional[_Union[SignedUpload, _Mapping]] = ..., expires_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...

class CommitCheckpointImportRequest(_message.Message):
    __slots__ = ("import_id",)
    IMPORT_ID_FIELD_NUMBER: _ClassVar[int]
    import_id: str
    def __init__(self, import_id: _Optional[str] = ...) -> None: ...

class ImportSummary(_message.Message):
    __slots__ = ("rank", "alpha", "tensor_count", "size_bytes")
    RANK_FIELD_NUMBER: _ClassVar[int]
    ALPHA_FIELD_NUMBER: _ClassVar[int]
    TENSOR_COUNT_FIELD_NUMBER: _ClassVar[int]
    SIZE_BYTES_FIELD_NUMBER: _ClassVar[int]
    rank: int
    alpha: float
    tensor_count: int
    size_bytes: int
    def __init__(self, rank: _Optional[int] = ..., alpha: _Optional[float] = ..., tensor_count: _Optional[int] = ..., size_bytes: _Optional[int] = ...) -> None: ...

class CommitCheckpointImportResponse(_message.Message):
    __slots__ = ("checkpoint", "summary")
    CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    SUMMARY_FIELD_NUMBER: _ClassVar[int]
    checkpoint: Checkpoint
    summary: ImportSummary
    def __init__(self, checkpoint: _Optional[_Union[Checkpoint, _Mapping]] = ..., summary: _Optional[_Union[ImportSummary, _Mapping]] = ...) -> None: ...

class AbortCheckpointImportRequest(_message.Message):
    __slots__ = ("import_id",)
    IMPORT_ID_FIELD_NUMBER: _ClassVar[int]
    import_id: str
    def __init__(self, import_id: _Optional[str] = ...) -> None: ...

class AbortCheckpointImportResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SaveWeightsResponse(_message.Message):
    __slots__ = ("type", "path", "policy_version")
    TYPE_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    type: str
    path: str
    policy_version: PolicyVersion
    def __init__(self, type: _Optional[str] = ..., path: _Optional[str] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ...) -> None: ...

class UnloadModelResponse(_message.Message):
    __slots__ = ("type",)
    TYPE_FIELD_NUMBER: _ClassVar[int]
    type: str
    def __init__(self, type: _Optional[str] = ...) -> None: ...

class UploadImageRequest(_message.Message):
    __slots__ = ("idempotency_key", "data", "session_id", "unscoped")
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    UNSCOPED_FIELD_NUMBER: _ClassVar[int]
    idempotency_key: str
    data: bytes
    session_id: str
    unscoped: bool
    def __init__(self, idempotency_key: _Optional[str] = ..., data: _Optional[bytes] = ..., session_id: _Optional[str] = ..., unscoped: bool = ...) -> None: ...

class ImageHandle(_message.Message):
    __slots__ = ("id", "sha256", "byte_count", "width", "height", "session_id")
    ID_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    BYTE_COUNT_FIELD_NUMBER: _ClassVar[int]
    WIDTH_FIELD_NUMBER: _ClassVar[int]
    HEIGHT_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    id: str
    sha256: str
    byte_count: int
    width: int
    height: int
    session_id: str
    def __init__(self, id: _Optional[str] = ..., sha256: _Optional[str] = ..., byte_count: _Optional[int] = ..., width: _Optional[int] = ..., height: _Optional[int] = ..., session_id: _Optional[str] = ...) -> None: ...

class ReleaseImageRequest(_message.Message):
    __slots__ = ("image_handle", "idempotency_key", "session_id", "close_session")
    IMAGE_HANDLE_FIELD_NUMBER: _ClassVar[int]
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    CLOSE_SESSION_FIELD_NUMBER: _ClassVar[int]
    image_handle: str
    idempotency_key: str
    session_id: str
    close_session: bool
    def __init__(self, image_handle: _Optional[str] = ..., idempotency_key: _Optional[str] = ..., session_id: _Optional[str] = ..., close_session: bool = ...) -> None: ...

class ReleaseImageResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ImageInput(_message.Message):
    __slots__ = ("data", "image_handle")
    DATA_FIELD_NUMBER: _ClassVar[int]
    IMAGE_HANDLE_FIELD_NUMBER: _ClassVar[int]
    data: bytes
    image_handle: str
    def __init__(self, data: _Optional[bytes] = ..., image_handle: _Optional[str] = ...) -> None: ...

class InferencePrompt(_message.Message):
    __slots__ = ("prompt", "max_tokens", "temperature", "top_p", "top_k", "stop", "seed", "logprobs", "return_prompt_logprobs", "images", "return_expert_routing", "input_ids", "image_inputs", "resolved_image_handles", "return_prompt_token_ids", "kv_cache_namespace", "kv_cache_policy", "top_logprobs_format", "return_sampling_log_mass", "routing_chunk", "routing_key")
    PROMPT_FIELD_NUMBER: _ClassVar[int]
    MAX_TOKENS_FIELD_NUMBER: _ClassVar[int]
    TEMPERATURE_FIELD_NUMBER: _ClassVar[int]
    TOP_P_FIELD_NUMBER: _ClassVar[int]
    TOP_K_FIELD_NUMBER: _ClassVar[int]
    STOP_FIELD_NUMBER: _ClassVar[int]
    SEED_FIELD_NUMBER: _ClassVar[int]
    LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    RETURN_PROMPT_LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    IMAGES_FIELD_NUMBER: _ClassVar[int]
    RETURN_EXPERT_ROUTING_FIELD_NUMBER: _ClassVar[int]
    INPUT_IDS_FIELD_NUMBER: _ClassVar[int]
    IMAGE_INPUTS_FIELD_NUMBER: _ClassVar[int]
    RESOLVED_IMAGE_HANDLES_FIELD_NUMBER: _ClassVar[int]
    RETURN_PROMPT_TOKEN_IDS_FIELD_NUMBER: _ClassVar[int]
    KV_CACHE_NAMESPACE_FIELD_NUMBER: _ClassVar[int]
    KV_CACHE_POLICY_FIELD_NUMBER: _ClassVar[int]
    TOP_LOGPROBS_FORMAT_FIELD_NUMBER: _ClassVar[int]
    RETURN_SAMPLING_LOG_MASS_FIELD_NUMBER: _ClassVar[int]
    ROUTING_CHUNK_FIELD_NUMBER: _ClassVar[int]
    ROUTING_KEY_FIELD_NUMBER: _ClassVar[int]
    prompt: str
    max_tokens: int
    temperature: float
    top_p: float
    top_k: int
    stop: _containers.RepeatedScalarFieldContainer[str]
    seed: int
    logprobs: int
    return_prompt_logprobs: bool
    images: _containers.RepeatedScalarFieldContainer[bytes]
    return_expert_routing: bool
    input_ids: _containers.RepeatedScalarFieldContainer[int]
    image_inputs: _containers.RepeatedCompositeFieldContainer[ImageInput]
    resolved_image_handles: _containers.RepeatedScalarFieldContainer[str]
    return_prompt_token_ids: bool
    kv_cache_namespace: str
    kv_cache_policy: KvCachePolicy
    top_logprobs_format: int
    return_sampling_log_mass: bool
    routing_chunk: RoutingChunk
    routing_key: str
    def __init__(self, prompt: _Optional[str] = ..., max_tokens: _Optional[int] = ..., temperature: _Optional[float] = ..., top_p: _Optional[float] = ..., top_k: _Optional[int] = ..., stop: _Optional[_Iterable[str]] = ..., seed: _Optional[int] = ..., logprobs: _Optional[int] = ..., return_prompt_logprobs: bool = ..., images: _Optional[_Iterable[bytes]] = ..., return_expert_routing: bool = ..., input_ids: _Optional[_Iterable[int]] = ..., image_inputs: _Optional[_Iterable[_Union[ImageInput, _Mapping]]] = ..., resolved_image_handles: _Optional[_Iterable[str]] = ..., return_prompt_token_ids: bool = ..., kv_cache_namespace: _Optional[str] = ..., kv_cache_policy: _Optional[_Union[KvCachePolicy, _Mapping]] = ..., top_logprobs_format: _Optional[int] = ..., return_sampling_log_mass: bool = ..., routing_chunk: _Optional[_Union[RoutingChunk, _Mapping]] = ..., routing_key: _Optional[str] = ...) -> None: ...

class RoutingChunk(_message.Message):
    __slots__ = ("start",)
    START_FIELD_NUMBER: _ClassVar[int]
    start: int
    def __init__(self, start: _Optional[int] = ...) -> None: ...

class SampleFromTrainingRequest(_message.Message):
    __slots__ = ("model_id", "prompts", "metrics_type")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    PROMPTS_FIELD_NUMBER: _ClassVar[int]
    METRICS_TYPE_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    prompts: _containers.RepeatedCompositeFieldContainer[InferencePrompt]
    metrics_type: str
    def __init__(self, model_id: _Optional[str] = ..., prompts: _Optional[_Iterable[_Union[InferencePrompt, _Mapping]]] = ..., metrics_type: _Optional[str] = ...) -> None: ...

class InferenceGenerateRequest(_message.Message):
    __slots__ = ("base_model", "prompts", "metrics_type")
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    PROMPTS_FIELD_NUMBER: _ClassVar[int]
    METRICS_TYPE_FIELD_NUMBER: _ClassVar[int]
    base_model: str
    prompts: _containers.RepeatedCompositeFieldContainer[InferencePrompt]
    metrics_type: str
    def __init__(self, base_model: _Optional[str] = ..., prompts: _Optional[_Iterable[_Union[InferencePrompt, _Mapping]]] = ..., metrics_type: _Optional[str] = ...) -> None: ...

class SampleFromCheckpointRequest(_message.Message):
    __slots__ = ("checkpoint_path", "base_model", "prompts", "metrics_type")
    CHECKPOINT_PATH_FIELD_NUMBER: _ClassVar[int]
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    PROMPTS_FIELD_NUMBER: _ClassVar[int]
    METRICS_TYPE_FIELD_NUMBER: _ClassVar[int]
    checkpoint_path: str
    base_model: str
    prompts: _containers.RepeatedCompositeFieldContainer[InferencePrompt]
    metrics_type: str
    def __init__(self, checkpoint_path: _Optional[str] = ..., base_model: _Optional[str] = ..., prompts: _Optional[_Iterable[_Union[InferencePrompt, _Mapping]]] = ..., metrics_type: _Optional[str] = ...) -> None: ...

class PolicySpan(_message.Message):
    __slots__ = ("end", "policy_version")
    END_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    end: int
    policy_version: PolicyVersion
    def __init__(self, end: _Optional[int] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ...) -> None: ...

class InferenceResult(_message.Message):
    __slots__ = ("text", "token_logprobs", "tokens", "prompt_token_logprobs", "token_ids", "prompt_token_ids", "top_logprobs", "prompt_top_logprobs", "expert_routing", "metrics", "policy_version", "retained_kv", "cached_prompt_tokens", "prompt_tokens", "kv_cache_policy_version", "policy_spans", "sampling_log_masses")
    class MetricsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: float
        def __init__(self, key: _Optional[str] = ..., value: _Optional[float] = ...) -> None: ...
    TEXT_FIELD_NUMBER: _ClassVar[int]
    TOKEN_LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    TOKENS_FIELD_NUMBER: _ClassVar[int]
    PROMPT_TOKEN_LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_IDS_FIELD_NUMBER: _ClassVar[int]
    PROMPT_TOKEN_IDS_FIELD_NUMBER: _ClassVar[int]
    TOP_LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    PROMPT_TOP_LOGPROBS_FIELD_NUMBER: _ClassVar[int]
    EXPERT_ROUTING_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    RETAINED_KV_FIELD_NUMBER: _ClassVar[int]
    CACHED_PROMPT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    PROMPT_TOKENS_FIELD_NUMBER: _ClassVar[int]
    KV_CACHE_POLICY_VERSION_FIELD_NUMBER: _ClassVar[int]
    POLICY_SPANS_FIELD_NUMBER: _ClassVar[int]
    SAMPLING_LOG_MASSES_FIELD_NUMBER: _ClassVar[int]
    text: str
    token_logprobs: _containers.RepeatedScalarFieldContainer[float]
    tokens: _containers.RepeatedScalarFieldContainer[str]
    prompt_token_logprobs: _containers.RepeatedScalarFieldContainer[float]
    token_ids: _containers.RepeatedScalarFieldContainer[int]
    prompt_token_ids: _containers.RepeatedScalarFieldContainer[int]
    top_logprobs: _top_logprobs_pb2.TopLogprobs
    prompt_top_logprobs: _top_logprobs_pb2.TopLogprobs
    expert_routing: ExpertRouting
    metrics: _containers.ScalarMap[str, float]
    policy_version: PolicyVersion
    retained_kv: bool
    cached_prompt_tokens: int
    prompt_tokens: int
    kv_cache_policy_version: PolicyVersion
    policy_spans: _containers.RepeatedCompositeFieldContainer[PolicySpan]
    sampling_log_masses: _containers.RepeatedScalarFieldContainer[float]
    def __init__(self, text: _Optional[str] = ..., token_logprobs: _Optional[_Iterable[float]] = ..., tokens: _Optional[_Iterable[str]] = ..., prompt_token_logprobs: _Optional[_Iterable[float]] = ..., token_ids: _Optional[_Iterable[int]] = ..., prompt_token_ids: _Optional[_Iterable[int]] = ..., top_logprobs: _Optional[_Union[_top_logprobs_pb2.TopLogprobs, _Mapping]] = ..., prompt_top_logprobs: _Optional[_Union[_top_logprobs_pb2.TopLogprobs, _Mapping]] = ..., expert_routing: _Optional[_Union[ExpertRouting, _Mapping]] = ..., metrics: _Optional[_Mapping[str, float]] = ..., policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ..., retained_kv: bool = ..., cached_prompt_tokens: _Optional[int] = ..., prompt_tokens: _Optional[int] = ..., kv_cache_policy_version: _Optional[_Union[PolicyVersion, _Mapping]] = ..., policy_spans: _Optional[_Iterable[_Union[PolicySpan, _Mapping]]] = ..., sampling_log_masses: _Optional[_Iterable[float]] = ...) -> None: ...

class ExpertRouting(_message.Message):
    __slots__ = ("num_tokens", "num_decoder_layers", "top_k", "layer_indices", "topk_ids", "topk_weights", "routing_handle", "chunk_start", "cached_rows")
    NUM_TOKENS_FIELD_NUMBER: _ClassVar[int]
    NUM_DECODER_LAYERS_FIELD_NUMBER: _ClassVar[int]
    TOP_K_FIELD_NUMBER: _ClassVar[int]
    LAYER_INDICES_FIELD_NUMBER: _ClassVar[int]
    TOPK_IDS_FIELD_NUMBER: _ClassVar[int]
    TOPK_WEIGHTS_FIELD_NUMBER: _ClassVar[int]
    ROUTING_HANDLE_FIELD_NUMBER: _ClassVar[int]
    CHUNK_START_FIELD_NUMBER: _ClassVar[int]
    CACHED_ROWS_FIELD_NUMBER: _ClassVar[int]
    num_tokens: int
    num_decoder_layers: int
    top_k: int
    layer_indices: _containers.RepeatedScalarFieldContainer[int]
    topk_ids: bytes
    topk_weights: bytes
    routing_handle: str
    chunk_start: int
    cached_rows: int
    def __init__(self, num_tokens: _Optional[int] = ..., num_decoder_layers: _Optional[int] = ..., top_k: _Optional[int] = ..., layer_indices: _Optional[_Iterable[int]] = ..., topk_ids: _Optional[bytes] = ..., topk_weights: _Optional[bytes] = ..., routing_handle: _Optional[str] = ..., chunk_start: _Optional[int] = ..., cached_rows: _Optional[int] = ...) -> None: ...

class InferenceResponse(_message.Message):
    __slots__ = ("results", "usage", "metrics")
    class MetricsEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: float
        def __init__(self, key: _Optional[str] = ..., value: _Optional[float] = ...) -> None: ...
    RESULTS_FIELD_NUMBER: _ClassVar[int]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    METRICS_FIELD_NUMBER: _ClassVar[int]
    results: _containers.RepeatedCompositeFieldContainer[InferenceResult]
    usage: Usage
    metrics: _containers.ScalarMap[str, float]
    def __init__(self, results: _Optional[_Iterable[_Union[InferenceResult, _Mapping]]] = ..., usage: _Optional[_Union[Usage, _Mapping]] = ..., metrics: _Optional[_Mapping[str, float]] = ...) -> None: ...

class ChatCompleteFromBaseRequest(_message.Message):
    __slots__ = ("base_model", "request_json")
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    REQUEST_JSON_FIELD_NUMBER: _ClassVar[int]
    base_model: str
    request_json: str
    def __init__(self, base_model: _Optional[str] = ..., request_json: _Optional[str] = ...) -> None: ...

class ChatCompleteFromCheckpointRequest(_message.Message):
    __slots__ = ("checkpoint_path", "base_model", "request_json")
    CHECKPOINT_PATH_FIELD_NUMBER: _ClassVar[int]
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    REQUEST_JSON_FIELD_NUMBER: _ClassVar[int]
    checkpoint_path: str
    base_model: str
    request_json: str
    def __init__(self, checkpoint_path: _Optional[str] = ..., base_model: _Optional[str] = ..., request_json: _Optional[str] = ...) -> None: ...

class ChatCompleteFromTrainingRequest(_message.Message):
    __slots__ = ("model_id", "request_json")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_JSON_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    request_json: str
    def __init__(self, model_id: _Optional[str] = ..., request_json: _Optional[str] = ...) -> None: ...

class ChatCompleteResponse(_message.Message):
    __slots__ = ("response_json", "status_code", "usage")
    RESPONSE_JSON_FIELD_NUMBER: _ClassVar[int]
    STATUS_CODE_FIELD_NUMBER: _ClassVar[int]
    USAGE_FIELD_NUMBER: _ClassVar[int]
    response_json: str
    status_code: int
    usage: Usage
    def __init__(self, response_json: _Optional[str] = ..., status_code: _Optional[int] = ..., usage: _Optional[_Union[Usage, _Mapping]] = ...) -> None: ...

class KvCachePolicy(_message.Message):
    __slots__ = ("max_staleness", "anchor_policy_id", "refill_on_limit", "previous_policy_id")
    MAX_STALENESS_FIELD_NUMBER: _ClassVar[int]
    ANCHOR_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    REFILL_ON_LIMIT_FIELD_NUMBER: _ClassVar[int]
    PREVIOUS_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    max_staleness: int
    anchor_policy_id: str
    refill_on_limit: bool
    previous_policy_id: str
    def __init__(self, max_staleness: _Optional[int] = ..., anchor_policy_id: _Optional[str] = ..., refill_on_limit: bool = ..., previous_policy_id: _Optional[str] = ...) -> None: ...

class SubmitSamplingBatchRequest(_message.Message):
    __slots__ = ("idempotency_key", "training", "base", "checkpoint", "pinned_policy_id", "retained_kv_groups", "kv_cache_policy", "policy_selection")
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    TRAINING_FIELD_NUMBER: _ClassVar[int]
    BASE_FIELD_NUMBER: _ClassVar[int]
    CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    PINNED_POLICY_ID_FIELD_NUMBER: _ClassVar[int]
    RETAINED_KV_GROUPS_FIELD_NUMBER: _ClassVar[int]
    KV_CACHE_POLICY_FIELD_NUMBER: _ClassVar[int]
    POLICY_SELECTION_FIELD_NUMBER: _ClassVar[int]
    idempotency_key: str
    training: SampleFromTrainingRequest
    base: InferenceGenerateRequest
    checkpoint: SampleFromCheckpointRequest
    pinned_policy_id: str
    retained_kv_groups: _containers.RepeatedScalarFieldContainer[str]
    kv_cache_policy: KvCachePolicy
    policy_selection: SamplingPolicySelection
    def __init__(self, idempotency_key: _Optional[str] = ..., training: _Optional[_Union[SampleFromTrainingRequest, _Mapping]] = ..., base: _Optional[_Union[InferenceGenerateRequest, _Mapping]] = ..., checkpoint: _Optional[_Union[SampleFromCheckpointRequest, _Mapping]] = ..., pinned_policy_id: _Optional[str] = ..., retained_kv_groups: _Optional[_Iterable[str]] = ..., kv_cache_policy: _Optional[_Union[KvCachePolicy, _Mapping]] = ..., policy_selection: _Optional[_Union[SamplingPolicySelection, str]] = ...) -> None: ...

class SubmitSamplingBatchResponse(_message.Message):
    __slots__ = ("request_ids",)
    REQUEST_IDS_FIELD_NUMBER: _ClassVar[int]
    request_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, request_ids: _Optional[_Iterable[str]] = ...) -> None: ...

class RetrieveSamplingResultsRequest(_message.Message):
    __slots__ = ("request_ids", "model_id")
    REQUEST_IDS_FIELD_NUMBER: _ClassVar[int]
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    request_ids: _containers.RepeatedScalarFieldContainer[str]
    model_id: str
    def __init__(self, request_ids: _Optional[_Iterable[str]] = ..., model_id: _Optional[str] = ...) -> None: ...

class SamplingResult(_message.Message):
    __slots__ = ("request_id", "pending", "inference", "failed", "error")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    PENDING_FIELD_NUMBER: _ClassVar[int]
    INFERENCE_FIELD_NUMBER: _ClassVar[int]
    FAILED_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    pending: bool
    inference: InferenceResponse
    failed: RequestFailedResponse
    error: SamplingRetrievalError
    def __init__(self, request_id: _Optional[str] = ..., pending: bool = ..., inference: _Optional[_Union[InferenceResponse, _Mapping]] = ..., failed: _Optional[_Union[RequestFailedResponse, _Mapping]] = ..., error: _Optional[_Union[SamplingRetrievalError, _Mapping]] = ...) -> None: ...

class SamplingRetrievalError(_message.Message):
    __slots__ = ("code", "message")
    CODE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    code: int
    message: str
    def __init__(self, code: _Optional[int] = ..., message: _Optional[str] = ...) -> None: ...

class SamplingSubscriptionRequest(_message.Message):
    __slots__ = ("open", "watch", "forget", "credit")
    OPEN_FIELD_NUMBER: _ClassVar[int]
    WATCH_FIELD_NUMBER: _ClassVar[int]
    FORGET_FIELD_NUMBER: _ClassVar[int]
    CREDIT_FIELD_NUMBER: _ClassVar[int]
    open: SamplingSubscriptionOpen
    watch: SamplingHandles
    forget: SamplingHandles
    credit: SamplingCredit
    def __init__(self, open: _Optional[_Union[SamplingSubscriptionOpen, _Mapping]] = ..., watch: _Optional[_Union[SamplingHandles, _Mapping]] = ..., forget: _Optional[_Union[SamplingHandles, _Mapping]] = ..., credit: _Optional[_Union[SamplingCredit, _Mapping]] = ...) -> None: ...

class SamplingSubscriptionOpen(_message.Message):
    __slots__ = ("model_id", "credit_bytes", "max_duration_seconds")
    MODEL_ID_FIELD_NUMBER: _ClassVar[int]
    CREDIT_BYTES_FIELD_NUMBER: _ClassVar[int]
    MAX_DURATION_SECONDS_FIELD_NUMBER: _ClassVar[int]
    model_id: str
    credit_bytes: int
    max_duration_seconds: int
    def __init__(self, model_id: _Optional[str] = ..., credit_bytes: _Optional[int] = ..., max_duration_seconds: _Optional[int] = ...) -> None: ...

class SamplingHandles(_message.Message):
    __slots__ = ("request_ids",)
    REQUEST_IDS_FIELD_NUMBER: _ClassVar[int]
    request_ids: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, request_ids: _Optional[_Iterable[str]] = ...) -> None: ...

class SamplingCredit(_message.Message):
    __slots__ = ("bytes", "delivered")
    BYTES_FIELD_NUMBER: _ClassVar[int]
    DELIVERED_FIELD_NUMBER: _ClassVar[int]
    bytes: int
    delivered: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, bytes: _Optional[int] = ..., delivered: _Optional[_Iterable[str]] = ...) -> None: ...

class SamplingSubscriptionResponse(_message.Message):
    __slots__ = ("result", "credit", "heartbeat", "start", "too_large", "queued_ms")
    RESULT_FIELD_NUMBER: _ClassVar[int]
    CREDIT_FIELD_NUMBER: _ClassVar[int]
    HEARTBEAT_FIELD_NUMBER: _ClassVar[int]
    START_FIELD_NUMBER: _ClassVar[int]
    TOO_LARGE_FIELD_NUMBER: _ClassVar[int]
    QUEUED_MS_FIELD_NUMBER: _ClassVar[int]
    result: SamplingResult
    credit: SamplingCreditReport
    heartbeat: SamplingSubscriptionHeartbeat
    start: SamplingResultStart
    too_large: SamplingResultStart
    queued_ms: int
    def __init__(self, result: _Optional[_Union[SamplingResult, _Mapping]] = ..., credit: _Optional[_Union[SamplingCreditReport, _Mapping]] = ..., heartbeat: _Optional[_Union[SamplingSubscriptionHeartbeat, _Mapping]] = ..., start: _Optional[_Union[SamplingResultStart, _Mapping]] = ..., too_large: _Optional[_Union[SamplingResultStart, _Mapping]] = ..., queued_ms: _Optional[int] = ...) -> None: ...

class SamplingCreditReport(_message.Message):
    __slots__ = ("released_bytes", "needed_bytes")
    RELEASED_BYTES_FIELD_NUMBER: _ClassVar[int]
    NEEDED_BYTES_FIELD_NUMBER: _ClassVar[int]
    released_bytes: int
    needed_bytes: int
    def __init__(self, released_bytes: _Optional[int] = ..., needed_bytes: _Optional[int] = ...) -> None: ...

class SamplingSubscriptionHeartbeat(_message.Message):
    __slots__ = ("watched", "staged")
    WATCHED_FIELD_NUMBER: _ClassVar[int]
    STAGED_FIELD_NUMBER: _ClassVar[int]
    watched: int
    staged: int
    def __init__(self, watched: _Optional[int] = ..., staged: _Optional[int] = ...) -> None: ...

class SamplingResultStart(_message.Message):
    __slots__ = ("request_id", "bytes")
    REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    BYTES_FIELD_NUMBER: _ClassVar[int]
    request_id: str
    bytes: int
    def __init__(self, request_id: _Optional[str] = ..., bytes: _Optional[int] = ...) -> None: ...

class PtqCalibrationData(_message.Message):
    __slots__ = ("sequences",)
    SEQUENCES_FIELD_NUMBER: _ClassVar[int]
    sequences: _containers.RepeatedCompositeFieldContainer[EncodedTextChunk]
    def __init__(self, sequences: _Optional[_Iterable[_Union[EncodedTextChunk, _Mapping]]] = ...) -> None: ...

class CreatePtqJobRequest(_message.Message):
    __slots__ = ("source_checkpoint", "mode", "name", "idempotency_key", "ttl_seconds", "durable", "calibration", "calibration_upload_id")
    SOURCE_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    IDEMPOTENCY_KEY_FIELD_NUMBER: _ClassVar[int]
    TTL_SECONDS_FIELD_NUMBER: _ClassVar[int]
    DURABLE_FIELD_NUMBER: _ClassVar[int]
    CALIBRATION_FIELD_NUMBER: _ClassVar[int]
    CALIBRATION_UPLOAD_ID_FIELD_NUMBER: _ClassVar[int]
    source_checkpoint: str
    mode: PtqMode
    name: str
    idempotency_key: str
    ttl_seconds: int
    durable: bool
    calibration: PtqCalibrationData
    calibration_upload_id: str
    def __init__(self, source_checkpoint: _Optional[str] = ..., mode: _Optional[_Union[PtqMode, str]] = ..., name: _Optional[str] = ..., idempotency_key: _Optional[str] = ..., ttl_seconds: _Optional[int] = ..., durable: bool = ..., calibration: _Optional[_Union[PtqCalibrationData, _Mapping]] = ..., calibration_upload_id: _Optional[str] = ...) -> None: ...

class GetPtqJobRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class ListPtqJobsRequest(_message.Message):
    __slots__ = ("training_run_id", "limit", "page_token")
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    training_run_id: str
    limit: int
    page_token: str
    def __init__(self, training_run_id: _Optional[str] = ..., limit: _Optional[int] = ..., page_token: _Optional[str] = ...) -> None: ...

class ListPtqJobsResponse(_message.Message):
    __slots__ = ("jobs", "next_page_token")
    JOBS_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    jobs: _containers.RepeatedCompositeFieldContainer[PtqJob]
    next_page_token: str
    def __init__(self, jobs: _Optional[_Iterable[_Union[PtqJob, _Mapping]]] = ..., next_page_token: _Optional[str] = ...) -> None: ...

class CancelPtqJobRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class PtqJob(_message.Message):
    __slots__ = ("job_id", "status", "mode", "base_model", "training_run_id", "source_checkpoint", "output_checkpoint", "calibration_tokens", "billed_tokens", "error_message", "created_at", "started_at", "completed_at")
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    BASE_MODEL_FIELD_NUMBER: _ClassVar[int]
    TRAINING_RUN_ID_FIELD_NUMBER: _ClassVar[int]
    SOURCE_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    OUTPUT_CHECKPOINT_FIELD_NUMBER: _ClassVar[int]
    CALIBRATION_TOKENS_FIELD_NUMBER: _ClassVar[int]
    BILLED_TOKENS_FIELD_NUMBER: _ClassVar[int]
    ERROR_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    COMPLETED_AT_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    status: PtqJobStatus
    mode: PtqMode
    base_model: str
    training_run_id: str
    source_checkpoint: str
    output_checkpoint: Checkpoint
    calibration_tokens: int
    billed_tokens: int
    error_message: str
    created_at: _timestamp_pb2.Timestamp
    started_at: _timestamp_pb2.Timestamp
    completed_at: _timestamp_pb2.Timestamp
    def __init__(self, job_id: _Optional[str] = ..., status: _Optional[_Union[PtqJobStatus, str]] = ..., mode: _Optional[_Union[PtqMode, str]] = ..., base_model: _Optional[str] = ..., training_run_id: _Optional[str] = ..., source_checkpoint: _Optional[str] = ..., output_checkpoint: _Optional[_Union[Checkpoint, _Mapping]] = ..., calibration_tokens: _Optional[int] = ..., billed_tokens: _Optional[int] = ..., error_message: _Optional[str] = ..., created_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., started_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., completed_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ...) -> None: ...
