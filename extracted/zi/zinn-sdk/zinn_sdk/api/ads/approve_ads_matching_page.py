from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.approve_ads_matching_page_response_202 import ApproveAdsMatchingPageResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    page_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/matching-pages/{page_id}/approve".format(
            connection_id=quote(str(connection_id), safe=""),
            page_id=quote(str(page_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApproveAdsMatchingPageResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = ApproveAdsMatchingPageResponse202.from_dict(response.json())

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
) -> Response[ApproveAdsMatchingPageResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsMatchingPageResponse202 | Error]:
    """Approve and publish the page, then switch the ad group's final URL (za-N6).

     Gated on `ads.manage`, audit-logged. Approve-first: nothing is published before this. A Temporal
    workflow writes the page into the site's document root, waits until it answers 200, and only then
    switches the ad group's final URL through the metered gate, as an Undo-able change. `422
    landingNotInGoodStanding` when the organisation is not in good standing.

    Args:
        connection_id (UUID):
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsMatchingPageResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        page_id=page_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsMatchingPageResponse202 | Error | None:
    """Approve and publish the page, then switch the ad group's final URL (za-N6).

     Gated on `ads.manage`, audit-logged. Approve-first: nothing is published before this. A Temporal
    workflow writes the page into the site's document root, waits until it answers 200, and only then
    switches the ad group's final URL through the metered gate, as an Undo-able change. `422
    landingNotInGoodStanding` when the organisation is not in good standing.

    Args:
        connection_id (UUID):
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsMatchingPageResponse202 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        page_id=page_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApproveAdsMatchingPageResponse202 | Error]:
    """Approve and publish the page, then switch the ad group's final URL (za-N6).

     Gated on `ads.manage`, audit-logged. Approve-first: nothing is published before this. A Temporal
    workflow writes the page into the site's document root, waits until it answers 200, and only then
    switches the ad group's final URL through the metered gate, as an Undo-able change. `422
    landingNotInGoodStanding` when the organisation is not in good standing.

    Args:
        connection_id (UUID):
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApproveAdsMatchingPageResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        page_id=page_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    page_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ApproveAdsMatchingPageResponse202 | Error | None:
    """Approve and publish the page, then switch the ad group's final URL (za-N6).

     Gated on `ads.manage`, audit-logged. Approve-first: nothing is published before this. A Temporal
    workflow writes the page into the site's document root, waits until it answers 200, and only then
    switches the ad group's final URL through the metered gate, as an Undo-able change. `422
    landingNotInGoodStanding` when the organisation is not in good standing.

    Args:
        connection_id (UUID):
        page_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApproveAdsMatchingPageResponse202 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            page_id=page_id,
            client=client,
        )
    ).parsed
