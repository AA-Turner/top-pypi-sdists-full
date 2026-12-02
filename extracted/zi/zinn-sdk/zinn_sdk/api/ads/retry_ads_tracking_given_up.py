from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.retry_ads_tracking_given_up_response_200 import RetryAdsTrackingGivenUpResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/tracking/retry".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RetryAdsTrackingGivenUpResponse200 | None:
    if response.status_code == 200:
        response_200 = RetryAdsTrackingGivenUpResponse200.from_dict(response.json())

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
) -> Response[Error | RetryAdsTrackingGivenUpResponse200]:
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
) -> Response[Error | RetryAdsTrackingGivenUpResponse200]:
    """Send the uploads Google never gave a verdict on again (a person's retry).

     Gated on `ads.manage`; audit action `ads.tracking_retry`. Google accepted these uploads and no
    verdict was read within 3 days, so nothing more is sent automatically (`AdsTracking.given_up`). Each
    goes back to pending ONCE and the tracking check starts, which sends them the normal way (good
    standing is checked at the send; a refusal waits the normal back-off). Idempotent: a second call
    finds none given up and re-queues nothing (`requeued: 0`, `started: false`). A refunded upload, or
    one past the network's upload window, is never sent again; a refund of a re-queued one is still a
    retraction (Google may have recorded the original).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetryAdsTrackingGivenUpResponse200]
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
) -> Error | RetryAdsTrackingGivenUpResponse200 | None:
    """Send the uploads Google never gave a verdict on again (a person's retry).

     Gated on `ads.manage`; audit action `ads.tracking_retry`. Google accepted these uploads and no
    verdict was read within 3 days, so nothing more is sent automatically (`AdsTracking.given_up`). Each
    goes back to pending ONCE and the tracking check starts, which sends them the normal way (good
    standing is checked at the send; a refusal waits the normal back-off). Idempotent: a second call
    finds none given up and re-queues nothing (`requeued: 0`, `started: false`). A refunded upload, or
    one past the network's upload window, is never sent again; a refund of a re-queued one is still a
    retraction (Google may have recorded the original).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetryAdsTrackingGivenUpResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RetryAdsTrackingGivenUpResponse200]:
    """Send the uploads Google never gave a verdict on again (a person's retry).

     Gated on `ads.manage`; audit action `ads.tracking_retry`. Google accepted these uploads and no
    verdict was read within 3 days, so nothing more is sent automatically (`AdsTracking.given_up`). Each
    goes back to pending ONCE and the tracking check starts, which sends them the normal way (good
    standing is checked at the send; a refusal waits the normal back-off). Idempotent: a second call
    finds none given up and re-queues nothing (`requeued: 0`, `started: false`). A refunded upload, or
    one past the network's upload window, is never sent again; a refund of a re-queued one is still a
    retraction (Google may have recorded the original).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetryAdsTrackingGivenUpResponse200]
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
) -> Error | RetryAdsTrackingGivenUpResponse200 | None:
    """Send the uploads Google never gave a verdict on again (a person's retry).

     Gated on `ads.manage`; audit action `ads.tracking_retry`. Google accepted these uploads and no
    verdict was read within 3 days, so nothing more is sent automatically (`AdsTracking.given_up`). Each
    goes back to pending ONCE and the tracking check starts, which sends them the normal way (good
    standing is checked at the send; a refusal waits the normal back-off). Idempotent: a second call
    finds none given up and re-queues nothing (`requeued: 0`, `started: false`). A refunded upload, or
    one past the network's upload window, is never sent again; a refund of a re-queued one is still a
    retraction (Google may have recorded the original).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetryAdsTrackingGivenUpResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
