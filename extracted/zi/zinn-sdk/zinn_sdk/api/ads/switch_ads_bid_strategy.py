from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.switch_ads_bid_strategy_response_202 import SwitchAdsBidStrategyResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    campaign_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/bid-ladder/{campaign_id}/switch".format(
            connection_id=quote(str(connection_id), safe=""),
            campaign_id=quote(str(campaign_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SwitchAdsBidStrategyResponse202 | None:
    if response.status_code == 202:
        response_202 = SwitchAdsBidStrategyResponse202.from_dict(response.json())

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
) -> Response[Error | SwitchAdsBidStrategyResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SwitchAdsBidStrategyResponse202]:
    """The one click that moves a campaign the step its ladder row proposes (za-183).

     Gated on `ads.manage`; audit action `ads.bid_ladder_switch`. Only a row whose `verdict` is `up` or
    `down` (`422 notPending` otherwise, while a switch is already waiting, or before `no_switch_until`
    when the serving watch put a switch back). The switch is proposed as a `bids` change and approved in
    one step (the click is the approval); the apply workflow sends it through the same gate as every
    write (kill switches, good standing) with its 30-day Undo. A new target starts at the campaign's own
    last-30-day cost per conversion or return. The 14-day learning freeze starts now.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SwitchAdsBidStrategyResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SwitchAdsBidStrategyResponse202 | None:
    """The one click that moves a campaign the step its ladder row proposes (za-183).

     Gated on `ads.manage`; audit action `ads.bid_ladder_switch`. Only a row whose `verdict` is `up` or
    `down` (`422 notPending` otherwise, while a switch is already waiting, or before `no_switch_until`
    when the serving watch put a switch back). The switch is proposed as a `bids` change and approved in
    one step (the click is the approval); the apply workflow sends it through the same gate as every
    write (kill switches, good standing) with its 30-day Undo. A new target starts at the campaign's own
    last-30-day cost per conversion or return. The 14-day learning freeze starts now.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SwitchAdsBidStrategyResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        campaign_id=campaign_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SwitchAdsBidStrategyResponse202]:
    """The one click that moves a campaign the step its ladder row proposes (za-183).

     Gated on `ads.manage`; audit action `ads.bid_ladder_switch`. Only a row whose `verdict` is `up` or
    `down` (`422 notPending` otherwise, while a switch is already waiting, or before `no_switch_until`
    when the serving watch put a switch back). The switch is proposed as a `bids` change and approved in
    one step (the click is the approval); the apply workflow sends it through the same gate as every
    write (kill switches, good standing) with its 30-day Undo. A new target starts at the campaign's own
    last-30-day cost per conversion or return. The 14-day learning freeze starts now.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SwitchAdsBidStrategyResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        campaign_id=campaign_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    campaign_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SwitchAdsBidStrategyResponse202 | None:
    """The one click that moves a campaign the step its ladder row proposes (za-183).

     Gated on `ads.manage`; audit action `ads.bid_ladder_switch`. Only a row whose `verdict` is `up` or
    `down` (`422 notPending` otherwise, while a switch is already waiting, or before `no_switch_until`
    when the serving watch put a switch back). The switch is proposed as a `bids` change and approved in
    one step (the click is the approval); the apply workflow sends it through the same gate as every
    write (kill switches, good standing) with its 30-day Undo. A new target starts at the campaign's own
    last-30-day cost per conversion or return. The 14-day learning freeze starts now.

    Args:
        connection_id (UUID):
        campaign_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SwitchAdsBidStrategyResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            campaign_id=campaign_id,
            client=client,
        )
    ).parsed
