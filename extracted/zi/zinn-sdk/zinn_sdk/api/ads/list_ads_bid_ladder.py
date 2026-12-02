from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_bid_ladder_response_200 import ListAdsBidLadderResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/bid-ladder".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsBidLadderResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsBidLadderResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsBidLadderResponse200]:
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
) -> Response[Error | ListAdsBidLadderResponse200]:
    """Every campaign's bid-strategy step, verdict, figures and learning freeze (za-183).

     Gated on `ads.view`. One row per campaign, refreshed by the connection's daily audit (docs/1006 §39)
    — never a network call in the request. The ladder is clicks → Maximise conversions → target CPA (or
    target ROAS for a campaign that sends values), one step at a time; each step needs the network's
    published minimum conversions times our 1.5 margin (`need` in `window_days`; `vendor_min` and
    `source` say whose figure it is, `verified` when it was read). `verdict`: `up` / `down` (a one-click
    switch), `not_yet`, `top`, `learning` (switched in the last 14 days: no automatic budget raise, bid,
    keyword, negative or pause touches it until `frozen_until`), `kept` (a portfolio strategy, a goal
    the customer chose, or a type that picks its own bidding). `review` is the measured result 14 days
    after a switch. Steps first, `kept` last; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsBidLadderResponse200]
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
) -> Error | ListAdsBidLadderResponse200 | None:
    """Every campaign's bid-strategy step, verdict, figures and learning freeze (za-183).

     Gated on `ads.view`. One row per campaign, refreshed by the connection's daily audit (docs/1006 §39)
    — never a network call in the request. The ladder is clicks → Maximise conversions → target CPA (or
    target ROAS for a campaign that sends values), one step at a time; each step needs the network's
    published minimum conversions times our 1.5 margin (`need` in `window_days`; `vendor_min` and
    `source` say whose figure it is, `verified` when it was read). `verdict`: `up` / `down` (a one-click
    switch), `not_yet`, `top`, `learning` (switched in the last 14 days: no automatic budget raise, bid,
    keyword, negative or pause touches it until `frozen_until`), `kept` (a portfolio strategy, a goal
    the customer chose, or a type that picks its own bidding). `review` is the measured result 14 days
    after a switch. Steps first, `kept` last; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsBidLadderResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsBidLadderResponse200]:
    """Every campaign's bid-strategy step, verdict, figures and learning freeze (za-183).

     Gated on `ads.view`. One row per campaign, refreshed by the connection's daily audit (docs/1006 §39)
    — never a network call in the request. The ladder is clicks → Maximise conversions → target CPA (or
    target ROAS for a campaign that sends values), one step at a time; each step needs the network's
    published minimum conversions times our 1.5 margin (`need` in `window_days`; `vendor_min` and
    `source` say whose figure it is, `verified` when it was read). `verdict`: `up` / `down` (a one-click
    switch), `not_yet`, `top`, `learning` (switched in the last 14 days: no automatic budget raise, bid,
    keyword, negative or pause touches it until `frozen_until`), `kept` (a portfolio strategy, a goal
    the customer chose, or a type that picks its own bidding). `review` is the measured result 14 days
    after a switch. Steps first, `kept` last; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsBidLadderResponse200]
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
) -> Error | ListAdsBidLadderResponse200 | None:
    """Every campaign's bid-strategy step, verdict, figures and learning freeze (za-183).

     Gated on `ads.view`. One row per campaign, refreshed by the connection's daily audit (docs/1006 §39)
    — never a network call in the request. The ladder is clicks → Maximise conversions → target CPA (or
    target ROAS for a campaign that sends values), one step at a time; each step needs the network's
    published minimum conversions times our 1.5 margin (`need` in `window_days`; `vendor_min` and
    `source` say whose figure it is, `verified` when it was read). `verdict`: `up` / `down` (a one-click
    switch), `not_yet`, `top`, `learning` (switched in the last 14 days: no automatic budget raise, bid,
    keyword, negative or pause touches it until `frozen_until`), `kept` (a portfolio strategy, a goal
    the customer chose, or a type that picks its own bidding). `review` is the measured result 14 days
    after a switch. Steps first, `kept` last; at most 500.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsBidLadderResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
