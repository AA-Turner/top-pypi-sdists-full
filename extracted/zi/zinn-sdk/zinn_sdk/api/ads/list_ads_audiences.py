from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_audiences_response_200 import ListAdsAudiencesResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/audiences".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsAudiencesResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsAudiencesResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsAudiencesResponse200]:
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
) -> Response[Error | ListAdsAudiencesResponse200]:
    """The customer's own Customer Match lists for this Google Ads account.

     Gated on `ads.view`. Each list carries its recorded consent, member counts (wanted, at the network,
    waiting to be added or removed), what blocks it if anything, and its last sync. Never an identifier:
    members are stored as SHA-256 hashes only. A connection that is not Google Ads is a `422`
    `refusal.adsconnect.audiencesGoogleOnly` on every audiences path (FIX13). docs/1006 §72.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAudiencesResponse200]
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
) -> Error | ListAdsAudiencesResponse200 | None:
    """The customer's own Customer Match lists for this Google Ads account.

     Gated on `ads.view`. Each list carries its recorded consent, member counts (wanted, at the network,
    waiting to be added or removed), what blocks it if anything, and its last sync. Never an identifier:
    members are stored as SHA-256 hashes only. A connection that is not Google Ads is a `422`
    `refusal.adsconnect.audiencesGoogleOnly` on every audiences path (FIX13). docs/1006 §72.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAudiencesResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsAudiencesResponse200]:
    """The customer's own Customer Match lists for this Google Ads account.

     Gated on `ads.view`. Each list carries its recorded consent, member counts (wanted, at the network,
    waiting to be added or removed), what blocks it if anything, and its last sync. Never an identifier:
    members are stored as SHA-256 hashes only. A connection that is not Google Ads is a `422`
    `refusal.adsconnect.audiencesGoogleOnly` on every audiences path (FIX13). docs/1006 §72.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsAudiencesResponse200]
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
) -> Error | ListAdsAudiencesResponse200 | None:
    """The customer's own Customer Match lists for this Google Ads account.

     Gated on `ads.view`. Each list carries its recorded consent, member counts (wanted, at the network,
    waiting to be added or removed), what blocks it if anything, and its last sync. Never an identifier:
    members are stored as SHA-256 hashes only. A connection that is not Google Ads is a `422`
    `refusal.adsconnect.audiencesGoogleOnly` on every audiences path (FIX13). docs/1006 §72.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsAudiencesResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
