"""Anthropic's Messages API as Google Vertex AI and Amazon Bedrock serve it.

Both clouds take the Anthropic request body and stream Anthropic's events, so their providers
extend `AnthropicCompletionProvider` and change only where a request goes and how it is
authorized. Neither is sent Anthropic's betas, which a cloud refuses when it does not know one.

A host's credential for the provider (`PerProviderCredentials`) authorizes its requests, as
the CLI's app server resolves Vertex AI and Bedrock credentials on the local runtime: Vertex AI
sends its token as a bearer, Bedrock as its API key. Without one, each provider reads the
environment, as the local runtime does: Vertex AI Google Application Default Credentials (or a
named token variable), Bedrock a named key variable or the AWS variables.
"""

import asyncio
import importlib
import os
import re
import threading
from collections.abc import AsyncGenerator, Generator, Mapping
from datetime import UTC, datetime
from typing import Annotated, Any, ClassVar, Literal, Required, Self, TypedDict, Unpack
from urllib.parse import quote, urlsplit

import httpx
from pydantic import ConfigDict, Field, StringConstraints, model_validator

from ....session_values import EXPERIMENTAL
from ...http import shown_origin
from ...http_pool import HttpTransportPool
from ...model import RuntimeModel
from ..credentials import ProviderCredentialProvider
from ..model_facts import ModelFactSettings
from ..models import CompletionError, CompletionFailure
from ..profile import (
    AdapterCapabilities,
    ReasoningSetting,
    ReasoningSupport,
)
from ..retry import RetryConfig
from ._sigv4 import AwsCredentials, sign_request
from .anthropic import (
    _ANTHROPIC_API_VERSION,
    AnthropicCompletionConfig,
    AnthropicCompletionProvider,
    _CacheTTL,
)

# The Vertex AI version of the Anthropic API, sent in the body in place of the header.
_VERTEX_ANTHROPIC_VERSION = "vertex-2023-10-16"
# Signed besides Host and the X-Amz headers; a proxy may rewrite the others.
_BEDROCK_SIGNED_HEADERS = ("content-type", "anthropic-version")

# A cloud region, location or project ID.
_NAME = r"^[a-z0-9][a-z0-9-]*$"
# A regional Bedrock endpoint, which names its region and serves the Messages API under
# `/anthropic` only. Copied from the local runtime's `_bedrock.py` (`_REGIONAL_HOST`,
# `bedrock_base_url`, `bedrock_region`): a fix goes in both.
_BEDROCK_REGIONAL_HOST = re.compile(r"^bedrock-runtime(?:-fips)?\.([a-z0-9-]+)\.amazonaws\.com$")
_BEDROCK_MESSAGES_PATH = "/anthropic"
# The locations whose host is not `<region>-aiplatform.googleapis.com`: the global endpoint and the
# `us` and `eu` multi-region endpoints
# (https://docs.cloud.google.com/vertex-ai/generative-ai/docs/partner-models/use-partner-models).
# The local runtime's `build_vertex_base_url` (`_vertex.py`) and Mistral's foundry proxy also build
# Vertex AI hosts: a change to this table goes in all three.
_VERTEX_LOCATION_HOSTS = {
    "global": "aiplatform.googleapis.com",
    "us": "aiplatform.us.rep.googleapis.com",
    "eu": "aiplatform.eu.rep.googleapis.com",
}


class _CloudAnthropicSettings(RuntimeModel, ModelFactSettings):
    """The Messages API settings both clouds take, as `AnthropicCompletionConfig` names them."""

    adapter_capabilities: ClassVar[AdapterCapabilities] = (
        AnthropicCompletionConfig.adapter_capabilities
    )

    base_url: Annotated[str, StringConstraints(strip_whitespace=True)] | None = None
    max_tokens: Annotated[int | None, Field(gt=0)] = None
    thinking: str | None = None
    cache_ttl: _CacheTTL = Field(default="5m", exclude_if=lambda value: value == "5m")
    response_format: dict[str, object] | None = None
    retry: RetryConfig = Field(default_factory=RetryConfig)

    def configured_reasoning(self) -> str | None:
        return self.thinking

    def with_reasoning(self, setting: str) -> Self:
        """Copy with standard reasoning `setting` written; inverse of `configured_reasoning`."""
        return self.model_copy(deep=True, update={"thinking": setting})

    def pinned_max_tokens(self) -> int | None:
        return self.max_tokens


