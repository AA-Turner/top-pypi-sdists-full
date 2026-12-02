from buf.validate import validate_pb2 as _validate_pb2
from flyteidl2.common import address_pb2 as _address_pb2
from flyteidl2.common import identifier_pb2 as _identifier_pb2
from flyteidl2.common import list_pb2 as _list_pb2
from flyteidl2.common import phase_pb2 as _phase_pb2
from flyteidl2.core import execution_pb2 as _execution_pb2
from flyteidl2.task import task_definition_pb2 as _task_definition_pb2
from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class SandboxState(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    SANDBOX_STATE_UNSPECIFIED: _ClassVar[SandboxState]
    SANDBOX_STATE_PENDING: _ClassVar[SandboxState]
    SANDBOX_STATE_READY: _ClassVar[SandboxState]
    SANDBOX_STATE_ENDED: _ClassVar[SandboxState]

class SandboxKept(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = []
    SANDBOX_KEPT_UNSPECIFIED: _ClassVar[SandboxKept]
    SANDBOX_KEPT_NOTHING: _ClassVar[SandboxKept]
    SANDBOX_KEPT_DISK: _ClassVar[SandboxKept]
    SANDBOX_KEPT_MEMORY: _ClassVar[SandboxKept]
SANDBOX_STATE_UNSPECIFIED: SandboxState
SANDBOX_STATE_PENDING: SandboxState
SANDBOX_STATE_READY: SandboxState
SANDBOX_STATE_ENDED: SandboxState
SANDBOX_KEPT_UNSPECIFIED: SandboxKept
SANDBOX_KEPT_NOTHING: SandboxKept
SANDBOX_KEPT_DISK: SandboxKept
SANDBOX_KEPT_MEMORY: SandboxKept

class SandboxIdentifier(_message.Message):
    __slots__ = ["org", "project", "domain", "name"]
    ORG_FIELD_NUMBER: _ClassVar[int]
    PROJECT_FIELD_NUMBER: _ClassVar[int]
    DOMAIN_FIELD_NUMBER: _ClassVar[int]
    NAME_FIELD_NUMBER: _ClassVar[int]
    org: str
    project: str
    domain: str
    name: str
    def __init__(self, org: _Optional[str] = ..., project: _Optional[str] = ..., domain: _Optional[str] = ..., name: _Optional[str] = ...) -> None: ...

class Sandbox(_message.Message):
    __slots__ = ["id", "state", "address", "phase", "error", "created_at", "run", "generation", "resumable"]
    ID_FIELD_NUMBER: _ClassVar[int]
    STATE_FIELD_NUMBER: _ClassVar[int]
    ADDRESS_FIELD_NUMBER: _ClassVar[int]
    PHASE_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    RUN_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    RESUMABLE_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    state: SandboxState
    address: _address_pb2.ActionAddress
    phase: _phase_pb2.ActionPhase
    error: _execution_pb2.ExecutionError
    created_at: _timestamp_pb2.Timestamp
    run: str
    generation: int
    resumable: bool
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ..., state: _Optional[_Union[SandboxState, str]] = ..., address: _Optional[_Union[_address_pb2.ActionAddress, _Mapping]] = ..., phase: _Optional[_Union[_phase_pb2.ActionPhase, str]] = ..., error: _Optional[_Union[_execution_pb2.ExecutionError, _Mapping]] = ..., created_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., run: _Optional[str] = ..., generation: _Optional[int] = ..., resumable: bool = ...) -> None: ...

class CreateSandboxRequest(_message.Message):
    __slots__ = ["id", "task_spec", "queue", "labels", "resumable"]
    class LabelsEntry(_message.Message):
        __slots__ = ["key", "value"]
        KEY_FIELD_NUMBER: _ClassVar[int]
        VALUE_FIELD_NUMBER: _ClassVar[int]
        key: str
        value: str
        def __init__(self, key: _Optional[str] = ..., value: _Optional[str] = ...) -> None: ...
    ID_FIELD_NUMBER: _ClassVar[int]
    TASK_SPEC_FIELD_NUMBER: _ClassVar[int]
    QUEUE_FIELD_NUMBER: _ClassVar[int]
    LABELS_FIELD_NUMBER: _ClassVar[int]
    RESUMABLE_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    task_spec: _task_definition_pb2.TaskSpec
    queue: str
    labels: _containers.ScalarMap[str, str]
    resumable: bool
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ..., task_spec: _Optional[_Union[_task_definition_pb2.TaskSpec, _Mapping]] = ..., queue: _Optional[str] = ..., labels: _Optional[_Mapping[str, str]] = ..., resumable: bool = ...) -> None: ...

