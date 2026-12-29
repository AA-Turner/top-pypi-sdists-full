from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_marketplace_new_orders_response_200 import GetMarketplaceNewOrdersResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/new-orders",
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetMarketplaceNewOrdersResponse200 | None:
    if response.status_code == 200:
        response_200 = GetMarketplaceNewOrdersResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetMarketplaceNewOrdersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | GetMarketplaceNewOrdersResponse200]:
    """Whether the marketplace takes new orders and sign-ups for your organisation.

     `open` is false since 2026-12-27: new orders, projects, freelancer profiles, guest posts and
    publisher applications have moved to Zinn Hub® (https://zinnhub.com). Orders, messages and payouts
    that already exist go on here. Without a sign-in it answers for a guest.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceNewOrdersResponse200]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | GetMarketplaceNewOrdersResponse200 | None:
    """Whether the marketplace takes new orders and sign-ups for your organisation.

     `open` is false since 2026-12-27: new orders, projects, freelancer profiles, guest posts and
    publisher applications have moved to Zinn Hub® (https://zinnhub.com). Orders, messages and payouts
    that already exist go on here. Without a sign-in it answers for a guest.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceNewOrdersResponse200
    """

    return sync_detailed(
        client=client,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | GetMarketplaceNewOrdersResponse200]:
    """Whether the marketplace takes new orders and sign-ups for your organisation.

     `open` is false since 2026-12-27: new orders, projects, freelancer profiles, guest posts and
    publisher applications have moved to Zinn Hub® (https://zinnhub.com). Orders, messages and payouts
    that already exist go on here. Without a sign-in it answers for a guest.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetMarketplaceNewOrdersResponse200]
    """

    kwargs = _get_kwargs(
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | GetMarketplaceNewOrdersResponse200 | None:
    """Whether the marketplace takes new orders and sign-ups for your organisation.

     `open` is false since 2026-12-27: new orders, projects, freelancer profiles, guest posts and
    publisher applications have moved to Zinn Hub® (https://zinnhub.com). Orders, messages and payouts
    that already exist go on here. Without a sign-in it answers for a guest.

    Args:
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetMarketplaceNewOrdersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
