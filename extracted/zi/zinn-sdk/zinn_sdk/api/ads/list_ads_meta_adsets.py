from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_meta_adsets_response_200 import ListAdsMetaAdsetsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/meta/adsets".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsMetaAdsetsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsMetaAdsetsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsMetaAdsetsResponse200]:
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
) -> Response[Error | ListAdsMetaAdsetsResponse200]:
    """A Meta ad account's ad sets with their status, daily budget and 7-day spend (METABUILD).

     Gated on `ads.view`. Read from Meta now (docs/1006 §Meta App Review): every ad set that is not
    deleted or archived. `daily_budget_micros` is `null` when the ad set has no daily budget of its own
    (its campaign holds the budget, or a lifetime budget). Needs the connection to have granted
    `ads_management`. Refusals (`422`): `metaOnly`, `metaNeedsScope` (reconnect and allow it),
    `metaReadFailed` (try again), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsMetaAdsetsResponse200]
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
) -> Error | ListAdsMetaAdsetsResponse200 | None:
    """A Meta ad account's ad sets with their status, daily budget and 7-day spend (METABUILD).

     Gated on `ads.view`. Read from Meta now (docs/1006 §Meta App Review): every ad set that is not
    deleted or archived. `daily_budget_micros` is `null` when the ad set has no daily budget of its own
    (its campaign holds the budget, or a lifetime budget). Needs the connection to have granted
    `ads_management`. Refusals (`422`): `metaOnly`, `metaNeedsScope` (reconnect and allow it),
    `metaReadFailed` (try again), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsMetaAdsetsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsMetaAdsetsResponse200]:
    """A Meta ad account's ad sets with their status, daily budget and 7-day spend (METABUILD).

     Gated on `ads.view`. Read from Meta now (docs/1006 §Meta App Review): every ad set that is not
    deleted or archived. `daily_budget_micros` is `null` when the ad set has no daily budget of its own
    (its campaign holds the budget, or a lifetime budget). Needs the connection to have granted
    `ads_management`. Refusals (`422`): `metaOnly`, `metaNeedsScope` (reconnect and allow it),
    `metaReadFailed` (try again), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsMetaAdsetsResponse200]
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
) -> Error | ListAdsMetaAdsetsResponse200 | None:
    """A Meta ad account's ad sets with their status, daily budget and 7-day spend (METABUILD).

     Gated on `ads.view`. Read from Meta now (docs/1006 §Meta App Review): every ad set that is not
    deleted or archived. `daily_budget_micros` is `null` when the ad set has no daily budget of its own
    (its campaign holds the budget, or a lifetime budget). Needs the connection to have granted
    `ads_management`. Refusals (`422`): `metaOnly`, `metaNeedsScope` (reconnect and allow it),
    `metaReadFailed` (try again), `needsReconnect`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsMetaAdsetsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
