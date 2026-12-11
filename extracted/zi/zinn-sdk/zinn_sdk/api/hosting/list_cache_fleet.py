from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_cache_fleet_response_200 import ListCacheFleetResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/cache-fleet",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListCacheFleetResponse200 | None:
    if response.status_code == 200:
        response_200 = ListCacheFleetResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListCacheFleetResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListCacheFleetResponse200]:
    """Every site's cache numbers in one page (the agency all-sites cache view).

     One row per site the caller can view (`sites.view`), newest site first, cursor-paginated: Zinn®
    Cache Pro's last hit ratios, the site's own Cloudflare edge hit ratio, a one-word `state` and the
    `problems` found. Read-only and from stored state, never a vendor call; clearing a site's cache is
    `purgeSiteCache` on that site. A site that has not reported has `state: not_reported` and null
    ratios, never 0.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCacheFleetResponse200]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | ListCacheFleetResponse200 | None:
    """Every site's cache numbers in one page (the agency all-sites cache view).

     One row per site the caller can view (`sites.view`), newest site first, cursor-paginated: Zinn®
    Cache Pro's last hit ratios, the site's own Cloudflare edge hit ratio, a one-word `state` and the
    `problems` found. Read-only and from stored state, never a vendor call; clearing a site's cache is
    `purgeSiteCache` on that site. A site that has not reported has `state: not_reported` and null
    ratios, never 0.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCacheFleetResponse200
    """

    return sync_detailed(
        client=client,
        limit=limit,
        cursor=cursor,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Response[Error | ListCacheFleetResponse200]:
    """Every site's cache numbers in one page (the agency all-sites cache view).

     One row per site the caller can view (`sites.view`), newest site first, cursor-paginated: Zinn®
    Cache Pro's last hit ratios, the site's own Cloudflare edge hit ratio, a one-word `state` and the
    `problems` found. Read-only and from stored state, never a vendor call; clearing a site's cache is
    `purgeSiteCache` on that site. A site that has not reported has `state: not_reported` and null
    ratios, never 0.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListCacheFleetResponse200]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
) -> Error | ListCacheFleetResponse200 | None:
    """Every site's cache numbers in one page (the agency all-sites cache view).

     One row per site the caller can view (`sites.view`), newest site first, cursor-paginated: Zinn®
    Cache Pro's last hit ratios, the site's own Cloudflare edge hit ratio, a one-word `state` and the
    `problems` found. Read-only and from stored state, never a vendor call; clearing a site's cache is
    `purgeSiteCache` on that site. A site that has not reported has `state: not_reported` and null
    ratios, never 0.

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListCacheFleetResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            limit=limit,
            cursor=cursor,
        )
    ).parsed
