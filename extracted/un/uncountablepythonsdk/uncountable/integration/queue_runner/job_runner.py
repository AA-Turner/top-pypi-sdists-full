import typing
from dataclasses import dataclass

from opentelemetry.trace import Span

from uncountable.core.async_batch import AsyncBatchProcessor
from uncountable.integration.construct_client import construct_uncountable_client
from uncountable.integration.executors.executors import execute_job
from uncountable.integration.job import JobArguments
from uncountable.integration.queue_runner.job_memory_limit import (
    apply_job_memory_limit,
)
from uncountable.integration.scan_profiles import load_profiles
from uncountable.integration.telemetry import JobLogger, get_otel_tracer
from uncountable.types import (
    base_t,
    client_config_t,
    job_definition_t,
    queued_job_t,
    request_headers_t,
)


@dataclass(kw_only=True)
class RegisteredJobDetails:
    profile_metadata: job_definition_t.ProfileMetadata
    job_definition: job_definition_t.JobDefinition


def get_registered_job_details(job_ref_name: str) -> RegisteredJobDetails:
    profiles = load_profiles()
    for profile_metadata in profiles:
        for job_definition in profile_metadata.jobs:
            if job_definition.id == job_ref_name:
                return RegisteredJobDetails(
                    profile_metadata=profile_metadata,
                    job_definition=job_definition,
                )
    raise Exception(f"profile not found for job {job_ref_name}")


def build_job_logger(
    *,
    span: Span,
    queued_job: queued_job_t.QueuedJob,
    job_details: RegisteredJobDetails,
) -> JobLogger:
    return JobLogger(
        base_span=span,
        profile_metadata=job_details.profile_metadata,
        job_definition=job_details.job_definition,
        queued_job_uuid=queued_job.queued_job_uuid,
        submitted_at=queued_job.submitted_at,
    )


def _resolve_queued_job_payload(queued_job: queued_job_t.QueuedJob) -> base_t.JsonValue:
    match queued_job.payload.invocation_context:
        case (
            queued_job_t.InvocationContextCron()
            | queued_job_t.InvocationContextManual()
        ):
            return None
        case queued_job_t.InvocationContextWebhook():
            return queued_job.payload.invocation_context.webhook_payload
        case _:
            typing.assert_never(queued_job.payload.invocation_context)


def _resolve_queued_job_request_context(
    queued_job: queued_job_t.QueuedJob,
) -> client_config_t.RequestContext | None:
    match queued_job.payload.invocation_context:
        case queued_job_t.InvocationContextWebhook():
            return queued_job.payload.invocation_context.request_context
        case (
            queued_job_t.InvocationContextCron()
            | queued_job_t.InvocationContextManual()
        ):
            return None
        case _:
            typing.assert_never(queued_job.payload.invocation_context)


def run_queued_job(
    queued_job: queued_job_t.QueuedJob,
) -> job_definition_t.JobResult:
    with get_otel_tracer().start_as_current_span(
        name=f"run_queued_job: {queued_job.job_ref_name}"
    ) as span:
        apply_job_memory_limit()

        job_details = get_registered_job_details(queued_job.job_ref_name)
        job_logger = build_job_logger(
            span=span, queued_job=queued_job, job_details=job_details
        )
        with job_logger.resource_tracking():
            try:
                request_context = _resolve_queued_job_request_context(queued_job)
                client = construct_uncountable_client(
                    profile_meta=job_details.profile_metadata,
                    logger=job_logger,
                    request_context=request_context,
                    headers={
                        request_headers_t.IntegrationServerHeaders.JOB_UUID: queued_job.queued_job_uuid,
                        request_headers_t.IntegrationServerHeaders.JOB_ID: job_details.job_definition.id,
                        request_headers_t.IntegrationServerHeaders.JOB_NAME: job_details.job_definition.name,
                    },
                )
                batch_processor = AsyncBatchProcessor(client=client)

                payload = _resolve_queued_job_payload(queued_job)

                args = JobArguments(
                    job_definition=job_details.job_definition,
                    client=client,
                    batch_processor=batch_processor,
                    profile_metadata=job_details.profile_metadata,
                    logger=job_logger,
                    payload=payload,
                    job_uuid=queued_job.queued_job_uuid,
                )

                return execute_job(
                    args=args,
                    profile_metadata=job_details.profile_metadata,
                    job_definition=job_details.job_definition,
                )
            except BaseException as e:
                job_logger.log_exception(e, attributes={"error.kind": type(e).__name__})
                return job_definition_t.JobResult(success=False)
