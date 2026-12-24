import asyncio
from datetime import timezone
from functools import partial
from typing import assert_never, override

import grpc.aio as grpc_aio
import simplejson as json
from google.protobuf.timestamp_pb2 import Timestamp
from grpc import StatusCode

from pkgs.argument_parser import CachedParser
from pkgs.serialization_util import serialize_for_api
from uncountable.core.environment import get_local_admin_server_port
from uncountable.integration.queue_runner import run_blocking_operation
from uncountable.integration.queue_runner.command_server.enqueue import (
    submit_enqueue_job_command,
)
from uncountable.integration.queue_runner.command_server.protocol.command_server_pb2 import (
    CancelJobRequest,
    CancelJobResult,
    CancelJobStatus,
    CheckHealthRequest,
    CheckHealthResult,
    EnqueueJobRequest,
    EnqueueJobResult,
    GetQueuedJobRequest,
    GetQueuedJobResult,
    ListQueuedJobsRequest,
    ListQueuedJobsResult,
    ProvisionWebhookRequest,
    ProvisionWebhookResult,
    RetryJobRequest,
    RetryJobResult,
    VaccuumQueuedJobsRequest,
    VaccuumQueuedJobsResult,
)
from uncountable.integration.queue_runner.command_server.provision_webhook import (
    provision_webhook,
)
from uncountable.integration.queue_runner.command_server.types import (
    CommandCancelJob,
    CommandCancelJobResponse,
    CommandCancelJobStatus,
    CommandQueue,
    CommandRetryJob,
    CommandRetryJobResponse,
    CommandVaccuumQueuedJobs,
    CommandVaccuumQueuedJobsResponse,
)
from uncountable.integration.queue_runner.datastore import Datastore
from uncountable.types import queued_job_t

from .constants import ListQueuedJobsConstants
from .protocol.command_server_pb2_grpc import (
    CommandServerServicer,
    add_CommandServerServicer_to_server,
)

COMMAND_SERVER_STOP_GRACE_SECS = 10

queued_job_payload_parser = CachedParser(queued_job_t.QueuedJobPayload)


