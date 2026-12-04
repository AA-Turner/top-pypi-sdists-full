from typing import Any, Optional, Generator, List, Union
from ..services.utils.validator import Validator
from ..services.utils.base_service import BaseService
from ..types.utils.sentinel import SENTINEL
from ..types.utils.cast_models import cast_models
from ..types.utils.base_model import construct_lenient
from ..types.account_list_organization_memberships_bad_request_response import (
    AccountListOrganizationMembershipsBadRequestResponse_adapter,
)
from ..types import (
    AccountIdentity,
    AccountListOrganizationMembershipsBadRequestResponse,
    AccountListOrganizationMembershipsResponse,
    BadGatewayEncoded,
    BadRequestEncoded,
    ForbiddenEncoded,
    GatewayTimeoutEncoded,
    InternalServerErrorEncoded,
    MyOrganizationsItem,
    NotFoundEncoded,
    ServiceUnavailableEncoded,
    TooManyRequestsEncoded,
    UnauthorizedEncoded,
)
from ..net.transport.serializer import Serializer
from ..net.transport.pagination import SyncPager
from ..net.transport.http_response import HttpResponse
from ..net.sdk_config import should_validate_response
from ..net.sdk_config import SdkConfig
from ..net.environment.environment import HarborApiClientEnvironment
from ..core.request_options import RequestOptions
from ..services.async_.utils.to_async import to_async
from typing import Awaitable
from ..net.transport.pagination import AsyncPager
import asyncio


