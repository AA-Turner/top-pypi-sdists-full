from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_organic_sites_response_200 import ListAdsOrganicSitesResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/organic/sites".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsOrganicSitesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsOrganicSitesResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListAdsOrganicSitesResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsOrganicSitesResponse200]:
    """The Search Console properties this account's Google sign-in can read (za-191).

     Gated on `ads.view`. One read of Google Search Console (`sites.list`) on the customer's own grant
    while they choose — never the platform's own-sites account. `422 organicNeedsScope` (the grant lacks
    `webmasters.readonly`: connect Google again) · `organicUnavailable` (Search Console did not answer)
    · `organicGoogleOnly`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOrganicSitesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsOrganicSitesResponse200 | None:
    """The Search Console properties this account's Google sign-in can read (za-191).

     Gated on `ads.view`. One read of Google Search Console (`sites.list`) on the customer's own grant
    while they choose — never the platform's own-sites account. `422 organicNeedsScope` (the grant lacks
    `webmasters.readonly`: connect Google again) · `organicUnavailable` (Search Console did not answer)
    · `organicGoogleOnly`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOrganicSitesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsOrganicSitesResponse200]:
    """The Search Console properties this account's Google sign-in can read (za-191).

     Gated on `ads.view`. One read of Google Search Console (`sites.list`) on the customer's own grant
    while they choose — never the platform's own-sites account. `422 organicNeedsScope` (the grant lacks
    `webmasters.readonly`: connect Google again) · `organicUnavailable` (Search Console did not answer)
    · `organicGoogleOnly`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsOrganicSitesResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListAdsOrganicSitesResponse200 | None:
    """The Search Console properties this account's Google sign-in can read (za-191).

     Gated on `ads.view`. One read of Google Search Console (`sites.list`) on the customer's own grant
    while they choose — never the platform's own-sites account. `422 organicNeedsScope` (the grant lacks
    `webmasters.readonly`: connect Google again) · `organicUnavailable` (Search Console did not answer)
    · `organicGoogleOnly`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsOrganicSitesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