async def serve(
    *,
    command_queue: CommandQueue,
    datastore: Datastore,
    scheduler_stopped: asyncio.Event,
    job_processes_exited: asyncio.Event,
    scheduler_ready: asyncio.Event,
) -> None:
    server = grpc_aio.server()

    class CommandServerHandler(CommandServerServicer):
        @override
        async def EnqueueJob(
            self, request: EnqueueJobRequest, context: grpc_aio.ServicerContext
        ) -> EnqueueJobResult:
            payload_json = json.loads(request.serialized_payload)
            payload = queued_job_payload_parser.parse_api(payload_json)
            queued_job_uuid = await submit_enqueue_job_command(
                job_ref_name=request.job_ref_name,
                payload=payload,
                command_queue=command_queue,
                datastore=datastore,
                scheduler_stopped=scheduler_stopped,
            )
            return EnqueueJobResult(
                successfully_queued=True, queued_job_uuid=queued_job_uuid
            )

        @override
        async def CancelJob(
            self, request: CancelJobRequest, context: grpc_aio.ServicerContext
        ) -> CancelJobResult:
            response_queue: asyncio.Queue[CommandCancelJobResponse] = asyncio.Queue()
            await command_queue.put(
                CommandCancelJob(
                    queued_job_uuid=request.job_uuid,
                    response_queue=response_queue,
                )
            )

            response = await response_queue.get()

            proto_status: CancelJobStatus
            match response.status:
                case CommandCancelJobStatus.NO_JOB_FOUND:
                    proto_status = CancelJobStatus.NO_JOB_FOUND
                case CommandCancelJobStatus.CANCELLED_WITH_RESTART:
                    proto_status = CancelJobStatus.CANCELLED_WITH_RESTART
                case CommandCancelJobStatus.CANCELLED_QUEUED:
                    proto_status = CancelJobStatus.CANCELLED_QUEUED
                case CommandCancelJobStatus.CANCELLED_IN_PROGRESS:
                    proto_status = CancelJobStatus.CANCELLED_IN_PROGRESS
                case CommandCancelJobStatus.JOB_ALREADY_COMPLETED:
                    proto_status = CancelJobStatus.JOB_ALREADY_COMPLETED
                case _:
                    assert_never(response.status)

            return CancelJobResult(status=proto_status)

        @override
        async def RetryJob(
            self, request: RetryJobRequest, context: grpc_aio.ServicerContext
        ) -> RetryJobResult:
            response_queue: asyncio.Queue[CommandRetryJobResponse] = asyncio.Queue()
            await command_queue.put(
                CommandRetryJob(
                    queued_job_uuid=request.uuid, response_queue=response_queue
                )
            )
            response = await response_queue.get()
            if response.queued_job_uuid is not None:
                return RetryJobResult(
                    successfully_queued=True, queued_job_uuid=response.queued_job_uuid
                )
            return RetryJobResult(successfully_queued=False, queued_job_uuid="")

        @override
        async def GetQueuedJob(
            self, request: GetQueuedJobRequest, context: grpc_aio.ServicerContext
        ) -> GetQueuedJobResult:
            queued_job = await run_blocking_operation(
                operation=partial(datastore.get_queued_job, uuid=request.uuid)
            )
            if queued_job is None:
                return GetQueuedJobResult()
            proto_submitted_at = Timestamp()
            proto_submitted_at.FromDatetime(queued_job.submitted_at)
            return GetQueuedJobResult(
                queued_job=GetQueuedJobResult.GetQueuedJobResultItem(
                    uuid=queued_job.queued_job_uuid,
                    job_ref_name=queued_job.job_ref_name,
                    status=queued_job.status,
                    serialized_payload=json.dumps(
                        serialize_for_api(queued_job.payload)
                    ),
                    num_attempts=queued_job.num_attempts,
                    submitted_at=proto_submitted_at,
                )
            )

        @override
        async def CheckHealth(
            self, request: CheckHealthRequest, context: grpc_aio.ServicerContext
        ) -> CheckHealthResult:
            return CheckHealthResult(success=scheduler_ready.is_set())

        @override
        async def ListQueuedJobs(
            self, request: ListQueuedJobsRequest, context: grpc_aio.ServicerContext
        ) -> ListQueuedJobsResult:
            if (
                request.limit < ListQueuedJobsConstants.LIMIT_MIN
                or request.limit > ListQueuedJobsConstants.LIMIT_MAX
            ):
                await context.abort(
                    StatusCode.INVALID_ARGUMENT,
                    f"Limit must be between {ListQueuedJobsConstants.LIMIT_MIN} and {ListQueuedJobsConstants.LIMIT_MAX}.",
                )

            if request.offset < ListQueuedJobsConstants.OFFSET_MIN:
                await context.abort(
                    StatusCode.INVALID_ARGUMENT, "Offset cannot be negative."
                )

            job_status: queued_job_t.JobStatus | None = None
            try:
                job_status = (
                    queued_job_t.JobStatus(request.status)
                    if request.status != ""
                    else None
                )
            except ValueError:
                await context.abort(
                    StatusCode.INVALID_ARGUMENT,
                    f"Invalid status: '{request.status}'",
                )

            submitted_from = (
                request.submitted_from.ToDatetime(tzinfo=timezone.utc)
                if request.HasField("submitted_from")
                else None
            )
            submitted_to = (
                request.submitted_to.ToDatetime(tzinfo=timezone.utc)
                if request.HasField("submitted_to")
                else None
            )

            queued_job_metadata = await run_blocking_operation(
                operation=partial(
                    datastore.list_queued_job_metadata,
                    status=job_status,
                    limit=request.limit,
                    offset=request.offset,
                    job_ref_name=request.job_ref_name or None,
                    submitted_from=submitted_from,
                    submitted_to=submitted_to,
                )
            )

            response_list: list[ListQueuedJobsResult.ListQueuedJobsResultItem] = []
            for item in queued_job_metadata:
                proto_timestamp = Timestamp()
                proto_timestamp.FromDatetime(item.submitted_at)

                response_list.append(
                    ListQueuedJobsResult.ListQueuedJobsResultItem(
                        uuid=item.queued_job_uuid,
                        job_ref_name=item.job_ref_name,
                        num_attempts=item.num_attempts,
                        submitted_at=proto_timestamp,
                        status=item.status,
                    )
                )
            return ListQueuedJobsResult(queued_jobs=response_list)

        @override
        async def VaccuumQueuedJobs(
            self, request: VaccuumQueuedJobsRequest, context: grpc_aio.ServicerContext
        ) -> VaccuumQueuedJobsResult:
            response_queue: asyncio.Queue[CommandVaccuumQueuedJobsResponse] = (
                asyncio.Queue()
            )
            await command_queue.put(
                CommandVaccuumQueuedJobs(response_queue=response_queue)
            )
            return VaccuumQueuedJobsResult()

        @override
        async def ProvisionWebhook(
            self, request: ProvisionWebhookRequest, context: grpc_aio.ServicerContext
        ) -> ProvisionWebhookResult:
            profile_name = await run_blocking_operation(
                operation=partial(provision_webhook, job_id=request.job_id)
            )
            if profile_name is None:
                await context.abort(
                    StatusCode.INVALID_ARGUMENT,
                    f"no Uncountable webhook job found with id {request.job_id}",
                )
            return ProvisionWebhookResult(profile_name=profile_name)

    add_CommandServerServicer_to_server(CommandServerHandler(), server)  # type: ignore[no-untyped-call]

    listen_addr = f"[::]:{get_local_admin_server_port()}"

    server.add_insecure_port(listen_addr)

    await server.start()
    await job_processes_exited.wait()
    await server.stop(COMMAND_SERVER_STOP_GRACE_SECS)
