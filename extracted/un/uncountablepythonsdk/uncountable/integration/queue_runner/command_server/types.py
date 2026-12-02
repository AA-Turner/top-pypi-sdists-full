import asyncio
from dataclasses import dataclass
from enum import StrEnum

from uncountable.types import queued_job_t


class CommandCancelJobStatus(StrEnum):
    CANCELLED_WITH_RESTART = "cancelled_with_restart"
    CANCELLED_QUEUED = "cancelled_queued"
    CANCELLED_IN_PROGRESS = "cancelled_in_progress"
    NO_JOB_FOUND = "no_job_found"
    JOB_ALREADY_COMPLETED = "job_already_completed"


@dataclass(kw_only=True)
class CommandBase[RT]:
    response_queue: asyncio.Queue[RT]


@dataclass(kw_only=True)
class CommandEnqueueJobResponse:
    queued_job_uuid: str


@dataclass(kw_only=True)
class CommandRetryJobResponse:
    queued_job_uuid: str | None


@dataclass(kw_only=True)
class CommandVaccuumQueuedJobsResponse:
    pass


@dataclass(kw_only=True)
class CommandEnqueueJob(CommandBase[CommandEnqueueJobResponse]):
    job_ref_name: str
    payload: queued_job_t.QueuedJobPayload


@dataclass(kw_only=True)
class CommandRetryJob(CommandBase[CommandRetryJobResponse]):
    queued_job_uuid: str


@dataclass(kw_only=True)
class CommandVaccuumQueuedJobs(CommandBase[CommandVaccuumQueuedJobsResponse]):
    pass


@dataclass(kw_only=True)
class CommandCancelJobResponse:
    status: CommandCancelJobStatus


@dataclass(kw_only=True)
class CommandCancelJob(CommandBase[CommandCancelJobResponse]):
    queued_job_uuid: str


_Command = (
    CommandEnqueueJob | CommandRetryJob | CommandVaccuumQueuedJobs | CommandCancelJob
)


CommandQueue = asyncio.Queue[_Command]

CommandTask = asyncio.Task[_Command]


class CommandServerException(Exception):
    pass


class CommandServerTimeout(CommandServerException):
    pass


class CommandServerBadResponse(CommandServerException):
    pass