class VertexAnthropicCompletionConfig(_CloudAnthropicSettings):
    """Serializable parameters of Anthropic models on Google Vertex AI.

    Authorized by a Google OAuth access token from Google Application Default Credentials (for
    example `gcloud auth application-default login`, or a service account on Google Cloud),
    refreshed when it expires, as the local runtime does; this needs `google-auth[requests]`
    installed, as the CLI does. `access_token_env_var` instead names a variable whose token is
    read at each call and never refreshed, such as the output of
    `gcloud auth print-access-token`.
    A host's credential for the provider, when the host gives one, is sent as the bearer in place
    of both.
    `base_url` replaces the location's endpoint, such as a private endpoint or a proxy.
    This model is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    type: Literal["vertex_anthropic"] = "vertex_anthropic"
    # The Vertex AI model ID, such as `claude-sonnet-4-5@20250929`.
    model: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    # Both name the request's host and path, so they take only the characters Google's IDs use.
    project_id: Annotated[str, StringConstraints(pattern=_NAME)]
    # A Vertex AI location: a region such as `us-east5`, `global`, or the `us` or `eu` multi-region.
    region: Annotated[str, StringConstraints(pattern=_NAME)]
    # The variable that holds an access token; None uses Application Default Credentials.
    access_token_env_var: Annotated[str, StringConstraints(min_length=1)] | None = None


class BedrockAnthropicCompletionConfig(_CloudAnthropicSettings):
    """Serializable parameters of Anthropic models on Amazon Bedrock's Messages API.

    Authorized by a Bedrock API key read from `api_key_env_var` when the config names one, and
    a call fails when that variable is unset; else by AWS credentials from `AWS_ACCESS_KEY_ID`,
    `AWS_SECRET_ACCESS_KEY` and `AWS_SESSION_TOKEN`, which sign each request (Signature
    Version 4) for `region`. A host's credential for the provider, when the host gives one, is
    sent as the API key in place of both.
    `base_url` replaces `https://bedrock-runtime.<region>.amazonaws.com/anthropic`, such as a VPC
    endpoint, and keeps its `/anthropic` path: requests go to `<base_url>/v1/messages`.
    This model is experimental: a minor release can change it without a compatibility path.
    """

    model_config = ConfigDict(json_schema_extra=EXPERIMENTAL)

    type: Literal["bedrock_anthropic"] = "bedrock_anthropic"
    # A Bedrock model or inference profile ID, such as `eu.anthropic.claude-sonnet-4-5`.
    model: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    # Names the request's host and its signing scope.
    region: Annotated[str, StringConstraints(pattern=_NAME)]
    api_key_env_var: str | None = None

    @model_validator(mode="after")
    def _regional_endpoint_matches(self) -> Self:
        """Refuse a regional `base_url` without the Messages path or for another region, which
        Bedrock would answer with a 404 or a 403 that does not say why."""
        if self.base_url is None:
            return self
        parts = urlsplit(self.base_url)
        match = _BEDROCK_REGIONAL_HOST.match(parts.hostname or "")
        if match is None:
            return self
        # The URL by its origin only: its user part or query may hold a key.
        endpoint = shown_origin(self.base_url)
        if parts.path.rstrip("/") != _BEDROCK_MESSAGES_PATH:
            raise ValueError(
                f"base_url {endpoint} is a regional Bedrock endpoint without the "
                f"{_BEDROCK_MESSAGES_PATH} path, where Bedrock serves the Messages API"
            )
        if match.group(1) != self.region:
            raise ValueError(
                f"region does not match the {match.group(1)!r} region of "
                f"base_url {endpoint}; requests would be signed for the wrong region"
            )
        return self


class _HeaderAuth(httpx.Auth):
    """Sets fixed headers on each request, such as a bearer token or an API key."""

    def __init__(self, headers: Mapping[str, str]) -> None:
        self._headers = dict(headers)

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response]:
        request.headers.update(self._headers)
        yield request


class _SigV4Auth(httpx.Auth):
    """Signs each request, so each attempt, with AWS credentials just before it is sent."""

    requires_request_body = True

    def __init__(self, credentials: AwsCredentials, *, region: str) -> None:
        self._credentials = credentials
        self._region = region

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response]:
        request.headers.update(
            sign_request(
                method=request.method,
                url=str(request.url),
                headers=request.headers.items(),
                body=request.content,
                credentials=self._credentials,
                region=self._region,
                service="bedrock",
                now=datetime.now(UTC),
                signed_headers=_BEDROCK_SIGNED_HEADERS,
            )
        )
        yield request


class _GoogleCredentials:
    """Google Application Default Credentials for Vertex AI, found once per process and
    refreshed when their token expires, as the local runtime's `VertexCredentials` does."""

    def __init__(self) -> None:
        self._credentials: Any = None
        self._lock = threading.Lock()

    def access_token(self) -> str:
        """The current token; blocking, since finding or refreshing it may call Google."""
        try:
            # Not a dependency of this package (the CLI installs it), so imported only when a
            # Vertex call needs it.
            google_auth = importlib.import_module("google.auth")
            google_errors = importlib.import_module("google.auth.exceptions")
            google_requests = importlib.import_module("google.auth.transport.requests")
        except ImportError as error:
            raise _missing_credential(
                "Vertex AI needs google-auth for Application Default Credentials: install "
                "google-auth[requests], or set access_token_env_var."
            ) from error
        with self._lock:
            try:
                if self._credentials is None:
                    self._credentials, _ = google_auth.default(
                        scopes=["https://www.googleapis.com/auth/cloud-platform"]
                    )
                if not self._credentials.valid:
                    self._credentials.refresh(google_requests.Request())
            except google_errors.GoogleAuthError as error:
                if isinstance(error, google_errors.TransportError) or error.retryable:
                    # Google could not be reached: a later attempt may succeed.
                    raise CompletionError(
                        CompletionFailure(
                            kind="provider",
                            message=f"Could not reach Google for a Vertex AI token: {error}",
                            retryable=True,
                        )
                    ) from error
                raise _missing_credential(
                    f"No Google credentials for Vertex AI: {error}"
                ) from error
            token = self._credentials.token
        if not isinstance(token, str) or not token:
            raise _missing_credential("Google credentials for Vertex AI gave no access token.")
        return token


