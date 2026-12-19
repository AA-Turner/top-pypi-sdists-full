import base64
import os
from typing import Final, assert_never

import boto3
import flask
from botocore.exceptions import BotoCoreError, ClientError
from flask.typing import ResponseReturnValue
from opentelemetry.trace import get_current_span
from uncountable.core.environment import get_local_admin_server_port
from uncountable.integration.executors.script_executor import resolve_script_executor
from uncountable.integration.http_server import GenericHttpRequest, HttpException
from uncountable.integration.job import HttpJob
from uncountable.integration.job_queue import JobQueue
from uncountable.integration.queue_runner.command_server import (
    is_command_server_responsive,
)
from uncountable.integration.telemetry import Logger
from uncountable.types import job_definition_t
from werkzeug.exceptions import RequestEntityTooLarge

_AWS_CREDENTIALS_REQUIRED_ENV_NAME = "UNC_AWS_CREDENTIALS_REQUIRED"
REQUEST_BODY_SIZE_LIMIT_BYTES: Final = 32 * 1024 * 1024

HttpJobDefinition = (
    job_definition_t.CustomHttpJobDefinition
    | job_definition_t.WebhookJobDefinition
    | job_definition_t.UncountableWebhookJobDefinition
)


def _resolve_route_http_method(job: HttpJobDefinition) -> job_definition_t.HttpMethod:
    match job:
        case job_definition_t.CustomHttpJobDefinition():
            return job.http_method
        case (
            job_definition_t.WebhookJobDefinition()
            | job_definition_t.UncountableWebhookJobDefinition()
        ):
            return job_definition_t.HttpMethod.POST
        case _:
            assert_never(job)


def _request_source_attributes() -> dict[str, str]:
    source_values = {
        "net.peer.ip": flask.request.remote_addr,
        "http.user_agent": flask.request.headers.get("User-Agent"),
        "http.request.header.x_forwarded_for": flask.request.headers.get(
            "X-Forwarded-For"
        ),
        "http.request.header.traceparent": flask.request.headers.get("traceparent"),
    }
    return {key: value for key, value in source_values.items() if value is not None}


def _read_request_body() -> bytes:
    content_length = flask.request.content_length
    if content_length is not None and content_length >= REQUEST_BODY_SIZE_LIMIT_BYTES:
        raise HttpException.payload_too_large()
    try:
        body = flask.request.get_data()
    except RequestEntityTooLarge as exception:
        raise HttpException.payload_too_large() from exception
    if len(body) >= REQUEST_BODY_SIZE_LIMIT_BYTES:
        raise HttpException.payload_too_large()
    return body


def register_route(
    *,
    app: flask.Flask,
    server_logger: Logger,
    profile_meta: job_definition_t.ProfileMetadata,
    job: HttpJobDefinition,
    job_queue: JobQueue,
) -> None:
    route = f"/{profile_meta.name}/{job.id}"
    log_attributes = {
        "profile.name": profile_meta.name,
        "profile.base_url": profile_meta.base_url,
        "job.name": job.name,
        "job.id": job.id,
        "http.route": route,
    }

    def handle_request() -> ResponseReturnValue:
        method = flask.request.method
        url = flask.request.url
        request_attributes = {
            **log_attributes,
            "http.method": method,
            "http.url": url,
            **_request_source_attributes(),
        }
        with server_logger.push_scope(route):
            try:
                if not isinstance(job.executor, job_definition_t.JobExecutorScript):
                    raise HttpException.configuration_error(
                        message="[internal] http job must use a script executor"
                    )
                job_instance = resolve_script_executor(
                    executor=job.executor, profile_metadata=profile_meta
                )
                if not isinstance(job_instance, HttpJob):
                    raise HttpException.configuration_error(
                        message="[internal] http job must descend from HttpJob"
                    )
                http_request = GenericHttpRequest(
                    body_base64=base64.b64encode(_read_request_body()).decode(),
                    headers=dict(flask.request.headers),
                    query_params=flask.request.args.to_dict(flat=False),
                )
                job_instance.validate_request(
                    request=http_request, job_definition=job, profile_meta=profile_meta
                )
                http_response = job_instance.respond_to_request(
                    request=http_request,
                    job_definition=job,
                    profile_meta=profile_meta,
                    job_queue=job_queue,
                )

                return flask.make_response(
                    http_response.response,
                    http_response.status_code,
                    http_response.headers,
                )
            except HttpException as e:
                server_logger.log_exception(
                    e,
                    message=f"HTTP error on {method} {url}",
                    attributes=request_attributes,
                    severity=e.severity,
                )
                return e.make_error_response()
            except Exception as e:
                server_logger.log_exception(
                    e,
                    message=f"Unexpected error on {method} {url}",
                    attributes=request_attributes,
                )
                return HttpException.unknown_error().make_error_response()

    app.add_url_rule(
        route,
        endpoint=f"handle_request_{job.id}",
        view_func=handle_request,
        methods=[_resolve_route_http_method(job).value.upper()],
    )

    server_logger.log_debug(
        f"job {job.id} webhook registered at: {route}", attributes=log_attributes
    )


def _has_aws_credentials(*, server_logger: Logger) -> bool:
    try:
        boto3.client("sts").get_caller_identity()
    except (BotoCoreError, ClientError) as exception:
        server_logger.log_exception(exception, message="AWS credential check failed")
        return False
    return True


def _queue_runner_health() -> ResponseReturnValue:
    return (
        ("OK", 200)
        if is_command_server_responsive(port=get_local_admin_server_port())
        else ("", 503)
    )


def create_webhook_app(
    *, profiles: list[job_definition_t.ProfileMetadata], job_queue: JobQueue
) -> flask.Flask:
    app = flask.Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = REQUEST_BODY_SIZE_LIMIT_BYTES
    server_logger = Logger(get_current_span())
    aws_credentials_ready = os.environ.get(_AWS_CREDENTIALS_REQUIRED_ENV_NAME) != "true"
    if not aws_credentials_ready:
        aws_credentials_ready = _has_aws_credentials(server_logger=server_logger)

    def health() -> ResponseReturnValue:
        nonlocal aws_credentials_ready
        if not aws_credentials_ready:
            aws_credentials_ready = _has_aws_credentials(server_logger=server_logger)
        return ("OK", 200) if aws_credentials_ready else ("", 503)

    app.add_url_rule("/health", "health", health)
    app.add_url_rule(
        "/health/queue_runner", "queue_runner_health", _queue_runner_health
    )

    for profile_metadata in profiles:
        for job in profile_metadata.jobs:
            match job:
                case job_definition_t.CronJobDefinition():
                    continue
                case (
                    job_definition_t.CustomHttpJobDefinition()
                    | job_definition_t.WebhookJobDefinition()
                    | job_definition_t.UncountableWebhookJobDefinition()
                ):
                    register_route(
                        app=app,
                        server_logger=server_logger,
                        profile_meta=profile_metadata,
                        job=job,
                        job_queue=job_queue,
                    )
                case _:
                    assert_never(job)

    return app
