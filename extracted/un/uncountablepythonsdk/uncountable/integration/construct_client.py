from collections.abc import Callable
from typing import assert_never

from uncountable.core import AuthDetailsApiKey, Client
from uncountable.core.client import ClientConfig
from uncountable.core.types import AuthDetailsAll, AuthDetailsOAuth
from uncountable.integration.secret_retrieval.basic_secret import (
    clear_basic_secret_retrieval_cache,
    preload_basic_secret_retrieval,
    retrieve_basic_secret,
)
from uncountable.integration.telemetry import Logger
from uncountable.types import auth_retrieval_t
from uncountable.types.client_config_t import RequestContext
from uncountable.types.job_definition_t import (
    ProfileMetadata,
)


def _construct_auth_details(profile_meta: ProfileMetadata) -> AuthDetailsAll:
    match profile_meta.auth_retrieval:
        case auth_retrieval_t.AuthRetrievalOAuth():
            refresh_token = retrieve_basic_secret(
                profile_meta.auth_retrieval.refresh_token_secret,
                profile_metadata=profile_meta,
            )
            return AuthDetailsOAuth(refresh_token=refresh_token)
        case auth_retrieval_t.AuthRetrievalBasic():
            api_id = retrieve_basic_secret(
                profile_meta.auth_retrieval.api_id_secret, profile_metadata=profile_meta
            )
            api_key = retrieve_basic_secret(
                profile_meta.auth_retrieval.api_key_secret,
                profile_metadata=profile_meta,
            )

            return AuthDetailsApiKey(api_id=api_id, api_secret_key=api_key)


def preload_auth_secret_retrievals(*, profile_meta: ProfileMetadata) -> None:
    match profile_meta.auth_retrieval:
        case auth_retrieval_t.AuthRetrievalOAuth():
            preload_basic_secret_retrieval(
                secret_retrieval=profile_meta.auth_retrieval.refresh_token_secret
            )
        case auth_retrieval_t.AuthRetrievalBasic():
            preload_basic_secret_retrieval(
                secret_retrieval=profile_meta.auth_retrieval.api_id_secret
            )
            preload_basic_secret_retrieval(
                secret_retrieval=profile_meta.auth_retrieval.api_key_secret
            )
        case _:
            assert_never(profile_meta.auth_retrieval)


def _construct_auth_details_refresh(
    *,
    profile_meta: ProfileMetadata,
) -> Callable[[], AuthDetailsAll] | None:
    match profile_meta.auth_retrieval:
        case auth_retrieval_t.AuthRetrievalBasic() as auth_retrieval:

            def refresh_auth_details() -> AuthDetailsAll:
                clear_basic_secret_retrieval_cache(
                    auth_retrieval.api_id_secret,
                    auth_retrieval.api_key_secret,
                )
                return _construct_auth_details(profile_meta)

            return refresh_auth_details
        case auth_retrieval_t.AuthRetrievalOAuth():
            return None
        case _:
            assert_never(profile_meta.auth_retrieval)


def construct_uncountable_client(
    profile_meta: ProfileMetadata,
    logger: Logger,
    *,
    request_context: RequestContext | None = None,
    headers: dict[str, str] | None = None,
    read_attempt_timeout_secs: int | None = None,
) -> Client:
    extra_headers = {}
    allow_insecure_tls = False
    if profile_meta.client_options is not None:
        extra_headers.update(profile_meta.client_options.extra_headers or {})
        allow_insecure_tls = profile_meta.client_options.allow_insecure_tls

    extra_headers.update(headers or {})

    return Client(
        base_url=profile_meta.base_url,
        auth_details=_construct_auth_details(profile_meta),
        config=ClientConfig(
            allow_insecure_tls=allow_insecure_tls,
            extra_headers=extra_headers,
            logger=logger,
            request_context=request_context,
            read_attempt_timeout_secs=read_attempt_timeout_secs,
            auth_details_refresh=_construct_auth_details_refresh(
                profile_meta=profile_meta
            ),
        ),
        app_base_url=profile_meta.app_base_url,
    )