# Process-wide, so the token is found and refreshed once rather than on every call.
_GOOGLE_CREDENTIALS = _GoogleCredentials()


class _GoogleAuth(httpx.Auth):
    """Sends a Google access token, refreshed when expired, on each attempt."""

    def auth_flow(self, request: httpx.Request) -> Generator[httpx.Request, httpx.Response]:
        request.headers["Authorization"] = f"Bearer {_GOOGLE_CREDENTIALS.access_token()}"
        yield request

    async def async_auth_flow(
        self, request: httpx.Request
    ) -> AsyncGenerator[httpx.Request, httpx.Response]:
        # A refresh calls Google over blocking HTTP, so it runs off the event loop.
        token = await asyncio.to_thread(_GOOGLE_CREDENTIALS.access_token)
        request.headers["Authorization"] = f"Bearer {token}"
        yield request


class _MessagesProviderArgs(TypedDict, total=False):
    """The `AnthropicCompletionProvider` arguments a cloud provider passes on as they are."""

    model: Required[str]
    timeout: float
    max_tokens: int
    reasoning: ReasoningSetting | None
    reasoning_support: ReasoningSupport | None
    client: httpx.AsyncClient | None
    retry: RetryConfig | None
    cache_ttl: _CacheTTL
    http_transport_pool: HttpTransportPool | None
    credentials: ProviderCredentialProvider | None


class _CloudAnthropicProvider(AnthropicCompletionProvider):
    """The Messages API on a cloud: no betas, and requests authorized per call."""

    _SENDS_BETAS: ClassVar[bool] = False

    def __init__(self, *, base_url: str, **kwargs: Unpack[_MessagesProviderArgs]) -> None:
        super().__init__(api_key="", base_url=base_url, **kwargs)

    def _client_headers(self) -> dict[str, str]:
        return {"anthropic-version": _ANTHROPIC_API_VERSION, "Content-Type": "application/json"}


