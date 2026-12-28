from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.list_public_zinn_hub_listings_response_200 import ListPublicZinnHubListingsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 6,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["vertical"] = vertical

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/zinnhub-listings",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ListPublicZinnHubListingsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListPublicZinnHubListingsResponse200.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ListPublicZinnHubListingsResponse200]:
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
    vertical: str | Unset = UNSET,
    limit: int | Unset = 6,
) -> Response[ListPublicZinnHubListingsResponse200]:
    """Websites, businesses and domains for sale on Zinn Hub® (public).

     Read from Zinn Hub® every 15 minutes, newest first. Only listings on sale: one that is sold,
    withdrawn, paused or under offer there is not in the list. Every `url` is the listing's own page on
    zinnhub.com, where offers and sales happen. Held for 60 seconds.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 6.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListPublicZinnHubListingsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        vertical=vertical,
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
    vertical: str | Unset = UNSET,
    limit: int | Unset = 6,
) -> ListPublicZinnHubListingsResponse200 | None:
    """Websites, businesses and domains for sale on Zinn Hub® (public).

     Read from Zinn Hub® every 15 minutes, newest first. Only listings on sale: one that is sold,
    withdrawn, paused or under offer there is not in the list. Every `url` is the listing's own page on
    zinnhub.com, where offers and sales happen. Held for 60 seconds.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 6.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListPublicZinnHubListingsResponse200
    """

    return sync_detailed(
        client=client,
        locale=locale,
        vertical=vertical,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 6,
) -> Response[ListPublicZinnHubListingsResponse200]:
    """Websites, businesses and domains for sale on Zinn Hub® (public).

     Read from Zinn Hub® every 15 minutes, newest first. Only listings on sale: one that is sold,
    withdrawn, paused or under offer there is not in the list. Every `url` is the listing's own page on
    zinnhub.com, where offers and sales happen. Held for 60 seconds.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 6.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ListPublicZinnHubListingsResponse200]
    """

    kwargs = _get_kwargs(
        locale=locale,
        vertical=vertical,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    vertical: str | Unset = UNSET,
    limit: int | Unset = 6,
) -> ListPublicZinnHubListingsResponse200 | None:
    """Websites, businesses and domains for sale on Zinn Hub® (public).

     Read from Zinn Hub® every 15 minutes, newest first. Only listings on sale: one that is sold,
    withdrawn, paused or under offer there is not in the list. Every `url` is the listing's own page on
    zinnhub.com, where offers and sales happen. Held for 60 seconds.

    Args:
        locale (str | Unset):
        vertical (str | Unset):
        limit (int | Unset):  Default: 6.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ListPublicZinnHubListingsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
            vertical=vertical,
            limit=limit,
        )
    ).parsed
