from abc import abstractmethod
from http import HTTPStatus
from typing import final, override

from pkgs.serialization_util import (
    convert_decimals_to_strings,
    serialize_for_storage,
)
from uncountable.integration.http_server import GenericHttpRequest, GenericHttpResponse
from uncountable.integration.job import HttpJob, Job, JobArguments
from uncountable.integration.job_queue import JobQueue
from uncountable.integration.request_context import extract_request_context
from uncountable.types import job_definition_t, queued_job_t

QUEUED_RESPONSE = "QUEUED"


class QueuedCustomHttpJob[PT](Job[PT], HttpJob):
    @abstractmethod
    def parse_request(self, *, request: GenericHttpRequest) -> PT: ...

    @abstractmethod
    def run(self, args: JobArguments, payload: PT) -> job_definition_t.JobResult: ...

    def immediate_response(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: job_definition_t.HttpJobDefinitionBase,
        profile_meta: job_definition_t.ProfileMetadata,
    ) -> GenericHttpResponse | None:
        _ = request
        _ = job_definition
        _ = profile_meta
        return None

    def payloads_to_enqueue(self, *, request: GenericHttpRequest) -> tuple[PT, ...]:
        return (self.parse_request(request=request),)

    @final
    @override
    def respond_to_request(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: job_definition_t.HttpJobDefinitionBase,
        profile_meta: job_definition_t.ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse:
        immediate_response = self.immediate_response(
            request=request,
            job_definition=job_definition,
            profile_meta=profile_meta,
        )
        if immediate_response is not None:
            return immediate_response

        _ = profile_meta
        request_context = extract_request_context(headers=request.headers)
        job_queue.enqueue_many(
            job_ref_name=job_definition.id,
            payloads=tuple(
                queued_job_t.QueuedJobPayload(
                    invocation_context=queued_job_t.InvocationContextWebhook(
                        webhook_payload=convert_decimals_to_strings(
                            serialize_for_storage(parsed_payload)
                        ),
                        request_context=request_context,
                    )
                )
                for parsed_payload in self.payloads_to_enqueue(request=request)
            ),
        )
        return GenericHttpResponse(response=QUEUED_RESPONSE, status_code=HTTPStatus.OK)

    @final
    @override
    def run_outer(self, args: JobArguments) -> job_definition_t.JobResult:
        return self.run(args, self.get_payload(args.payload))