def _env(name: str) -> str | None:
    """The stripped value of the variable `name`, or None when it is unset or blank: a value
    pasted with a trailing newline cannot go in a header, as the other providers' keys."""
    return os.environ.get(name, "").strip() or None


def _missing_credential(message: str) -> CompletionError:
    # No provider answered: the 401 is set here so the failure maps to `completion_unauthorized`,
    # as a provider's refusal of a missing credential would.
    return CompletionError(
        CompletionFailure(kind="provider", message=message, retryable=False, status_code=401)
    )


class VertexAnthropicCompletionProvider(_CloudAnthropicProvider):
    """Anthropic models on Google Vertex AI (`streamRawPredict`)."""

    def __init__(
        self,
        *,
        project_id: str,
        region: str,
        access_token_env_var: str | None = None,
        base_url: str | None = None,
        **kwargs: Unpack[_MessagesProviderArgs],
    ) -> None:
        location_host = _VERTEX_LOCATION_HOSTS.get(region, f"{region}-aiplatform.googleapis.com")
        super().__init__(base_url=base_url or f"https://{location_host}", **kwargs)
        self._project_id = project_id
        self._region = region
        self._access_token_env_var = access_token_env_var

    def _client_headers(self) -> dict[str, str]:
        # Vertex AI reads the API version from the body.
        return {"Content-Type": "application/json"}

    def _messages_path(self) -> str:
        return (
            f"/v1/projects/{self._project_id}/locations/{self._region}"
            # Encoded so a model ID cannot leave its path segment or start a query.
            f"/publishers/anthropic/models/{quote(self.model, safe='@')}:streamRawPredict"
        )

    def _build_payload(self, **kwargs: Any) -> dict[str, Any]:
        payload = super()._build_payload(**kwargs)
        # The model is in the path.
        del payload["model"]
        payload["anthropic_version"] = _VERTEX_ANTHROPIC_VERSION
        return payload

    def _host_token_header(self, token: str) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"}

    def _auth(self) -> httpx.Auth | None:
        if self._credentials is not None:
            # The host's credential is sent in the request's headers.
            return None
        if self._access_token_env_var is None:
            return _GoogleAuth()
        if token := _env(self._access_token_env_var):
            return _HeaderAuth({"Authorization": f"Bearer {token}"})
        raise _missing_credential(
            f"No Google access token for Vertex AI: {self._access_token_env_var} is not set."
        )


class BedrockAnthropicCompletionProvider(_CloudAnthropicProvider):
    """Anthropic models on Amazon Bedrock's Messages API (`/anthropic/v1/messages`)."""

    def __init__(
        self,
        *,
        region: str,
        base_url: str | None = None,
        api_key_env_var: str | None = None,
        **kwargs: Unpack[_MessagesProviderArgs],
    ) -> None:
        super().__init__(
            base_url=base_url
            or f"https://bedrock-runtime.{region}.amazonaws.com{_BEDROCK_MESSAGES_PATH}",
            **kwargs,
        )
        self._region = region
        self._api_key_env_var = api_key_env_var

    def _auth(self) -> httpx.Auth | None:
        if self._credentials is not None:
            # The host's credential is sent in the request's headers.
            return None
        # A named key is the only credential, as in Vibe: the AWS variables could belong to
        # another account.
        if self._api_key_env_var:
            if key := _env(self._api_key_env_var):
                return _HeaderAuth({"x-api-key": key})
            raise _missing_credential(f"No Bedrock API key: {self._api_key_env_var} is not set.")
        access_key_id = _env("AWS_ACCESS_KEY_ID")
        secret_access_key = _env("AWS_SECRET_ACCESS_KEY")
        if access_key_id and secret_access_key:
            credentials = AwsCredentials(
                access_key_id=access_key_id,
                secret_access_key=secret_access_key,
                session_token=_env("AWS_SESSION_TOKEN"),
            )
            return _SigV4Auth(credentials, region=self._region)
        raise _missing_credential(
            "No credential for Amazon Bedrock: set AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY."
        )


__all__ = [
    "BedrockAnthropicCompletionConfig",
    "BedrockAnthropicCompletionProvider",
    "VertexAnthropicCompletionConfig",
    "VertexAnthropicCompletionProvider",
]
