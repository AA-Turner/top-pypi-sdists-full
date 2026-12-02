from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.scan_ads_matching_pages_response_202 import ScanAdsMatchingPagesResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/matching-pages/scan".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ScanAdsMatchingPagesResponse202 | None:
    if response.status_code == 202:
        response_202 = ScanAdsMatchingPagesResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Error | ScanAdsMatchingPagesResponse202]:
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
) -> Response[Error | ScanAdsMatchingPagesResponse202]:
    """Find the ad groups whose ads land on a site hosted with us (za-N6).

     Gated on `ads.manage`, audit-logged. Starts a Temporal workflow that reads the enabled responsive
    search ads and keeps one `candidate` per ad group landing on a site this organisation hosts with us;
    a group that no longer qualifies is retired. Google Ads only (`422 landingGoogleOnly`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScanAdsMatchingPagesResponse202]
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
) -> Error | ScanAdsMatchingPagesResponse202 | None:
    """Find the ad groups whose ads land on a site hosted with us (za-N6).

     Gated on `ads.manage`, audit-logged. Starts a Temporal workflow that reads the enabled responsive
    search ads and keeps one `candidate` per ad group landing on a site this organisation hosts with us;
    a group that no longer qualifies is retired. Google Ads only (`422 landingGoogleOnly`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScanAdsMatchingPagesResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ScanAdsMatchingPagesResponse202]:
    """Find the ad groups whose ads land on a site hosted with us (za-N6).

     Gated on `ads.manage`, audit-logged. Starts a Temporal workflow that reads the enabled responsive
    search ads and keeps one `candidate` per ad group landing on a site this organisation hosts with us;
    a group that no longer qualifies is retired. Google Ads only (`422 landingGoogleOnly`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ScanAdsMatchingPagesResponse202]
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
) -> Error | ScanAdsMatchingPagesResponse202 | None:
    """Find the ad groups whose ads land on a site hosted with us (za-N6).

     Gated on `ads.manage`, audit-logged. Starts a Temporal workflow that reads the enabled responsive
    search ads and keeps one `candidate` per ad group landing on a site this organisation hosts with us;
    a group that no longer qualifies is retired. Google Ads only (`422 landingGoogleOnly`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ScanAdsMatchingPagesResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
