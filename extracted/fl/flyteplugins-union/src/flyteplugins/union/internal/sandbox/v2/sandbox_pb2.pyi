from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ScriptType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    SCRIPT_TYPE_UNSPECIFIED: _ClassVar[ScriptType]
    SCRIPT_TYPE_PYTHON: _ClassVar[ScriptType]
    SCRIPT_TYPE_SHELL: _ClassVar[ScriptType]

class NetworkMode(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    NETWORK_MODE_UNSPECIFIED: _ClassVar[NetworkMode]
    NETWORK_MODE_BLOCKED: _ClassVar[NetworkMode]
    NETWORK_MODE_OPEN: _ClassVar[NetworkMode]
    NETWORK_MODE_ALLOWLIST: _ClassVar[NetworkMode]

class FileType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    FILE_TYPE_UNSPECIFIED: _ClassVar[FileType]
    FILE_TYPE_FILE: _ClassVar[FileType]
    FILE_TYPE_DIRECTORY: _ClassVar[FileType]
    FILE_TYPE_SYMLINK: _ClassVar[FileType]
    FILE_TYPE_OTHER: _ClassVar[FileType]
SCRIPT_TYPE_UNSPECIFIED: ScriptType
SCRIPT_TYPE_PYTHON: ScriptType
SCRIPT_TYPE_SHELL: ScriptType
NETWORK_MODE_UNSPECIFIED: NetworkMode
NETWORK_MODE_BLOCKED: NetworkMode
NETWORK_MODE_OPEN: NetworkMode
NETWORK_MODE_ALLOWLIST: NetworkMode
FILE_TYPE_UNSPECIFIED: FileType
FILE_TYPE_FILE: FileType
FILE_TYPE_DIRECTORY: FileType
FILE_TYPE_SYMLINK: FileType
FILE_TYPE_OTHER: FileType

class Resources(_message.Message):
    __slots__ = ("cpu_milli", "memory_bytes", "gpu", "ephemeral_storage_bytes")
    CPU_MILLI_FIELD_NUMBER: _ClassVar[int]
    MEMORY_BYTES_FIELD_NUMBER: _ClassVar[int]
    GPU_FIELD_NUMBER: _ClassVar[int]
    EPHEMERAL_STORAGE_BYTES_FIELD_NUMBER: _ClassVar[int]
    cpu_milli: int
    memory_bytes: int
    gpu: int
    ephemeral_storage_bytes: int
    def __init__(self, cpu_milli: _Optional[int] = ..., memory_bytes: _Optional[int] = ..., gpu: _Optional[int] = ..., ephemeral_storage_bytes: _Optional[int] = ...) -> None: ...

class ExecuteRequest(_message.Message):
    __slots__ = ("input", "env", "client_id", "parent_request_id", "script_type", "working_dir", "stream_stdout", "stream_stderr", "resources", "network_mode", "network_allowlist", "timeout_s", "network_denylist", "execution_id", "stdout_offset", "stderr_offset", "stdin", "tty", "attach_only", "skip_dropped")
    class EnvEntry(_message.Message):
        __slots__ = ("key", "value")
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    INPUT_FIELD_NUMBER: _ClassVar[int]
    ENV_FIELD_NUMBER: _ClassVar[int]
    CLIENT_ID_FIELD_NUMBER: _ClassVar[int]
    PARENT_REQUEST_ID_FIELD_NUMBER: _ClassVar[int]
    SCRIPT_TYPE_FIELD_NUMBER: _ClassVar[int]
    WORKING_DIR_FIELD_NUMBER: _ClassVar[int]
    STREAM_STDOUT_FIELD_NUMBER: _ClassVar[int]
    STREAM_STDERR_FIELD_NUMBER: _ClassVar[int]
    RESOURCES_FIELD_NUMBER: _ClassVar[int]
    NETWORK_MODE_FIELD_NUMBER: _ClassVar[int]
    NETWORK_ALLOWLIST_FIELD_NUMBER: _ClassVar[int]
    TIMEOUT_S_FIELD_NUMBER: _ClassVar[int]
    NETWORK_DENYLIST_FIELD_NUMBER: _ClassVar[int]
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    STDOUT_OFFSET_FIELD_NUMBER: _ClassVar[int]
    STDERR_OFFSET_FIELD_NUMBER: _ClassVar[int]
    STDIN_FIELD_NUMBER: _ClassVar[int]
    TTY_FIELD_NUMBER: _ClassVar[int]
    ATTACH_ONLY_FIELD_NUMBER: _ClassVar[int]
    SKIP_DROPPED_FIELD_NUMBER: _ClassVar[int]
    input: bytes
    env: _containers.ScalarMap[str, str]
    client_id: str
    parent_request_id: str
    script_type: ScriptType
    working_dir: str
    stream_stdout: bool
    stream_stderr: bool
    resources: Resources
    network_mode: NetworkMode
    network_allowlist: _containers.RepeatedScalarFieldContainer[str]
    timeout_s: float
    network_denylist: _containers.RepeatedScalarFieldContainer[str]
    execution_id: str
    stdout_offset: int
    stderr_offset: int
    stdin: bool
    tty: Tty
    attach_only: bool
    skip_dropped: bool
    def __init__(self, input: _Optional[bytes] = ..., env: _Optional[_Mapping[str, str]] = ..., client_id: _Optional[str] = ..., parent_request_id: _Optional[str] = ..., script_type: _Optional[_Union[ScriptType, str]] = ..., working_dir: _Optional[str] = ..., stream_stdout: bool = ..., stream_stderr: bool = ..., resources: _Optional[_Union[Resources, _Mapping]] = ..., network_mode: _Optional[_Union[NetworkMode, str]] = ..., network_allowlist: _Optional[_Iterable[str]] = ..., timeout_s: _Optional[float] = ..., network_denylist: _Optional[_Iterable[str]] = ..., execution_id: _Optional[str] = ..., stdout_offset: _Optional[int] = ..., stderr_offset: _Optional[int] = ..., stdin: bool = ..., tty: _Optional[_Union[Tty, _Mapping]] = ..., attach_only: bool = ..., skip_dropped: bool = ...) -> None: ...

class Tty(_message.Message):
    __slots__ = ("rows", "cols", "term")
    ROWS_FIELD_NUMBER: _ClassVar[int]
    COLS_FIELD_NUMBER: _ClassVar[int]
    TERM_FIELD_NUMBER: _ClassVar[int]
    rows: int
    cols: int
    term: str
    def __init__(self, rows: _Optional[int] = ..., cols: _Optional[int] = ..., term: _Optional[str] = ...) -> None: ...

class WriteStdinRequest(_message.Message):
    __slots__ = ("execution_id", "offset", "data", "eof")
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    EOF_FIELD_NUMBER: _ClassVar[int]
    execution_id: str
    offset: int
    data: bytes
    eof: bool
    def __init__(self, execution_id: _Optional[str] = ..., offset: _Optional[int] = ..., data: _Optional[bytes] = ..., eof: bool = ...) -> None: ...

class WriteStdinResponse(_message.Message):
    __slots__ = ("offset",)
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    offset: int
    def __init__(self, offset: _Optional[int] = ...) -> None: ...

class ResizeTtyRequest(_message.Message):
    __slots__ = ("execution_id", "rows", "cols")
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    ROWS_FIELD_NUMBER: _ClassVar[int]
    COLS_FIELD_NUMBER: _ClassVar[int]
    execution_id: str
    rows: int
    cols: int
    def __init__(self, execution_id: _Optional[str] = ..., rows: _Optional[int] = ..., cols: _Optional[int] = ...) -> None: ...

class ResizeTtyResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SignalExecutionRequest(_message.Message):
    __slots__ = ("execution_id", "signal")
    EXECUTION_ID_FIELD_NUMBER: _ClassVar[int]
    SIGNAL_FIELD_NUMBER: _ClassVar[int]
    execution_id: str
    signal: int
    def __init__(self, execution_id: _Optional[str] = ..., signal: _Optional[int] = ...) -> None: ...

class SignalExecutionResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SessionInfo(_message.Message):
    __slots__ = ("version", "backend", "resources", "attachable", "stdout_offset", "stderr_offset", "stdin_offset", "stdin", "tty", "protocol")
    VERSION_FIELD_NUMBER: _ClassVar[int]
    BACKEND_FIELD_NUMBER: _ClassVar[int]
    RESOURCES_FIELD_NUMBER: _ClassVar[int]
    ATTACHABLE_FIELD_NUMBER: _ClassVar[int]
    STDOUT_OFFSET_FIELD_NUMBER: _ClassVar[int]
    STDERR_OFFSET_FIELD_NUMBER: _ClassVar[int]
    STDIN_OFFSET_FIELD_NUMBER: _ClassVar[int]
    STDIN_FIELD_NUMBER: _ClassVar[int]
    TTY_FIELD_NUMBER: _ClassVar[int]
    PROTOCOL_FIELD_NUMBER: _ClassVar[int]
    version: str
    backend: str
    resources: Resources
    attachable: bool
    stdout_offset: int
    stderr_offset: int
    stdin_offset: int
    stdin: bool
    tty: bool
    protocol: int
    def __init__(self, version: _Optional[str] = ..., backend: _Optional[str] = ..., resources: _Optional[_Union[Resources, _Mapping]] = ..., attachable: bool = ..., stdout_offset: _Optional[int] = ..., stderr_offset: _Optional[int] = ..., stdin_offset: _Optional[int] = ..., stdin: bool = ..., tty: bool = ..., protocol: _Optional[int] = ...) -> None: ...

class Termination(_message.Message):
    __slots__ = ("exit_code", "reason", "runtime_ms")
    EXIT_CODE_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    RUNTIME_MS_FIELD_NUMBER: _ClassVar[int]
    exit_code: int
    reason: str
    runtime_ms: int
    def __init__(self, exit_code: _Optional[int] = ..., reason: _Optional[str] = ..., runtime_ms: _Optional[int] = ...) -> None: ...

class ExecuteResponse(_message.Message):
    __slots__ = ("session_info", "stdout", "stderr", "termination")
    SESSION_INFO_FIELD_NUMBER: _ClassVar[int]
    STDOUT_FIELD_NUMBER: _ClassVar[int]
    STDERR_FIELD_NUMBER: _ClassVar[int]
    TERMINATION_FIELD_NUMBER: _ClassVar[int]
    session_info: SessionInfo
    stdout: bytes
    stderr: bytes
    termination: Termination
    def __init__(self, session_info: _Optional[_Union[SessionInfo, _Mapping]] = ..., stdout: _Optional[bytes] = ..., stderr: _Optional[bytes] = ..., termination: _Optional[_Union[Termination, _Mapping]] = ...) -> None: ...

class FetchFileRequest(_message.Message):
    __slots__ = ("uri", "target_path", "mode", "overwrite")
    URI_FIELD_NUMBER: _ClassVar[int]
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    OVERWRITE_FIELD_NUMBER: _ClassVar[int]
    uri: str
    target_path: str
    mode: int
    overwrite: bool
    def __init__(self, uri: _Optional[str] = ..., target_path: _Optional[str] = ..., mode: _Optional[int] = ..., overwrite: bool = ...) -> None: ...

class FetchFileResponse(_message.Message):
    __slots__ = ("target_path", "bytes_written", "sha256")
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    BYTES_WRITTEN_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    target_path: str
    bytes_written: int
    sha256: str
    def __init__(self, target_path: _Optional[str] = ..., bytes_written: _Optional[int] = ..., sha256: _Optional[str] = ...) -> None: ...

class FetchDirRequest(_message.Message):
    __slots__ = ("uri", "target_path")
    URI_FIELD_NUMBER: _ClassVar[int]
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    uri: str
    target_path: str
    def __init__(self, uri: _Optional[str] = ..., target_path: _Optional[str] = ...) -> None: ...

class FetchDirResponse(_message.Message):
    __slots__ = ("target_path", "file_count", "bytes_written")
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    FILE_COUNT_FIELD_NUMBER: _ClassVar[int]
    BYTES_WRITTEN_FIELD_NUMBER: _ClassVar[int]
    target_path: str
    file_count: int
    bytes_written: int
    def __init__(self, target_path: _Optional[str] = ..., file_count: _Optional[int] = ..., bytes_written: _Optional[int] = ...) -> None: ...

class PutBytesRequest(_message.Message):
    __slots__ = ("target_path", "data", "mode", "overwrite")
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    OVERWRITE_FIELD_NUMBER: _ClassVar[int]
    target_path: str
    data: bytes
    mode: int
    overwrite: bool
    def __init__(self, target_path: _Optional[str] = ..., data: _Optional[bytes] = ..., mode: _Optional[int] = ..., overwrite: bool = ...) -> None: ...

class PutBytesResponse(_message.Message):
    __slots__ = ("target_path", "bytes_written", "sha256")
    TARGET_PATH_FIELD_NUMBER: _ClassVar[int]
    BYTES_WRITTEN_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    target_path: str
    bytes_written: int
    sha256: str
    def __init__(self, target_path: _Optional[str] = ..., bytes_written: _Optional[int] = ..., sha256: _Optional[str] = ...) -> None: ...

class GetBytesRequest(_message.Message):
    __slots__ = ("source_path", "max_bytes")
    SOURCE_PATH_FIELD_NUMBER: _ClassVar[int]
    MAX_BYTES_FIELD_NUMBER: _ClassVar[int]
    source_path: str
    max_bytes: int
    def __init__(self, source_path: _Optional[str] = ..., max_bytes: _Optional[int] = ...) -> None: ...

class GetBytesResponse(_message.Message):
    __slots__ = ("source_path", "data", "bytes_read", "sha256")
    SOURCE_PATH_FIELD_NUMBER: _ClassVar[int]
    DATA_FIELD_NUMBER: _ClassVar[int]
    BYTES_READ_FIELD_NUMBER: _ClassVar[int]
    SHA256_FIELD_NUMBER: _ClassVar[int]
    source_path: str
    data: bytes
    bytes_read: int
    sha256: str
    def __init__(self, source_path: _Optional[str] = ..., data: _Optional[bytes] = ..., bytes_read: _Optional[int] = ..., sha256: _Optional[str] = ...) -> None: ...

class HealthRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class HealthResponse(_message.Message):
    __slots__ = ("version", "backend", "resource_ceiling")
    VERSION_FIELD_NUMBER: _ClassVar[int]
    BACKEND_FIELD_NUMBER: _ClassVar[int]
    RESOURCE_CEILING_FIELD_NUMBER: _ClassVar[int]
    version: str
    backend: str
    resource_ceiling: Resources
    def __init__(self, version: _Optional[str] = ..., backend: _Optional[str] = ..., resource_ceiling: _Optional[_Union[Resources, _Mapping]] = ...) -> None: ...

class CloseSessionRequest(_message.Message):
    __slots__ = ("grace_s",)
    GRACE_S_FIELD_NUMBER: _ClassVar[int]
    grace_s: float
    def __init__(self, grace_s: _Optional[float] = ...) -> None: ...

class CloseSessionResponse(_message.Message):
    __slots__ = ("terminated", "killed")
    TERMINATED_FIELD_NUMBER: _ClassVar[int]
    KILLED_FIELD_NUMBER: _ClassVar[int]
    terminated: int
    killed: int
    def __init__(self, terminated: _Optional[int] = ..., killed: _Optional[int] = ...) -> None: ...

class FreezeUpperRequest(_message.Message):
    __slots__ = ("limit_s",)
    LIMIT_S_FIELD_NUMBER: _ClassVar[int]
    limit_s: float
    def __init__(self, limit_s: _Optional[float] = ...) -> None: ...

class FreezeUpperResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ThawUpperRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class FreezeMountRequest(_message.Message):
    __slots__ = ("mount_path", "limit_s")
    MOUNT_PATH_FIELD_NUMBER: _ClassVar[int]
    LIMIT_S_FIELD_NUMBER: _ClassVar[int]
    mount_path: str
    limit_s: float
    def __init__(self, mount_path: _Optional[str] = ..., limit_s: _Optional[float] = ...) -> None: ...

class FreezeMountResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ThawMountRequest(_message.Message):
    __slots__ = ("mount_path",)
    MOUNT_PATH_FIELD_NUMBER: _ClassVar[int]
    mount_path: str
    def __init__(self, mount_path: _Optional[str] = ...) -> None: ...

class ThawMountResponse(_message.Message):
    __slots__ = ("self_thawed",)
    SELF_THAWED_FIELD_NUMBER: _ClassVar[int]
    self_thawed: bool
    def __init__(self, self_thawed: bool = ...) -> None: ...

class ThawMountsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ThawMountsResponse(_message.Message):
    __slots__ = ("self_thawed",)
    SELF_THAWED_FIELD_NUMBER: _ClassVar[int]
    self_thawed: bool
    def __init__(self, self_thawed: bool = ...) -> None: ...

class ThawUpperResponse(_message.Message):
    __slots__ = ("self_thawed",)
    SELF_THAWED_FIELD_NUMBER: _ClassVar[int]
    self_thawed: bool
    def __init__(self, self_thawed: bool = ...) -> None: ...

class ResumedRequest(_message.Message):
    __slots__ = ("unix_nanos", "seed")
    UNIX_NANOS_FIELD_NUMBER: _ClassVar[int]
    SEED_FIELD_NUMBER: _ClassVar[int]
    unix_nanos: int
    seed: str
    def __init__(self, unix_nanos: _Optional[int] = ..., seed: _Optional[str] = ...) -> None: ...

class ResumedResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CommitSessionRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CommitSessionResponse(_message.Message):
    __slots__ = ("volume", "frozen_ms", "commit_ms")
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    FROZEN_MS_FIELD_NUMBER: _ClassVar[int]
    COMMIT_MS_FIELD_NUMBER: _ClassVar[int]
    volume: SessionVolume
    frozen_ms: int
    commit_ms: int
    def __init__(self, volume: _Optional[_Union[SessionVolume, _Mapping]] = ..., frozen_ms: _Optional[int] = ..., commit_ms: _Optional[int] = ...) -> None: ...

class CommitMountRequest(_message.Message):
    __slots__ = ("mount_path",)
    MOUNT_PATH_FIELD_NUMBER: _ClassVar[int]
    mount_path: str
    def __init__(self, mount_path: _Optional[str] = ...) -> None: ...

class CommitMountResponse(_message.Message):
    __slots__ = ("volume_json", "frozen_ms", "commit_ms")
    VOLUME_JSON_FIELD_NUMBER: _ClassVar[int]
    FROZEN_MS_FIELD_NUMBER: _ClassVar[int]
    COMMIT_MS_FIELD_NUMBER: _ClassVar[int]
    volume_json: str
    frozen_ms: int
    commit_ms: int
    def __init__(self, volume_json: _Optional[str] = ..., frozen_ms: _Optional[int] = ..., commit_ms: _Optional[int] = ...) -> None: ...

class ListMountsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class MountInfo(_message.Message):
    __slots__ = ("path", "read_only", "volume_json")
    PATH_FIELD_NUMBER: _ClassVar[int]
    READ_ONLY_FIELD_NUMBER: _ClassVar[int]
    VOLUME_JSON_FIELD_NUMBER: _ClassVar[int]
    path: str
    read_only: bool
    volume_json: str
    def __init__(self, path: _Optional[str] = ..., read_only: bool = ..., volume_json: _Optional[str] = ...) -> None: ...

class ListMountsResponse(_message.Message):
    __slots__ = ("mounts",)
    MOUNTS_FIELD_NUMBER: _ClassVar[int]
    mounts: _containers.RepeatedCompositeFieldContainer[MountInfo]
    def __init__(self, mounts: _Optional[_Iterable[_Union[MountInfo, _Mapping]]] = ...) -> None: ...

class CommitForForkRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CommitForForkResponse(_message.Message):
    __slots__ = ("volume", "mounts_owner", "mounts", "frozen_ms", "commit_ms")
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    MOUNTS_OWNER_FIELD_NUMBER: _ClassVar[int]
    MOUNTS_FIELD_NUMBER: _ClassVar[int]
    FROZEN_MS_FIELD_NUMBER: _ClassVar[int]
    COMMIT_MS_FIELD_NUMBER: _ClassVar[int]
    volume: SessionVolume
    mounts_owner: str
    mounts: _containers.RepeatedCompositeFieldContainer[MountInfo]
    frozen_ms: int
    commit_ms: int
    def __init__(self, volume: _Optional[_Union[SessionVolume, _Mapping]] = ..., mounts_owner: _Optional[str] = ..., mounts: _Optional[_Iterable[_Union[MountInfo, _Mapping]]] = ..., frozen_ms: _Optional[int] = ..., commit_ms: _Optional[int] = ...) -> None: ...

class CloseAndForkRequest(_message.Message):
    __slots__ = ("grace_s",)
    GRACE_S_FIELD_NUMBER: _ClassVar[int]
    grace_s: float
    def __init__(self, grace_s: _Optional[float] = ...) -> None: ...

class CloseAndForkResponse(_message.Message):
    __slots__ = ("closed", "volume")
    CLOSED_FIELD_NUMBER: _ClassVar[int]
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    closed: CloseSessionResponse
    volume: SessionVolume
    def __init__(self, closed: _Optional[_Union[CloseSessionResponse, _Mapping]] = ..., volume: _Optional[_Union[SessionVolume, _Mapping]] = ...) -> None: ...

class SnapshotSessionRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class SnapshotSessionEvent(_message.Message):
    __slots__ = ("taken", "committed")
    TAKEN_FIELD_NUMBER: _ClassVar[int]
    COMMITTED_FIELD_NUMBER: _ClassVar[int]
    taken: SnapshotTaken
    committed: SnapshotSessionResponse
    def __init__(self, taken: _Optional[_Union[SnapshotTaken, _Mapping]] = ..., committed: _Optional[_Union[SnapshotSessionResponse, _Mapping]] = ...) -> None: ...

class SnapshotTaken(_message.Message):
    __slots__ = ("paused_ms", "generation")
    PAUSED_MS_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    paused_ms: int
    generation: int
    def __init__(self, paused_ms: _Optional[int] = ..., generation: _Optional[int] = ...) -> None: ...

class SnapshotSessionResponse(_message.Message):
    __slots__ = ("snapshot", "paused_ms", "frozen_ms", "commit_ms")
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    PAUSED_MS_FIELD_NUMBER: _ClassVar[int]
    FROZEN_MS_FIELD_NUMBER: _ClassVar[int]
    COMMIT_MS_FIELD_NUMBER: _ClassVar[int]
    snapshot: SessionSnapshot
    paused_ms: int
    frozen_ms: int
    commit_ms: int
    def __init__(self, snapshot: _Optional[_Union[SessionSnapshot, _Mapping]] = ..., paused_ms: _Optional[int] = ..., frozen_ms: _Optional[int] = ..., commit_ms: _Optional[int] = ...) -> None: ...

class GetSessionSnapshotRequest(_message.Message):
    __slots__ = ("generation",)
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    generation: int
    def __init__(self, generation: _Optional[int] = ...) -> None: ...

class SuspendSessionRequest(_message.Message):
    __slots__ = ("keep_s",)
    KEEP_S_FIELD_NUMBER: _ClassVar[int]
    keep_s: float
    def __init__(self, keep_s: _Optional[float] = ...) -> None: ...

class SuspendSessionResponse(_message.Message):
    __slots__ = ("snapshot", "commit_ms")
    SNAPSHOT_FIELD_NUMBER: _ClassVar[int]
    COMMIT_MS_FIELD_NUMBER: _ClassVar[int]
    snapshot: SessionSnapshot
    commit_ms: int
    def __init__(self, snapshot: _Optional[_Union[SessionSnapshot, _Mapping]] = ..., commit_ms: _Optional[int] = ...) -> None: ...

class ResumeSessionRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class ResumeSessionResponse(_message.Message):
    __slots__ = ("suspended_ms",)
    SUSPENDED_MS_FIELD_NUMBER: _ClassVar[int]
    suspended_ms: int
    def __init__(self, suspended_ms: _Optional[int] = ...) -> None: ...

class SessionSnapshot(_message.Message):
    __slots__ = ("volume", "compat_key", "vcpus", "mem_mib", "generation")
    VOLUME_FIELD_NUMBER: _ClassVar[int]
    COMPAT_KEY_FIELD_NUMBER: _ClassVar[int]
    VCPUS_FIELD_NUMBER: _ClassVar[int]
    MEM_MIB_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    volume: SessionVolume
    compat_key: str
    vcpus: int
    mem_mib: int
    generation: int
    def __init__(self, volume: _Optional[_Union[SessionVolume, _Mapping]] = ..., compat_key: _Optional[str] = ..., vcpus: _Optional[int] = ..., mem_mib: _Optional[int] = ..., generation: _Optional[int] = ...) -> None: ...

class SessionVolume(_message.Message):
    __slots__ = ("volume_json", "base", "signature")
    VOLUME_JSON_FIELD_NUMBER: _ClassVar[int]
    BASE_FIELD_NUMBER: _ClassVar[int]
    SIGNATURE_FIELD_NUMBER: _ClassVar[int]
    volume_json: str
    base: str
    signature: str
    def __init__(self, volume_json: _Optional[str] = ..., base: _Optional[str] = ..., signature: _Optional[str] = ...) -> None: ...

class FileInfo(_message.Message):
    __slots__ = ("name", "path", "type", "size", "mode", "modified_unix_ms")
    NAME_FIELD_NUMBER: _ClassVar[int]
    PATH_FIELD_NUMBER: _ClassVar[int]
    TYPE_FIELD_NUMBER: _ClassVar[int]
    SIZE_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    MODIFIED_UNIX_MS_FIELD_NUMBER: _ClassVar[int]
    name: str
    path: str
    type: FileType
    size: int
    mode: int
    modified_unix_ms: int
    def __init__(self, name: _Optional[str] = ..., path: _Optional[str] = ..., type: _Optional[_Union[FileType, str]] = ..., size: _Optional[int] = ..., mode: _Optional[int] = ..., modified_unix_ms: _Optional[int] = ...) -> None: ...

class ListDirRequest(_message.Message):
    __slots__ = ("path",)
    PATH_FIELD_NUMBER: _ClassVar[int]
    path: str
    def __init__(self, path: _Optional[str] = ...) -> None: ...

class ListDirResponse(_message.Message):
    __slots__ = ("entries",)
    ENTRIES_FIELD_NUMBER: _ClassVar[int]
    entries: _containers.RepeatedCompositeFieldContainer[FileInfo]
    def __init__(self, entries: _Optional[_Iterable[_Union[FileInfo, _Mapping]]] = ...) -> None: ...

class StatRequest(_message.Message):
    __slots__ = ("path",)
    PATH_FIELD_NUMBER: _ClassVar[int]
    path: str
    def __init__(self, path: _Optional[str] = ...) -> None: ...

class StatResponse(_message.Message):
    __slots__ = ("info",)
    INFO_FIELD_NUMBER: _ClassVar[int]
    info: FileInfo
    def __init__(self, info: _Optional[_Union[FileInfo, _Mapping]] = ...) -> None: ...

class MakeDirRequest(_message.Message):
    __slots__ = ("path", "parents", "mode")
    PATH_FIELD_NUMBER: _ClassVar[int]
    PARENTS_FIELD_NUMBER: _ClassVar[int]
    MODE_FIELD_NUMBER: _ClassVar[int]
    path: str
    parents: bool
    mode: int
    def __init__(self, path: _Optional[str] = ..., parents: bool = ..., mode: _Optional[int] = ...) -> None: ...

class MakeDirResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class RemoveRequest(_message.Message):
    __slots__ = ("path", "recursive")
    PATH_FIELD_NUMBER: _ClassVar[int]
    RECURSIVE_FIELD_NUMBER: _ClassVar[int]
    path: str
    recursive: bool
    def __init__(self, path: _Optional[str] = ..., recursive: bool = ...) -> None: ...

class RemoveResponse(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...