class AccountClient(BaseService):
    """
    Fern-style resource client for AccountClient.
    Exposes this resource's endpoints and, when the resource has sub-resources, lazy
    accessors to its child clients (`client.<parent>.<child>.method(...)`).
    Inherits authentication, base-url and request handling from BaseService.
    """

    def __init__(self, *args, **kwargs):
        """Initialize the resource client, its child clients and method-level configs."""
        super().__init__(*args, **kwargs)
        self._raw_client = self.with_raw_response
        self._get_config: SdkConfig = {}
        self._list_organization_memberships_config: SdkConfig = {}

    def set_get_config(self, config: SdkConfig):
        """
        Sets method-level configuration for get.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._get_config = config
        return self

    def set_list_organization_memberships_config(self, config: SdkConfig):
        """
        Sets method-level configuration for list_organization_memberships.

        :param SdkConfig config: Configuration dictionary to override service-level defaults.
        :return: The service instance for method chaining.
        """
        self._list_organization_memberships_config = config
        return self

    @property
    def with_raw_response(self) -> "RawAccountClient":
        """
        Returns a raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers) instead of
        the bare deserialized body.
        """
        return RawAccountClient(self)

    @cast_models
    def get(
        self, *, request_options: Optional[RequestOptions] = None
    ) -> AccountIdentity:
        """get

        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: AccountIdentity
        """

        resolved_config = self._get_resolved_config(self._get_config, request_options)

        serialized_request = (
            Serializer(
                f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/account",
                [self.get_access_token(resolved_config)],
                resolved_config,
            )
            .add_header(
                "Harbor-API-Version", self._global_headers.get("Harbor-API-Version")
            )
            .add_error(401, UnauthorizedEncoded)
            .add_error(403, ForbiddenEncoded)
            .add_error(404, NotFoundEncoded)
            .add_error(429, TooManyRequestsEncoded)
            .add_error(500, InternalServerErrorEncoded)
            .add_error(502, BadGatewayEncoded)
            .add_error(503, ServiceUnavailableEncoded)
            .add_error(504, GatewayTimeoutEncoded)
            .serialize()
            .set_method("GET")
        )

        response, status, content = self.send_request(serialized_request)
        return (
            None
            if response in (b"", "")
            else (
                AccountIdentity.model_validate(response)
                if should_validate_response(resolved_config)
                else construct_lenient(AccountIdentity, response)
            )
        )

    @cast_models
    def list_organization_memberships(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> SyncPager[MyOrganizationsItem]:
        """list_organization_memberships

        :param page_size: page_size, defaults to None
        :type page_size: str, optional
        :param cursor: cursor, defaults to None
        :type cursor: str, optional
        ...
        :raises RequestError: Raised when a request fails, with optional HTTP status code and details.
        ...
        :return: The parsed response data.
        :rtype: SyncPager[MyOrganizationsItem]
        """

        Validator(str).is_optional().validate(page_size, "page_size")
        Validator(str).is_optional().validate(cursor, "cursor")

        resolved_config = self._get_resolved_config(
            self._list_organization_memberships_config, request_options
        )

        def _paginate() -> Generator[List[MyOrganizationsItem], None, None]:
            nonlocal cursor
            while True:
                serialized_request = (
                    Serializer(
                        f"{self._resolve_base_url(resolved_config) or HarborApiClientEnvironment.DEFAULT.url}/v1/account/organization-memberships",
                        [self.get_access_token(resolved_config)],
                        resolved_config,
                    )
                    .add_header(
                        "Harbor-API-Version",
                        self._global_headers.get("Harbor-API-Version"),
                    )
                    .add_query("page_size", page_size)
                    .add_query("cursor", cursor)
                    .add_error(401, UnauthorizedEncoded)
                    .add_error(403, ForbiddenEncoded)
                    .add_error(404, NotFoundEncoded)
                    .add_error(429, TooManyRequestsEncoded)
                    .add_error(500, InternalServerErrorEncoded)
                    .add_error(502, BadGatewayEncoded)
                    .add_error(503, ServiceUnavailableEncoded)
                    .add_error(504, GatewayTimeoutEncoded)
                    .serialize()
                    .set_method("GET")
                )
                response, status, content = self.send_request(serialized_request)
                parsed_response = (
                    AccountListOrganizationMembershipsResponse.model_validate(response)
                    if should_validate_response(resolved_config)
                    else construct_lenient(
                        AccountListOrganizationMembershipsResponse, response
                    )
                )
                current_page = parsed_response.items

                yield current_page

                next_cursor = parsed_response.next_cursor
                if not next_cursor:
                    break

                cursor = next_cursor

        return SyncPager(_paginate(), lambda: self._last_response)


class RawAccountClient:
    """
    Raw-response client for AccountClient.

    Each method delegates to the matching :class:`AccountClient` method and wraps the result in
    an ``HttpResponse[T]`` so callers can read ``.data`` alongside ``.status_code`` and
    ``.headers``.
    """

    def __init__(self, client: AccountClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    def get(
        self, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[AccountIdentity]:
        data = AccountClient.get(self._client, request_options=request_options)
        return HttpResponse(data=data, response=self._client._last_response)

    def list_organization_memberships(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[SyncPager[MyOrganizationsItem]]:
        data = AccountClient.list_organization_memberships(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)


class AsyncAccountClient(AccountClient):
    """
    Async wrapper for AccountClient. Mirrors the sync client's endpoints (awaitable) and, for a
    resource with sub-resources, its lazy child accessors (returning the async child clients).
    """

    @property
    def with_raw_response(self) -> "AsyncRawAccountClient":  # type: ignore[override]
        """
        Returns an async raw-response client whose methods mirror this resource but return
        ``HttpResponse[T]`` (parsed body plus the raw status code and headers).
        """
        return AsyncRawAccountClient(self)

    def get(
        self, *, request_options: Optional[RequestOptions] = None
    ) -> Awaitable[AccountIdentity]:  # type: ignore[override]
        return to_async(super().get)(request_options=request_options)

    def list_organization_memberships(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> AsyncPager[MyOrganizationsItem]:  # type: ignore[override]
        sync_pager = super().list_organization_memberships(
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )

        async def _paginate():
            pages = sync_pager.iter_pages()
            while True:
                page = await to_async(next)(pages, None)
                if page is None:
                    return
                yield page

        return AsyncPager(_paginate(), lambda: sync_pager.last_response)


class AsyncRawAccountClient:
    """
    Async raw-response client for AsyncAccountClient.
    """

    def __init__(self, client: AsyncAccountClient):
        self._client = client
        self._client_wrapper = client._client_wrapper

    async def get(
        self, *, request_options: Optional[RequestOptions] = None
    ) -> HttpResponse[AccountIdentity]:
        data = await AsyncAccountClient.get(
            self._client, request_options=request_options
        )
        return HttpResponse(data=data, response=self._client._last_response)

    def list_organization_memberships(
        self,
        *,
        page_size: str = SENTINEL,
        cursor: str = SENTINEL,
        request_options: Optional[RequestOptions] = None,
    ) -> HttpResponse[AsyncPager[MyOrganizationsItem]]:
        data = AsyncAccountClient.list_organization_memberships(
            self._client,
            **dict[str, Any](
                {
                    k: v
                    for k, v in {"page_size": page_size, "cursor": cursor}.items()
                    if v is not SENTINEL
                }
            ),
            request_options=request_options,
        )
        return HttpResponse(data=data, response_source=lambda: data.last_response)
