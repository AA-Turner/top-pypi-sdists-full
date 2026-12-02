from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_seasonal_planner import AdsSeasonalPlanner
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/seasonal".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsSeasonalPlanner | Error | None:
    if response.status_code == 200:
        response_200 = AdsSeasonalPlanner.from_dict(response.json())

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
) -> Response[AdsSeasonalPlanner | Error]:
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
) -> Response[AdsSeasonalPlanner | Error]:
    """The seasonal planner per country — demand by month, thresholds and dated proposals.

     Gated on `ads.view`. Read from our own rows (no network call): every country the account advertises
    in with its demand index by calendar month (100 = the country's average month) and its `source` —
    `history` (the account's own clicks by month and country), `planner` (Keyword Planner monthly search
    volumes, read on the house account where the history is thin) or `none` (no proposal is made from a
    guess). `plans` are the dated proposals ahead of a peak or quiet month: a budget change for the
    month (restored after `ends_on`) and, where the conversion rate moves and the campaigns use Smart
    Bidding, a Google Ads seasonality adjustment for the first days. Every write is an ads change that a
    person approves (`/v1/ads/changes/{id}/approve`). `settings` carries each threshold's value,
    Recommended default and bounds. Measured weekly by the daily audit (Temporal; docs/1006 §81).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSeasonalPlanner | Error]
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
) -> AdsSeasonalPlanner | Error | None:
    """The seasonal planner per country — demand by month, thresholds and dated proposals.

     Gated on `ads.view`. Read from our own rows (no network call): every country the account advertises
    in with its demand index by calendar month (100 = the country's average month) and its `source` —
    `history` (the account's own clicks by month and country), `planner` (Keyword Planner monthly search
    volumes, read on the house account where the history is thin) or `none` (no proposal is made from a
    guess). `plans` are the dated proposals ahead of a peak or quiet month: a budget change for the
    month (restored after `ends_on`) and, where the conversion rate moves and the campaigns use Smart
    Bidding, a Google Ads seasonality adjustment for the first days. Every write is an ads change that a
    person approves (`/v1/ads/changes/{id}/approve`). `settings` carries each threshold's value,
    Recommended default and bounds. Measured weekly by the daily audit (Temporal; docs/1006 §81).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSeasonalPlanner | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsSeasonalPlanner | Error]:
    """The seasonal planner per country — demand by month, thresholds and dated proposals.

     Gated on `ads.view`. Read from our own rows (no network call): every country the account advertises
    in with its demand index by calendar month (100 = the country's average month) and its `source` —
    `history` (the account's own clicks by month and country), `planner` (Keyword Planner monthly search
    volumes, read on the house account where the history is thin) or `none` (no proposal is made from a
    guess). `plans` are the dated proposals ahead of a peak or quiet month: a budget change for the
    month (restored after `ends_on`) and, where the conversion rate moves and the campaigns use Smart
    Bidding, a Google Ads seasonality adjustment for the first days. Every write is an ads change that a
    person approves (`/v1/ads/changes/{id}/approve`). `settings` carries each threshold's value,
    Recommended default and bounds. Measured weekly by the daily audit (Temporal; docs/1006 §81).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsSeasonalPlanner | Error]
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
) -> AdsSeasonalPlanner | Error | None:
    """The seasonal planner per country — demand by month, thresholds and dated proposals.

     Gated on `ads.view`. Read from our own rows (no network call): every country the account advertises
    in with its demand index by calendar month (100 = the country's average month) and its `source` —
    `history` (the account's own clicks by month and country), `planner` (Keyword Planner monthly search
    volumes, read on the house account where the history is thin) or `none` (no proposal is made from a
    guess). `plans` are the dated proposals ahead of a peak or quiet month: a budget change for the
    month (restored after `ends_on`) and, where the conversion rate moves and the campaigns use Smart
    Bidding, a Google Ads seasonality adjustment for the first days. Every write is an ads change that a
    person approves (`/v1/ads/changes/{id}/approve`). `settings` carries each threshold's value,
    Recommended default and bounds. Measured weekly by the daily audit (Temporal; docs/1006 §81).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsSeasonalPlanner | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
