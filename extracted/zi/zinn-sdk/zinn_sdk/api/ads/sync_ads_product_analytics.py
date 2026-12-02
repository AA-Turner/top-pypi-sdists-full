from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sync_ads_product_analytics_response_202 import SyncAdsProductAnalyticsResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/product-analytics/sync".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyncAdsProductAnalyticsResponse202 | None:
    if response.status_code == 202:
        response_202 = SyncAdsProductAnalyticsResponse202.from_dict(response.json())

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
) -> Response[Error | SyncAdsProductAnalyticsResponse202]:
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
) -> Response[Error | SyncAdsProductAnalyticsResponse202]:
    """Read the product analytics now, instead of waiting for the daily audit (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_sync`. Starts the durable Temporal sync
    (it resumes from the stored cursor) and answers at once; a second press in the same minute joins the
    running sync. 404 when no source is connected; 422 `disconnected` on a disconnected account; 422
    `refusal.adsconnect.syncNotStarted` when the sync could not be started (try again in a minute; FIX-
    REFUSED).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsProductAnalyticsResponse202]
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
) -> Error | SyncAdsProductAnalyticsResponse202 | None:
    """Read the product analytics now, instead of waiting for the daily audit (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_sync`. Starts the durable Temporal sync
    (it resumes from the stored cursor) and answers at once; a second press in the same minute joins the
    running sync. 404 when no source is connected; 422 `disconnected` on a disconnected account; 422
    `refusal.adsconnect.syncNotStarted` when the sync could not be started (try again in a minute; FIX-
    REFUSED).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsProductAnalyticsResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SyncAdsProductAnalyticsResponse202]:
    """Read the product analytics now, instead of waiting for the daily audit (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_sync`. Starts the durable Temporal sync
    (it resumes from the stored cursor) and answers at once; a second press in the same minute joins the
    running sync. 404 when no source is connected; 422 `disconnected` on a disconnected account; 422
    `refusal.adsconnect.syncNotStarted` when the sync could not be started (try again in a minute; FIX-
    REFUSED).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsProductAnalyticsResponse202]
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
) -> Error | SyncAdsProductAnalyticsResponse202 | None:
    """Read the product analytics now, instead of waiting for the daily audit (za-190).

     Gated on `ads.manage`; audit action `ads.product_analytics_sync`. Starts the durable Temporal sync
    (it resumes from the stored cursor) and answers at once; a second press in the same minute joins the
    running sync. 404 when no source is connected; 422 `disconnected` on a disconnected account; 422
    `refusal.adsconnect.syncNotStarted` when the sync could not be started (try again in a minute; FIX-
    REFUSED).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsProductAnalyticsResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
