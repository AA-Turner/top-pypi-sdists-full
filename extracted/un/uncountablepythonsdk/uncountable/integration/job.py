import functools
import hmac
import typing
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import override

import simplejson

from pkgs.argument_parser import CachedParser
from pkgs.serialization_util import serialize_for_api
from unc.serialization import SerialType
from uncountable.core.async_batch import AsyncBatchProcessor
from uncountable.core.client import Client
from uncountable.core.file_upload import FileUpload
from uncountable.core.types import AuthDetailsOAuth
from uncountable.integration.http_server import (
    GenericHttpRequest,
    GenericHttpResponse,
    HttpException,
)
from uncountable.integration.job_queue import JobQueue
from uncountable.integration.request_context import extract_request_context
from uncountable.integration.secret_retrieval import retrieve_secret
from uncountable.integration.telemetry import JobLogger
from uncountable.integration.webhook_entity import (
    webhook_signature_key_retrieval,
)
from uncountable.types import (
    base_t,
    job_definition_t,
    queued_job_t,
    webhook_job_t,
)
from uncountable.types.job_definition_t import (
    HttpJobDefinitionBase,
    JobDefinition,
    JobResult,
    ProfileMetadata,
)


@dataclass(kw_only=True)
class JobArguments:
    job_definition: JobDefinition
    profile_metadata: ProfileMetadata
    client: Client
    batch_processor: AsyncBatchProcessor
    logger: JobLogger
    payload: base_t.JsonValue
    job_uuid: str


# only for compatibility:
CronJobArguments = JobArguments


class Job[PT](ABC):
    _unc_job_registered: bool = False

    @property
    @abstractmethod
    def payload_type(self) -> SerialType[PT]: ...

    @abstractmethod
    def run_outer(self, args: JobArguments) -> JobResult: ...

    @functools.cached_property
    def _cached_payload_parser(self) -> CachedParser[PT]:
        return CachedParser(self.payload_type)

    def get_payload(self, payload: base_t.JsonValue) -> PT:
        return self._cached_payload_parser.parse_storage(payload)


class CronJob(Job):
    @property
    @override
    def payload_type(self) -> type[None]:
        return type(None)

    @override
    def run_outer(self, args: JobArguments) -> JobResult:
        assert isinstance(args, CronJobArguments)
        return self.run(args)

    @abstractmethod
    def run(self, args: JobArguments) -> JobResult: ...


WPT = typing.TypeVar("WPT")


@dataclass(kw_only=True)
class WebhookResponse:
    pass


class _RequestValidatorClient(Client):
    def __init__(self, *, base_url: str, oauth_bearer_token: str):
        super().__init__(
            base_url=base_url,
            auth_details=AuthDetailsOAuth(refresh_token=""),
            config=None,
        )
        self._oauth_bearer_token = oauth_bearer_token

    @override
    def _get_oauth_bearer_token(self, *, oauth_details: AuthDetailsOAuth) -> str:
        return self._oauth_bearer_token


