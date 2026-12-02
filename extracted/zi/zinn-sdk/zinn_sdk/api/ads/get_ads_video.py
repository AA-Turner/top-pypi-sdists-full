from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_video_response import AdsVideoResponse
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/video".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsVideoResponse | Error | None:
    if response.status_code == 200:
        response_200 = AdsVideoResponse.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsVideoResponse | Error]:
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
) -> Response[AdsVideoResponse | Error]:
    """The account's Video and Demand Gen reading and its YouTube channel (za-201).

     Gated on `ads.view`. The reading the connection's daily audit stored (docs/1006 §80) — never a
    network call in the request: each enabled Video and Demand Gen campaign with the people it reached
    and how often each saw an ad, its frequency caps, the placements its money went to, click-through
    beside view-through conversions; what all video campaigns claim against the sales the customer's own
    source recorded (`real_sales`, `null` with no source); and the YouTube link state of the videos the
    ads use. `reading` is `null` until the first audit (a Google account only). Changes are approve-
    first findings (`GET /v1/ads/connections/{id}/findings`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsVideoResponse | Error]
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
) -> AdsVideoResponse | Error | None:
    """The account's Video and Demand Gen reading and its YouTube channel (za-201).

     Gated on `ads.view`. The reading the connection's daily audit stored (docs/1006 §80) — never a
    network call in the request: each enabled Video and Demand Gen campaign with the people it reached
    and how often each saw an ad, its frequency caps, the placements its money went to, click-through
    beside view-through conversions; what all video campaigns claim against the sales the customer's own
    source recorded (`real_sales`, `null` with no source); and the YouTube link state of the videos the
    ads use. `reading` is `null` until the first audit (a Google account only). Changes are approve-
    first findings (`GET /v1/ads/connections/{id}/findings`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsVideoResponse | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsVideoResponse | Error]:
    """The account's Video and Demand Gen reading and its YouTube channel (za-201).

     Gated on `ads.view`. The reading the connection's daily audit stored (docs/1006 §80) — never a
    network call in the request: each enabled Video and Demand Gen campaign with the people it reached
    and how often each saw an ad, its frequency caps, the placements its money went to, click-through
    beside view-through conversions; what all video campaigns claim against the sales the customer's own
    source recorded (`real_sales`, `null` with no source); and the YouTube link state of the videos the
    ads use. `reading` is `null` until the first audit (a Google account only). Changes are approve-
    first findings (`GET /v1/ads/connections/{id}/findings`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsVideoResponse | Error]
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
) -> AdsVideoResponse | Error | None:
    """The account's Video and Demand Gen reading and its YouTube channel (za-201).

     Gated on `ads.view`. The reading the connection's daily audit stored (docs/1006 §80) — never a
    network call in the request: each enabled Video and Demand Gen campaign with the people it reached
    and how often each saw an ad, its frequency caps, the placements its money went to, click-through
    beside view-through conversions; what all video campaigns claim against the sales the customer's own
    source recorded (`real_sales`, `null` with no source); and the YouTube link state of the videos the
    ads use. `reading` is `null` until the first audit (a Google account only). Changes are approve-
    first findings (`GET /v1/ads/connections/{id}/findings`).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsVideoResponse | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
