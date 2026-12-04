from typing import Any, Optional, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types import (
    BadGatewayEncoded,
    BadRequestEncoded,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    GoneEncoded,
    InternalServerErrorEncoded,
    NotFoundEncoded,
    RelaySession,
    ServiceUnavailableEncoded,
    TooManyRequestsEncoded,
    UnauthorizedEncoded,
)
from ..net.transport.serializer import Serializer
from ..net.transport.http_response import HttpResponse
from ..net.sdk_config import should_validate_response
from ..net.sdk_config import SdkConfig
from ..net.environment.environment import HarborApiClientEnvironment
from ..core.request_options import RequestOptions
from ..services.async_.utils.to_async import to_async
from typing import Awaitable


class SessionsClient(BaseService):
    """
    Fern-style resource client for SessionsClient.
    Exposes this resource's endpoints and, when the resource has sub-resources, lazy
    accessors to its child clients (`client.<parent>.<child>.method(...)`).
    Inherits authentication, base-url and request handling from BaseService.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the resource client, its child clients and method-level configs."""
        super().__init__(*args, **kwargs)
        self._raw_client = self.with_raw_response
        self._create_config: SdkConfig = {}

    def set_create_config(self, config: SdkConfig):
        """
        Sets method-level configuration for create.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._create_config = config
        return self

    @property
    def with_raw_response(self) -> "RawSessionsClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawSessionsClient(self)

    @cast_models
    def create(
        self,
        *,
        session_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> RelaySession:
        """create

        :param session_id: session_id, defaults to None
        :type session_id: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: RelaySession
        """

        Validator(str).is_optional().validate(session_id, "session_id")

        resolved_config = self._get_resolved_config(
            self._create_config, request_options
        )

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/sessions",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_query("session_id", session_id)
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(410, GoneEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("POST")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                RelaySession.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(RelaySession, response)
            )
        )


class RawSessionsClient:
    """
    Raw-response client for SessionsClient.

    Each method delegates to the matching :class:`SessionsClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: SessionsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def create(
        self,
        *,
        session_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RelaySession]:
        data = SessionsClient.create(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"session_id": session_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)


class AsyncSessionsClient(SessionsClient):
    """
    Async wrapper for SessionsClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawSessionsClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawSessionsClient(self)

    def create(
        self,
        *,
        session_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> Awaitable[RelaySession]:  # type: ignore[override]
        return to_async(super().create)(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"session_id": session_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )


class AsyncRawSessionsClient:
    """
    Async raw-response client for AsyncSessionsClient.
    """

    def __init__(self, client: AsyncSessionsClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    async def create(
        self,
        *,
        session_id: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[RelaySession]:
        data = await AsyncSessionsClient.create(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"session_id": session_id}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response=self._client._last_response)