class HttpJob(ABC):
    @staticmethod
    @abstractmethod
    def validate_request(
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
    ) -> None:
        """
        Validate that the request is valid. If the request is invalid, raise an
        exception.
        """
        ...

    @abstractmethod
    def respond_to_request(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse: ...


class _CustomHttpJobBase(Job[GenericHttpRequest], HttpJob):
    @property
    @override
    def payload_type(self) -> type[GenericHttpRequest]:
        return GenericHttpRequest

    @staticmethod
    def get_validated_oauth_request_user_id(
        *, profile_metadata: ProfileMetadata, request: GenericHttpRequest
    ) -> base_t.ObjectId:
        token = request.headers.get("Authorization", "").replace("Bearer ", "")
        if token == "":
            raise HttpException(
                message="unauthorized; no bearer token in request", error_code=401
            )
        return (
            _RequestValidatorClient(
                base_url=profile_metadata.base_url,
                oauth_bearer_token=token,
            )
            .get_current_user_info()
            .user_id
        )

    @override
    def run_outer(self, args: JobArguments) -> JobResult:
        args.logger.log_warning(
            message=(
                f"Unexpected call to run_outer for {type(self).__name__}: "
                f"{args.job_definition.id}"
            )
        )
        return JobResult(success=False)


class CustomHttpJob(_CustomHttpJobBase):
    @staticmethod
    @abstractmethod
    def handle_request(
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
    ) -> GenericHttpResponse:
        """
        Handle the request synchronously on the single request worker, which also
        serves /health. To do work that waits on another service, subclass
        QueuedCustomHttpJob instead, so the queue runner does the work.
        """
        ...

    @override
    def respond_to_request(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse:
        return self.handle_request(
            request=request, job_definition=job_definition, profile_meta=profile_meta
        )


class SynchronousEnqueueHttpJob(_CustomHttpJobBase):
    @staticmethod
    @abstractmethod
    def handle_request(
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse: ...

    @override
    def respond_to_request(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse:
        return self.handle_request(
            request=request,
            job_definition=job_definition,
            profile_meta=profile_meta,
            job_queue=job_queue,
        )


def _resolve_webhook_signature_key(
    *,
    job_definition: job_definition_t.HttpJobDefinitionBase,
    profile_meta: ProfileMetadata,
) -> str:
    if isinstance(job_definition, job_definition_t.WebhookJobDefinition):
        return retrieve_secret(job_definition.signature_key_secret, profile_meta)
    if isinstance(job_definition, job_definition_t.UncountableWebhookJobDefinition):
        return retrieve_secret(
            webhook_signature_key_retrieval(job_id=job_definition.id),
            profile_meta,
        )
    raise HttpException.configuration_error(
        message=(
            "[internal] non-webhook job definition passed to webhook validation: "
            f"{profile_meta.name}/{job_definition.id}"
        )
    )


class WebhookJob[WPT](Job[webhook_job_t.WebhookEventPayload], HttpJob):
    @property
    @override
    def payload_type(self) -> type[webhook_job_t.WebhookEventPayload]:
        return webhook_job_t.WebhookEventPayload

    @property
    @abstractmethod
    def webhook_payload_type(self) -> type[WPT]: ...

    @staticmethod
    @override
    def validate_request(
        *,
        request: GenericHttpRequest,
        job_definition: job_definition_t.HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
    ) -> None:
        signature_key = _resolve_webhook_signature_key(
            job_definition=job_definition, profile_meta=profile_meta
        )
        passed_signature = request.headers.get("Uncountable-Webhook-Signature")
        if passed_signature is None:
            raise HttpException.no_signature_passed()

        request_body_signature = hmac.new(
            signature_key.encode("utf-8"), msg=request.body_bytes, digestmod="sha256"
        ).hexdigest()

        if not hmac.compare_digest(request_body_signature, passed_signature):
            raise HttpException.payload_failed_signature()

    @typing.override
    def respond_to_request(
        self,
        *,
        request: GenericHttpRequest,
        job_definition: HttpJobDefinitionBase,
        profile_meta: ProfileMetadata,
        job_queue: JobQueue,
    ) -> GenericHttpResponse:
        try:
            request_body = simplejson.loads(request.body_text)
            webhook_payload = typing.cast(base_t.JsonValue, request_body)
        except (simplejson.JSONDecodeError, ValueError) as e:
            raise HttpException.body_parse_error() from e

        request_context = extract_request_context(headers=request.headers)

        job_queue.enqueue(
            job_ref_name=job_definition.id,
            payload=queued_job_t.QueuedJobPayload(
                invocation_context=queued_job_t.InvocationContextWebhook(
                    webhook_payload=webhook_payload,
                    request_context=request_context,
                )
            ),
        )

        return GenericHttpResponse(
            response=simplejson.dumps(serialize_for_api(WebhookResponse())),
            status_code=200,
        )

    @override
    def run_outer(self, args: JobArguments) -> JobResult:
        webhook_body = self.get_payload(args.payload)
        inner_payload = CachedParser(self.webhook_payload_type).parse_api(
            webhook_body.data
        )
        return self.run(args, inner_payload)

    @abstractmethod
    def run(self, args: JobArguments, payload: WPT) -> JobResult: ...


def register_job(cls: type[Job]) -> type[Job]:
    cls._unc_job_registered = True
    return cls


class RunsheetWebhookJob(WebhookJob[webhook_job_t.RunsheetWebhookPayload]):
    @property
    @override
    def webhook_payload_type(self) -> type:
        return webhook_job_t.RunsheetWebhookPayload

    @abstractmethod
    def build_runsheet(
        self,
        *,
        args: JobArguments,
        payload: webhook_job_t.RunsheetWebhookPayload,
    ) -> FileUpload: ...

    @override
    def run(
        self, args: JobArguments, payload: webhook_job_t.RunsheetWebhookPayload
    ) -> JobResult:
        runsheet = self.build_runsheet(args=args, payload=payload)

        files = args.client.upload_files(file_uploads=[runsheet])
        args.client.complete_async_upload(
            async_job_id=payload.async_job_id, file_id=files[0].file_id
        )

        return JobResult(
            success=True,
        )
