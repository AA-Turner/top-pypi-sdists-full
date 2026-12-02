import asyncio
import typing
from functools import partial

from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.command_server import (
    CommandEnqueueJob,
    CommandEnqueueJobResponse,
    CommandRetryJob,
    CommandRetryJobResponse,
)
from uncountable.integration.queue_runner.command_server.enqueue import (
    store_or_deduplicate_job,
)
from uncountable.integration.queue_runner.command_server.types import (
    CommandCancelJob,
    CommandCancelJobResponse,
    CommandCancelJobStatus,
)
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.integration.queue_runner.job_dispatcher import JobDispatcher
from uncountable.integration.queue_runner.running_job import (
    RunningJob,
    RunningJobState,
)
from uncountable.integration.telemetry import Logger
from uncountable.types import queued_job_t


async def _enqueue_or_deduplicate_job(
    *,
    job_ref_name: str,
    payload: queued_job_t.QueuedJobPayload,
    job_dispatcher: JobDispatcher,
) -> str:
    stored_queued_job = await store_or_deduplicate_job(
        job_ref_name=job_ref_name, payload=payload, datastore=job_dispatcher.datastore
    )
    if stored_queued_job.deduplicated:
        return stored_queued_job.queued_job.queued_job_uuid
    job_dispatcher.logger.log_info(
        "Job submitted successfully.",
        attributes={
            "job.id": stored_queued_job.queued_job.job_ref_name,
            "job.queued_job_uuid": stored_queued_job.queued_job.queued_job_uuid,
        },
    )
    await job_dispatcher.enqueue_queued_job(queued_job=stored_queued_job.queued_job)
    return stored_queued_job.queued_job.queued_job_uuid


async def handle_enqueue_job_command(
    *, command: CommandEnqueueJob, job_dispatcher: JobDispatcher
) -> None:
    queued_job_uuid = await _enqueue_or_deduplicate_job(
        job_ref_name=command.job_ref_name,
        payload=command.payload,
        job_dispatcher=job_dispatcher,
    )
    await command.response_queue.put(
        CommandEnqueueJobResponse(queued_job_uuid=queued_job_uuid)
    )


def _cancel_running_job(*, running_job: RunningJob) -> CommandCancelJobStatus:
    match running_job.state:
        case RunningJobState.RUNNING:
            if not running_job.job_process.process.is_alive():
                return CommandCancelJobStatus.JOB_ALREADY_COMPLETED
            running_job.state = RunningJobState.CANCELLED
            running_job.job_process.process.kill()
            return CommandCancelJobStatus.CANCELLED_IN_PROGRESS
        case RunningJobState.CANCELLED:
            return CommandCancelJobStatus.CANCELLED_IN_PROGRESS
        case RunningJobState.EXITED:
            return CommandCancelJobStatus.JOB_ALREADY_COMPLETED
        case _:
            typing.assert_never(running_job.state)


async def handle_cancel_job_command(
    *,
    command: CommandCancelJob,
    job_dispatcher: JobDispatcher,
    running_jobs: dict[str, RunningJob],
    job_state_lock: asyncio.Lock,
) -> None:
    async with job_state_lock:
        queued_job = await run_blocking_operation(
            operation=partial(
                job_dispatcher.datastore.get_queued_job,
                uuid=command.queued_job_uuid,
            )
        )
        if queued_job is None:
            await command.response_queue.put(
                CommandCancelJobResponse(status=CommandCancelJobStatus.NO_JOB_FOUND)
            )
            return

        if queued_job.status != queued_job_t.JobStatus.QUEUED:
            await command.response_queue.put(
                CommandCancelJobResponse(
                    status=CommandCancelJobStatus.JOB_ALREADY_COMPLETED
                )
            )
            return

        running_job = running_jobs.get(command.queued_job_uuid)
        if running_job is None:
            await run_blocking_operation(
                operation=partial(
                    job_dispatcher.datastore.remove_job_from_queue,
                    command.queued_job_uuid,
                )
            )
            job_dispatcher.dispatched_job_uuids.discard(command.queued_job_uuid)
            cancel_status = CommandCancelJobStatus.CANCELLED_QUEUED
        else:
            cancel_status = _cancel_running_job(running_job=running_job)

        await command.response_queue.put(CommandCancelJobResponse(status=cancel_status))
    job_dispatcher.logger.log_debug(
        "Job cancelled successfully.",
        attributes={
            "job.queued_job_uuid": command.queued_job_uuid,
            "job.cancel_status": cancel_status,
        },
    )


async def handle_retry_job_command(
    *, command: CommandRetryJob, job_dispatcher: JobDispatcher
) -> None:
    queued_job = await run_blocking_operation(
        operation=partial(job_dispatcher.datastore.retry_job, command.queued_job_uuid)
    )
    if queued_job is None:
        await command.response_queue.put(CommandRetryJobResponse(queued_job_uuid=None))
        return

    await job_dispatcher.enqueue_queued_job(queued_job=queued_job)
    await command.response_queue.put(
        CommandRetryJobResponse(queued_job_uuid=queued_job.queued_job_uuid)
    )


async def handle_vacuum_queued_jobs_command(
    *, datastore: Datastore, logger: Logger
) -> None:
    logger.log_debug("Vaccuuming queued jobs...")
    deleted_uuids = await run_blocking_operation(
        operation=datastore.vaccuum_queued_jobs
    )

    logger.log_debug(
        "Queued jobs vacuumed successfully.",
        attributes={"job.queued_job_uuids": deleted_uuids},
    )
