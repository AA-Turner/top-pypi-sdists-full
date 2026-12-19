import json
from typing import override

from uncountable.integration.http_server import (
    GenericHttpRequest,
    GenericHttpResponse,
    HttpException,
)
from uncountable.integration.job import CustomHttpJob, register_job
from uncountable.types import job_definition_t

_EXPECTED_USER_ID = 1


@register_job
class HttpGetExample(CustomHttpJob):
    @staticmethod
    @override
    def validate_request(
        *,
        request: GenericHttpRequest,
        job_definition: job_definition_t.HttpJobDefinitionBase,  # ruff:ignore[unused-static-method-parameter]
        profile_meta: job_definition_t.ProfileMetadata,
    ) -> None:
        if (
            CustomHttpJob.get_validated_oauth_request_user_id(
                request=request, profile_metadata=profile_meta
            )
            != _EXPECTED_USER_ID
        ):
            raise HttpException(
                message="unauthorized; invalid oauth token", error_code=401
            )

    @staticmethod
    @override
    def handle_request(
        *,
        request: GenericHttpRequest,
        job_definition: job_definition_t.HttpJobDefinitionBase,  # ruff:ignore[unused-static-method-parameter]
        profile_meta: job_definition_t.ProfileMetadata,  # ruff:ignore[unused-static-method-parameter]
    ) -> GenericHttpResponse:
        return GenericHttpResponse(
            response=json.dumps(request.query_params),
            status_code=200,
            headers={"Content-Type": "application/json"},
        )
