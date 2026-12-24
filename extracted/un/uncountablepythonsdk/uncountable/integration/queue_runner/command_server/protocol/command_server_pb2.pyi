# ruff: noqa
import datetime as dt

from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class CancelJobStatus(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    CANCELLED_WITH_RESTART: _ClassVar[CancelJobStatus]
    NO_JOB_FOUND: _ClassVar[CancelJobStatus]
    JOB_ALREADY_COMPLETED: _ClassVar[CancelJobStatus]
    CANCELLED_QUEUED: _ClassVar[CancelJobStatus]
    CANCELLED_IN_PROGRESS: _ClassVar[CancelJobStatus]

CANCELLED_WITH_RESTART: CancelJobStatus
NO_JOB_FOUND: CancelJobStatus
JOB_ALREADY_COMPLETED: CancelJobStatus
CANCELLED_QUEUED: CancelJobStatus
CANCELLED_IN_PROGRESS: CancelJobStatus

class EnqueueJobRequest(_message.Message):
    __slots__ = ("job_ref_name", "serialized_payload")
    JOB_REF_NAME_FIELD_NUMBER: _ClassVar[int]
    SERIALIZED_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
    job_ref_name: str
    serialized_payload: str
    def __init__(
        self,
        job_ref_name: _Optional[str] = ...,
        serialized_payload: _Optional[str] = ...,
    ) -> None: ...

class EnqueueJobResult(_message.Message):
    __slots__ = ("successfully_queued", "queued_job_uuid")
    SUCCESSFULLY_QUEUED_FIELD_NUMBER: _ClassVar[int]
    QUEUED_JOB_UUID_FIELD_NUMBER: _ClassVar[int]
    successfully_queued: bool
    queued_job_uuid: str
    def __init__(
        self, successfully_queued: bool = ..., queued_job_uuid: _Optional[str] = ...
    ) -> None: ...

class RetryJobRequest(_message.Message):
    __slots__ = ("uuid",)
    UUID_FIELD_NUMBER: _ClassVar[int]
    uuid: str
    def __init__(self, uuid: _Optional[str] = ...) -> None: ...

class RetryJobResult(_message.Message):
    __slots__ = ("successfully_queued", "queued_job_uuid")
    SUCCESSFULLY_QUEUED_FIELD_NUMBER: _ClassVar[int]
    QUEUED_JOB_UUID_FIELD_NUMBER: _ClassVar[int]
    successfully_queued: bool
    queued_job_uuid: str
    def __init__(
        self, successfully_queued: bool = ..., queued_job_uuid: _Optional[str] = ...
    ) -> None: ...

class GetQueuedJobRequest(_message.Message):
    __slots__ = ("uuid",)
    UUID_FIELD_NUMBER: _ClassVar[int]
    uuid: str
    def __init__(self, uuid: _Optional[str] = ...) -> None: ...

class GetQueuedJobResult(_message.Message):
    __slots__ = ("queued_job",)
    class GetQueuedJobResultItem(_message.Message):
        __slots__ = (
            "uuid",
            "job_ref_name",
            "status",
            "serialized_payload",
            "num_attempts",
            "submitted_at",
        )
        UUID_FIELD_NUMBER: _ClassVar[int]
        JOB_REF_NAME_FIELD_NUMBER: _ClassVar[int]
        STATUS_FIELD_NUMBER: _ClassVar[int]
        SERIALIZED_PAYLOAD_FIELD_NUMBER: _ClassVar[int]
        NUM_ATTEMPTS_FIELD_NUMBER: _ClassVar[int]
        SUBMITTED_AT_FIELD_NUMBER: _ClassVar[int]
        uuid: str
        job_ref_name: str
        status: str
        serialized_payload: str
        num_attempts: int
        submitted_at: _timestamp_pb2.Timestamp
        def __init__(
            self,
            uuid: _Optional[str] = ...,
            job_ref_name: _Optional[str] = ...,
            status: _Optional[str] = ...,
            serialized_payload: _Optional[str] = ...,
            num_attempts: _Optional[int] = ...,
            submitted_at: _Optional[
                _Union[dt.datetime, _timestamp_pb2.Timestamp, _Mapping]
            ] = ...,
        ) -> None: ...

    QUEUED_JOB_FIELD_NUMBER: _ClassVar[int]
    queued_job: GetQueuedJobResult.GetQueuedJobResultItem
    def __init__(
        self,
        queued_job: _Optional[
            _Union[GetQueuedJobResult.GetQueuedJobResultItem, _Mapping]
        ] = ...,
    ) -> None: ...

class VaccuumQueuedJobsRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class VaccuumQueuedJobsResult(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CheckHealthRequest(_message.Message):
    __slots__ = ()
    def __init__(self) -> None: ...

class CheckHealthResult(_message.Message):
    __slots__ = ("success",)
    SUCCESS_FIELD_NUMBER: _ClassVar[int]
    success: bool
    def __init__(self, success: bool = ...) -> None: ...

class ListQueuedJobsRequest(_message.Message):
    __slots__ = (
        "offset",
        "limit",
        "status",
        "job_ref_name",
        "submitted_from",
        "submitted_to",
    )
    OFFSET_FIELD_NUMBER: _ClassVar[int]
    LIMIT_FIELD_NUMBER: _ClassVar[int]
    STATUS_FIELD_NUMBER: _ClassVar[int]
    JOB_REF_NAME_FIELD_NUMBER: _ClassVar[int]
    SUBMITTED_FROM_FIELD_NUMBER: _ClassVar[int]
    SUBMITTED_TO_FIELD_NUMBER: _ClassVar[int]
    offset: int
    limit: int
    status: str
    job_ref_name: str
    submitted_from: _timestamp_pb2.Timestamp
    submitted_to: _timestamp_pb2.Timestamp
    def __init__(
        self,
        offset: _Optional[int] = ...,
        limit: _Optional[int] = ...,
        status: _Optional[str] = ...,
        job_ref_name: _Optional[str] = ...,
        submitted_from: _Optional[
            _Union[dt.datetime, _timestamp_pb2.Timestamp, _Mapping]
        ] = ...,
        submitted_to: _Optional[
            _Union[dt.datetime, _timestamp_pb2.Timestamp, _Mapping]
        ] = ...,
    ) -> None: ...

class ListQueuedJobsResult(_message.Message):
    __slots__ = ("queued_jobs",)
    class ListQueuedJobsResultItem(_message.Message):
        __slots__ = ("uuid", "job_ref_name", "num_attempts", "submitted_at", "status")
        UUID_FIELD_NUMBER: _ClassVar[int]
        JOB_REF_NAME_FIELD_NUMBER: _ClassVar[int]
        NUM_ATTEMPTS_FIELD_NUMBER: _ClassVar[int]
        SUBMITTED_AT_FIELD_NUMBER: _ClassVar[int]
        STATUS_FIELD_NUMBER: _ClassVar[int]
        uuid: str
        job_ref_name: str
        num_attempts: int
        submitted_at: _timestamp_pb2.Timestamp
        status: str
        def __init__(
            self,
            uuid: _Optional[str] = ...,
            job_ref_name: _Optional[str] = ...,
            num_attempts: _Optional[int] = ...,
            submitted_at: _Optional[
                _Union[dt.datetime, _timestamp_pb2.Timestamp, _Mapping]
            ] = ...,
            status: _Optional[str] = ...,
        ) -> None: ...

    QUEUED_JOBS_FIELD_NUMBER: _ClassVar[int]
    queued_jobs: _containers.RepeatedCompositeFieldContainer[
        ListQueuedJobsResult.ListQueuedJobsResultItem
    ]
    def __init__(
        self,
        queued_jobs: _Optional[
            _Iterable[_Union[ListQueuedJobsResult.ListQueuedJobsResultItem, _Mapping]]
        ] = ...,
    ) -> None: ...

class CancelJobRequest(_message.Message):
    __slots__ = ("job_uuid",)
    JOB_UUID_FIELD_NUMBER: _ClassVar[int]
    job_uuid: str
    def __init__(self, job_uuid: _Optional[str] = ...) -> None: ...

class CancelJobResult(_message.Message):
    __slots__ = ("status",)
    STATUS_FIELD_NUMBER: _ClassVar[int]
    status: CancelJobStatus
    def __init__(
        self, status: _Optional[_Union[CancelJobStatus, str]] = ...
    ) -> None: ...

class ProvisionWebhookRequest(_message.Message):
    __slots__ = ("job_id",)
    JOB_ID_FIELD_NUMBER: _ClassVar[int]
    job_id: str
    def __init__(self, job_id: _Optional[str] = ...) -> None: ...

class ProvisionWebhookResult(_message.Message):
    __slots__ = ("profile_name",)
    PROFILE_NAME_FIELD_NUMBER: _ClassVar[int]
    profile_name: str
    def __init__(self, profile_name: _Optional[str] = ...) -> None: ...
