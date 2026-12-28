from collections.abc import AsyncGenerator, Generator
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timezone

import grpc
import grpc.aio as grpc_aio
import simplejson as json
from google.protobuf.timestamp_pb2 import Timestamp

from pkgs.argument_parser import CachedParser
from pkgs.serialization_util import serialize_for_api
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
from uncountable.integration.queue_runner.command_server.types import (
    CommandCancelJobStatus,
    CommandServerBadResponse,
    CommandServerTimeout,
)
from uncountable.types import queued_job_t

from .protocol.command_server_pb2_grpc import CommandServerStub

_LOCAL_RPC_HOST = "localhost"
_DEFAULT_MESSAGE_TIMEOUT_SECS = 2
_ENQUEUE_JOB_TIMEOUT_SECS = 10
_PROVISION_WEBHOOK_TIMEOUT_SECS = 30

queued_job_payload_parser = CachedParser(queued_job_t.QueuedJobPayload)


@contextmanager
def command_server_connection(
    *, host: str, port: int
) -> Generator[CommandServerStub, None, None]:
    try:
        with grpc.insecure_channel(f"{host}:{port}") as channel:
            yield CommandServerStub(channel)  # type: ignore[no-untyped-call]
    except grpc._channel._InactiveRpcError as e:
        raise CommandServerTimeout() from e


@asynccontextmanager
async def command_server_connection_async(
    *, host: str, port: int
) -> AsyncGenerator[CommandServerStub, None]:
    try:
        async with grpc_aio.insecure_channel(f"{host}:{port}") as channel:
            yield CommandServerStub(channel)  # type: ignore[no-untyped-call]
    except grpc_aio.AioRpcError as e:
        raise CommandServerTimeout() from e


def _create_enqueue_job_request(
    *, job_ref_name: str, payload: queued_job_t.QueuedJobPayload
) -> EnqueueJobRequest:
    return EnqueueJobRequest(
        job_ref_name=job_ref_name,
        serialized_payload=json.dumps(serialize_for_api(payload)),
    )


def _get_queued_job_uuid(*, response: object) -> str:
    assert isinstance(response, EnqueueJobResult)
    if not response.successfully_queued:
        raise CommandServerBadResponse("queue operation was not successful")

    return response.queued_job_uuid


def send_job_queue_message(
    *,
    job_ref_name: str,
    payload: queued_job_t.QueuedJobPayload,
    host: str = _LOCAL_RPC_HOST,
    port: int,
) -> str:
    with command_server_connection(host=host, port=port) as stub:
        request = _create_enqueue_job_request(
            job_ref_name=job_ref_name, payload=payload
        )
        response = stub.EnqueueJob(request, timeout=_ENQUEUE_JOB_TIMEOUT_SECS)
        return _get_queued_job_uuid(response=response)


async def send_job_queue_message_async(
    *,
    job_ref_name: str,
    payload: queued_job_t.QueuedJobPayload,
    host: str = _LOCAL_RPC_HOST,
    port: int,
) -> str:
    async with command_server_connection_async(host=host, port=port) as stub:
        request = _create_enqueue_job_request(
            job_ref_name=job_ref_name, payload=payload
        )
        response = await stub.EnqueueJob(request, timeout=_ENQUEUE_JOB_TIMEOUT_SECS)
        return _get_queued_job_uuid(response=response)


def send_job_cancellation_message(
    *, queued_job_uuid: str, host: str = _LOCAL_RPC_HOST, port: int
) -> CommandCancelJobStatus:
    with command_server_connection(host=host, port=port) as stub:
        request = CancelJobRequest(job_uuid=queued_job_uuid)

        response = stub.CancelJob(request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS)

        assert isinstance(response, CancelJobResult)
        match response.status:
            case CancelJobStatus.NO_JOB_FOUND:
                return CommandCancelJobStatus.NO_JOB_FOUND
            case CancelJobStatus.CANCELLED_WITH_RESTART:
                return CommandCancelJobStatus.CANCELLED_WITH_RESTART
            case CancelJobStatus.CANCELLED_QUEUED:
                return CommandCancelJobStatus.CANCELLED_QUEUED
            case CancelJobStatus.CANCELLED_IN_PROGRESS:
                return CommandCancelJobStatus.CANCELLED_IN_PROGRESS
            case CancelJobStatus.JOB_ALREADY_COMPLETED:
                return CommandCancelJobStatus.JOB_ALREADY_COMPLETED
            case _:
                raise CommandServerBadResponse(f"unknown status: {response.status}")


