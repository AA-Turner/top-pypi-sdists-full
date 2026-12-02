from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_insights_response_200 import GetAdsInsightsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/insights".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsInsightsResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsInsightsResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsInsightsResponse200]:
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
) -> Response[Error | GetAdsInsightsResponse200]:
    """Spend pacing, tracking still firing, missed clicks and the signal ladder.

     Gated on `ads.view`. The latest readings the connection's daily audit stored (BUILDA, docs/1006 §30;
    the signal ladder BUILDL2, §34 — za-152 / za-161) — never a network call in the request. Each
    reading is `null` until the first audit after the account was connected (a Google account only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsInsightsResponse200]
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
) -> Error | GetAdsInsightsResponse200 | None:
    """Spend pacing, tracking still firing, missed clicks and the signal ladder.

     Gated on `ads.view`. The latest readings the connection's daily audit stored (BUILDA, docs/1006 §30;
    the signal ladder BUILDL2, §34 — za-152 / za-161) — never a network call in the request. Each
    reading is `null` until the first audit after the account was connected (a Google account only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsInsightsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsInsightsResponse200]:
    """Spend pacing, tracking still firing, missed clicks and the signal ladder.

     Gated on `ads.view`. The latest readings the connection's daily audit stored (BUILDA, docs/1006 §30;
    the signal ladder BUILDL2, §34 — za-152 / za-161) — never a network call in the request. Each
    reading is `null` until the first audit after the account was connected (a Google account only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsInsightsResponse200]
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
) -> Error | GetAdsInsightsResponse200 | None:
    """Spend pacing, tracking still firing, missed clicks and the signal ladder.

     Gated on `ads.view`. The latest readings the connection's daily audit stored (BUILDA, docs/1006 §30;
    the signal ladder BUILDL2, §34 — za-152 / za-161) — never a network call in the request. Each
    reading is `null` until the first audit after the account was connected (a Google account only).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsInsightsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