class CreateSandboxResponse(_message.Message):
    __slots__ = ["sandbox", "already_exists"]
    SANDBOX_FIELD_NUMBER: _ClassVar[int]
    ALREADY_EXISTS_FIELD_NUMBER: _ClassVar[int]
    sandbox: Sandbox
    already_exists: bool
    def __init__(self, sandbox: _Optional[_Union[Sandbox, _Mapping]] = ..., already_exists: bool = ...) -> None: ...

class GetSandboxRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ...) -> None: ...

class GetSandboxResponse(_message.Message):
    __slots__ = ["sandbox"]
    SANDBOX_FIELD_NUMBER: _ClassVar[int]
    sandbox: Sandbox
    def __init__(self, sandbox: _Optional[_Union[Sandbox, _Mapping]] = ...) -> None: ...

class WatchSandboxRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ...) -> None: ...

class WatchSandboxResponse(_message.Message):
    __slots__ = ["sandbox"]
    SANDBOX_FIELD_NUMBER: _ClassVar[int]
    sandbox: Sandbox
    def __init__(self, sandbox: _Optional[_Union[Sandbox, _Mapping]] = ...) -> None: ...

class DeleteSandboxRequest(_message.Message):
    __slots__ = ["id", "reason"]
    ID_FIELD_NUMBER: _ClassVar[int]
    REASON_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    reason: str
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ..., reason: _Optional[str] = ...) -> None: ...

class DeleteSandboxResponse(_message.Message):
    __slots__ = []
    def __init__(self) -> None: ...

class ListSandboxesRequest(_message.Message):
    __slots__ = ["project_id", "request"]
    PROJECT_ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    project_id: _identifier_pb2.ProjectIdentifier
    request: _list_pb2.ListRequest
    def __init__(self, project_id: _Optional[_Union[_identifier_pb2.ProjectIdentifier, _Mapping]] = ..., request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class ListSandboxesResponse(_message.Message):
    __slots__ = ["sandboxes", "token"]
    SANDBOXES_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    sandboxes: _containers.RepeatedCompositeFieldContainer[Sandbox]
    token: str
    def __init__(self, sandboxes: _Optional[_Iterable[_Union[Sandbox, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...

class ResumeSandboxRequest(_message.Message):
    __slots__ = ["id"]
    ID_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ...) -> None: ...

class ResumeSandboxResponse(_message.Message):
    __slots__ = ["sandbox", "started"]
    SANDBOX_FIELD_NUMBER: _ClassVar[int]
    STARTED_FIELD_NUMBER: _ClassVar[int]
    sandbox: Sandbox
    started: bool
    def __init__(self, sandbox: _Optional[_Union[Sandbox, _Mapping]] = ..., started: bool = ...) -> None: ...

class ListSandboxRunsRequest(_message.Message):
    __slots__ = ["id", "request"]
    ID_FIELD_NUMBER: _ClassVar[int]
    REQUEST_FIELD_NUMBER: _ClassVar[int]
    id: SandboxIdentifier
    request: _list_pb2.ListRequest
    def __init__(self, id: _Optional[_Union[SandboxIdentifier, _Mapping]] = ..., request: _Optional[_Union[_list_pb2.ListRequest, _Mapping]] = ...) -> None: ...

class SandboxRun(_message.Message):
    __slots__ = ["run", "generation", "phase", "started_at", "ended_at", "kept"]
    RUN_FIELD_NUMBER: _ClassVar[int]
    GENERATION_FIELD_NUMBER: _ClassVar[int]
    PHASE_FIELD_NUMBER: _ClassVar[int]
    STARTED_AT_FIELD_NUMBER: _ClassVar[int]
    ENDED_AT_FIELD_NUMBER: _ClassVar[int]
    KEPT_FIELD_NUMBER: _ClassVar[int]
    run: _identifier_pb2.RunIdentifier
    generation: int
    phase: _phase_pb2.ActionPhase
    started_at: _timestamp_pb2.Timestamp
    ended_at: _timestamp_pb2.Timestamp
    kept: SandboxKept
    def __init__(self, run: _Optional[_Union[_identifier_pb2.RunIdentifier, _Mapping]] = ..., generation: _Optional[int] = ..., phase: _Optional[_Union[_phase_pb2.ActionPhase, str]] = ..., started_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., ended_at: _Optional[_Union[_timestamp_pb2.Timestamp, _Mapping]] = ..., kept: _Optional[_Union[SandboxKept, str]] = ...) -> None: ...

class ListSandboxRunsResponse(_message.Message):
    __slots__ = ["runs", "token"]
    RUNS_FIELD_NUMBER: _ClassVar[int]
    TOKEN_FIELD_NUMBER: _ClassVar[int]
    runs: _containers.RepeatedCompositeFieldContainer[SandboxRun]
    token: str
    def __init__(self, runs: _Optional[_Iterable[_Union[SandboxRun, _Mapping]]] = ..., token: _Optional[str] = ...) -> None: ...