def send_retry_job_message(
    *,
    job_uuid: str,
    host: str = _LOCAL_RPC_HOST,
    port: int,
) -> str:
    with command_server_connection(host=host, port=port) as stub:
        request = RetryJobRequest(uuid=job_uuid)

        try:
            response = stub.RetryJob(request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS)
            assert isinstance(response, RetryJobResult)
            if not response.successfully_queued:
                raise CommandServerBadResponse("queue operation was not successful")
        except grpc.RpcError as e:
            raise ValueError(e.details()) from e
        else:
            return response.queued_job_uuid


def send_get_queued_job_message(
    *, queued_job_uuid: str, host: str = _LOCAL_RPC_HOST, port: int
) -> queued_job_t.QueuedJob | None:
    with command_server_connection(host=host, port=port) as stub:
        request = GetQueuedJobRequest(uuid=queued_job_uuid)

        try:
            response = stub.GetQueuedJob(request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS)
        except grpc.RpcError as e:
            raise ValueError(e.details()) from e

        assert isinstance(response, GetQueuedJobResult)
        if not response.HasField("queued_job"):
            return None
        return queued_job_t.QueuedJob(
            queued_job_uuid=response.queued_job.uuid,
            job_ref_name=response.queued_job.job_ref_name,
            status=queued_job_t.JobStatus(response.queued_job.status),
            num_attempts=response.queued_job.num_attempts,
            submitted_at=response.queued_job.submitted_at.ToDatetime(
                tzinfo=timezone.utc
            ),
            payload=queued_job_payload_parser.parse_api(
                json.loads(response.queued_job.serialized_payload)
            ),
        )


def check_health(*, host: str = _LOCAL_RPC_HOST, port: int) -> bool:
    with command_server_connection(host=host, port=port) as stub:
        request = CheckHealthRequest()

        response = stub.CheckHealth(request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS)

        assert isinstance(response, CheckHealthResult)

        return response.success


def is_command_server_responsive(*, host: str = _LOCAL_RPC_HOST, port: int) -> bool:
    try:
        return check_health(host=host, port=port)
    except CommandServerTimeout:
        return False


def send_list_queued_jobs_message(
    *,
    status: queued_job_t.JobStatus | None,
    offset: int,
    limit: int,
    job_ref_name: str | None = None,
    submitted_from: datetime | None = None,
    submitted_to: datetime | None = None,
    host: str = _LOCAL_RPC_HOST,
    port: int,
) -> list[ListQueuedJobsResult.ListQueuedJobsResultItem]:
    with command_server_connection(host=host, port=port) as stub:
        request = ListQueuedJobsRequest(
            offset=offset,
            limit=limit,
            status=status,
            job_ref_name=job_ref_name or "",
        )

        if submitted_from is not None:
            proto_submitted_from = Timestamp()
            proto_submitted_from.FromDatetime(submitted_from)
            request.submitted_from.CopyFrom(proto_submitted_from)
        if submitted_to is not None:
            proto_submitted_to = Timestamp()
            proto_submitted_to.FromDatetime(submitted_to)
            request.submitted_to.CopyFrom(proto_submitted_to)

        try:
            response = stub.ListQueuedJobs(
                request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS
            )
        except grpc.RpcError as e:
            raise ValueError(e.details()) from e

        assert isinstance(response, ListQueuedJobsResult)
        return list(response.queued_jobs)


async def send_vaccuum_queued_jobs_message_async(
    *, host: str = _LOCAL_RPC_HOST, port: int
) -> None:
    async with command_server_connection_async(host=host, port=port) as stub:
        request = VaccuumQueuedJobsRequest()

        try:
            response = await stub.VaccuumQueuedJobs(
                request, timeout=_DEFAULT_MESSAGE_TIMEOUT_SECS
            )
        except grpc_aio.AioRpcError as e:
            raise ValueError(e.details()) from e

        assert isinstance(response, VaccuumQueuedJobsResult)
        return


def send_provision_webhook_message(
    *, job_id: str, host: str = _LOCAL_RPC_HOST, port: int
) -> str:
    with command_server_connection(host=host, port=port) as stub:
        request = ProvisionWebhookRequest(job_id=job_id)

        try:
            response = stub.ProvisionWebhook(
                request, timeout=_PROVISION_WEBHOOK_TIMEOUT_SECS
            )
        except grpc.RpcError as e:
            raise ValueError(e.details()) from e

        assert isinstance(response, ProvisionWebhookResult)
        return response.profile_name
