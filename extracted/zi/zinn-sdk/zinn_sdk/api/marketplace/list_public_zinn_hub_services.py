from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_public_zinn_hub_services_response_200 import ListPublicZinnHubServicesResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/zinnhub-services",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListPublicZinnHubServicesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPublicZinnHubServicesResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListPublicZinnHubServicesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[ListPublicZinnHubServicesResponse200]:
    """SEO and backlink services on Zinn Hub® at their current price (public).

     Services on sale on zinnhub.com, read every 30 minutes. A service is listed only when Zinn Hub®'s
    product feed and its own service page give the same price. An empty `data` means there is no fresh,
    agreeing price: show a link without a price. Titles are Zinn Hub®'s own translations; a service
    without one is left out in that language. Prices are integer minor units.

    Args:
        locale (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListPublicZinnHubServicesResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> ListPublicZinnHubServicesResponse200 | None:
    """SEO and backlink services on Zinn Hub® at their current price (public).

     Services on sale on zinnhub.com, read every 30 minutes. A service is listed only when Zinn Hub®'s
    product feed and its own service page give the same price. An empty `data` means there is no fresh,
    agreeing price: show a link without a price. Titles are Zinn Hub®'s own translations; a service
    without one is left out in that language. Prices are integer minor units.

    Args:
        locale (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListPublicZinnHubServicesResponse200
    """

    return sync_detailed(
        client=client,
        locale=locale,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[ListPublicZinnHubServicesResponse200]:
    """SEO and backlink services on Zinn Hub® at their current price (public).

     Services on sale on zinnhub.com, read every 30 minutes. A service is listed only when Zinn Hub®'s
    product feed and its own service page give the same price. An empty `data` means there is no fresh,
    agreeing price: show a link without a price. Titles are Zinn Hub®'s own translations; a service
    without one is left out in that language. Prices are integer minor units.

    Args:
        locale (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListPublicZinnHubServicesResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> ListPublicZinnHubServicesResponse200 | None:
    """SEO and backlink services on Zinn Hub® at their current price (public).

     Services on sale on zinnhub.com, read every 30 minutes. A service is listed only when Zinn Hub®'s
    product feed and its own service page give the same price. An empty `data` means there is no fresh,
    agreeing price: show a link without a price. Titles are Zinn Hub®'s own translations; a service
    without one is left out in that language. Prices are integer minor units.

    Args:
        locale (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListPublicZinnHubServicesResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            limit=limit,
        )
    ).parsed
