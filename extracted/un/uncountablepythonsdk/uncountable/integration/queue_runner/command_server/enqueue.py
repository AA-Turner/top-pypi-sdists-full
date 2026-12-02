import asyncio
import typing
from functools import partial

import msgspec

from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.command_server.types import (
    CommandEnqueueJob,
    CommandEnqueueJobResponse,
    CommandQueue,
)
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.types import queued_job_t


class StoredQueuedJob(msgspec.Struct, kw_only=True):
    queued_job: queued_job_t.QueuedJob
    deduplicated: bool


def _should_deduplicate_job(
    invocation_context: queued_job_t.InvocationContext,
) -> bool:
    match invocation_context:
        case (
            queued_job_t.InvocationContextCron()
            | queued_job_t.InvocationContextManual()
        ):
            return True
        case queued_job_t.InvocationContextWebhook():
            return False
        case _:
            typing.assert_never(invocation_context)


async def store_or_deduplicate_job(
    *,
    job_ref_name: str,
    payload: queued_job_t.QueuedJobPayload,
    datastore: Datastore,
) -> StoredQueuedJob:
    if _should_deduplicate_job(payload.invocation_context):
        existing_queued_job = await run_blocking_operation(
            operation=partial(datastore.get_next_queued_job_for_ref_name, job_ref_name)
        )
        if existing_queued_job is not None:
            return StoredQueuedJob(queued_job=existing_queued_job, deduplicated=True)
    queued_job = await run_blocking_operation(
        operation=partial(
            datastore.add_job_to_queue,
            job_payload=payload,
            job_ref_name=job_ref_name,
        )
    )
    return StoredQueuedJob(queued_job=queued_job, deduplicated=False)


async def submit_enqueue_job_command(
    *,
    job_ref_name: str,
    payload: queued_job_t.QueuedJobPayload,
    command_queue: CommandQueue,
    datastore: Datastore,
    scheduler_stopped: asyncio.Event,
) -> str:
    response_queue: asyncio.Queue[CommandEnqueueJobResponse] = asyncio.Queue()
    await command_queue.put(
        CommandEnqueueJob(
            job_ref_name=job_ref_name, payload=payload, response_queue=response_queue
        )
    )
    response_task = asyncio.create_task(response_queue.get())
    stopped_task = asyncio.create_task(scheduler_stopped.wait())
    try:
        done_tasks, _ = await asyncio.wait(
            [response_task, stopped_task], return_when=asyncio.FIRST_COMPLETED
        )
    finally:
        response_task.cancel()
        stopped_task.cancel()
    if response_task in done_tasks:
        return response_task.result().queued_job_uuid
    if not response_queue.empty():
        return response_queue.get_nowait().queued_job_uuid
    stored_queued_job = await store_or_deduplicate_job(
        job_ref_name=job_ref_name, payload=payload, datastore=datastore
    )
    return stored_queued_job.queued_job.queued_job_uuid
