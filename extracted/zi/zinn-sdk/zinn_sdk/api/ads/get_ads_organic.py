from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_organic_response_200 import GetAdsOrganicResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/organic".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsOrganicResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsOrganicResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsOrganicResponse200]:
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
) -> Response[Error | GetAdsOrganicResponse200]:
    """Each paid keyword beside the same query's organic clicks and position (za-191).

     Gated on `ads.view`. The Search Console property picked for this Google Ads account, whether its
    grant can read Search Console (`granted`; a grant made before the scope was offered reconnects —
    `scope_offered` says whether Connect asks for it now), the paid-vs-organic saver's thresholds
    (`settings`, the customer's own; `recommended` our defaults; `bounds`), and every enabled keyword
    over the last `window_days` days with its paid clicks, cost and conversions beside its organic
    clicks, impressions and average position. Read from our own rows, refreshed by the daily audit in
    Temporal — never a network call (docs/1006 §78). `422 organicGoogleOnly` for a non-Google account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsOrganicResponse200]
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
) -> Error | GetAdsOrganicResponse200 | None:
    """Each paid keyword beside the same query's organic clicks and position (za-191).

     Gated on `ads.view`. The Search Console property picked for this Google Ads account, whether its
    grant can read Search Console (`granted`; a grant made before the scope was offered reconnects —
    `scope_offered` says whether Connect asks for it now), the paid-vs-organic saver's thresholds
    (`settings`, the customer's own; `recommended` our defaults; `bounds`), and every enabled keyword
    over the last `window_days` days with its paid clicks, cost and conversions beside its organic
    clicks, impressions and average position. Read from our own rows, refreshed by the daily audit in
    Temporal — never a network call (docs/1006 §78). `422 organicGoogleOnly` for a non-Google account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsOrganicResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsOrganicResponse200]:
    """Each paid keyword beside the same query's organic clicks and position (za-191).

     Gated on `ads.view`. The Search Console property picked for this Google Ads account, whether its
    grant can read Search Console (`granted`; a grant made before the scope was offered reconnects —
    `scope_offered` says whether Connect asks for it now), the paid-vs-organic saver's thresholds
    (`settings`, the customer's own; `recommended` our defaults; `bounds`), and every enabled keyword
    over the last `window_days` days with its paid clicks, cost and conversions beside its organic
    clicks, impressions and average position. Read from our own rows, refreshed by the daily audit in
    Temporal — never a network call (docs/1006 §78). `422 organicGoogleOnly` for a non-Google account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsOrganicResponse200]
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
) -> Error | GetAdsOrganicResponse200 | None:
    """Each paid keyword beside the same query's organic clicks and position (za-191).

     Gated on `ads.view`. The Search Console property picked for this Google Ads account, whether its
    grant can read Search Console (`granted`; a grant made before the scope was offered reconnects —
    `scope_offered` says whether Connect asks for it now), the paid-vs-organic saver's thresholds
    (`settings`, the customer's own; `recommended` our defaults; `bounds`), and every enabled keyword
    over the last `window_days` days with its paid clicks, cost and conversions beside its organic
    clicks, impressions and average position. Read from our own rows, refreshed by the daily audit in
    Temporal — never a network call (docs/1006 §78). `422 organicGoogleOnly` for a non-Google account.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsOrganicResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
