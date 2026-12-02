from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_paid_geo_response_200 import GetAdsPaidGeoResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/paid-geo".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsPaidGeoResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsPaidGeoResponse200.from_dict(response.json())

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
) -> Response[Error | GetAdsPaidGeoResponse200]:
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
) -> Response[Error | GetAdsPaidGeoResponse200]:
    """Paid revenue by country and by campaign device, and what it proposes (za-168).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §PAIDGEO) —
    never a network call in the request. Only conversion actions on stage 3 of the signal ladder (a
    sale) count: `sales` and `revenue_minor` (integer minor units of `currency`) are PAID-customer
    figures; sign-ups, trials and activations never move a country or a device. Country `verdict`:
    `campaign` (at least `min_sales` sales and `country_share_pct` percent of the account's paid revenue
    — proposed its own campaign), `ownCampaign`, `excluded`, `belowShare`, `learning`. Device `verdict`:
    `up` / `down` (with `proposed_modifier`), `hold`, `learning`, `deviceExcluded`. `outcome`: `queued`,
    `approved`, `alreadyProposed`, `campaignsOff`, `bidsOff`, `refused:adBelowGood`, `noAdGroups`, or
    empty. `state` `noPaidSignal` while the account has fewer than `min_account_sales` paid sales in the
    window (nothing is judged). Every threshold is the customer's own (`value`, `null` = following
    `recommended`). `reading` is `null` before the first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsPaidGeoResponse200]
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
) -> Error | GetAdsPaidGeoResponse200 | None:
    """Paid revenue by country and by campaign device, and what it proposes (za-168).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §PAIDGEO) —
    never a network call in the request. Only conversion actions on stage 3 of the signal ladder (a
    sale) count: `sales` and `revenue_minor` (integer minor units of `currency`) are PAID-customer
    figures; sign-ups, trials and activations never move a country or a device. Country `verdict`:
    `campaign` (at least `min_sales` sales and `country_share_pct` percent of the account's paid revenue
    — proposed its own campaign), `ownCampaign`, `excluded`, `belowShare`, `learning`. Device `verdict`:
    `up` / `down` (with `proposed_modifier`), `hold`, `learning`, `deviceExcluded`. `outcome`: `queued`,
    `approved`, `alreadyProposed`, `campaignsOff`, `bidsOff`, `refused:adBelowGood`, `noAdGroups`, or
    empty. `state` `noPaidSignal` while the account has fewer than `min_account_sales` paid sales in the
    window (nothing is judged). Every threshold is the customer's own (`value`, `null` = following
    `recommended`). `reading` is `null` before the first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsPaidGeoResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetAdsPaidGeoResponse200]:
    """Paid revenue by country and by campaign device, and what it proposes (za-168).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §PAIDGEO) —
    never a network call in the request. Only conversion actions on stage 3 of the signal ladder (a
    sale) count: `sales` and `revenue_minor` (integer minor units of `currency`) are PAID-customer
    figures; sign-ups, trials and activations never move a country or a device. Country `verdict`:
    `campaign` (at least `min_sales` sales and `country_share_pct` percent of the account's paid revenue
    — proposed its own campaign), `ownCampaign`, `excluded`, `belowShare`, `learning`. Device `verdict`:
    `up` / `down` (with `proposed_modifier`), `hold`, `learning`, `deviceExcluded`. `outcome`: `queued`,
    `approved`, `alreadyProposed`, `campaignsOff`, `bidsOff`, `refused:adBelowGood`, `noAdGroups`, or
    empty. `state` `noPaidSignal` while the account has fewer than `min_account_sales` paid sales in the
    window (nothing is judged). Every threshold is the customer's own (`value`, `null` = following
    `recommended`). `reading` is `null` before the first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsPaidGeoResponse200]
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
) -> Error | GetAdsPaidGeoResponse200 | None:
    """Paid revenue by country and by campaign device, and what it proposes (za-168).

     Gated on `ads.view`. The latest reading the connection's daily audit stored (docs/1006 §PAIDGEO) —
    never a network call in the request. Only conversion actions on stage 3 of the signal ladder (a
    sale) count: `sales` and `revenue_minor` (integer minor units of `currency`) are PAID-customer
    figures; sign-ups, trials and activations never move a country or a device. Country `verdict`:
    `campaign` (at least `min_sales` sales and `country_share_pct` percent of the account's paid revenue
    — proposed its own campaign), `ownCampaign`, `excluded`, `belowShare`, `learning`. Device `verdict`:
    `up` / `down` (with `proposed_modifier`), `hold`, `learning`, `deviceExcluded`. `outcome`: `queued`,
    `approved`, `alreadyProposed`, `campaignsOff`, `bidsOff`, `refused:adBelowGood`, `noAdGroups`, or
    empty. `state` `noPaidSignal` while the account has fewer than `min_account_sales` paid sales in the
    window (nothing is judged). Every threshold is the customer's own (`value`, `null` = following
    `recommended`). `reading` is `null` before the first audit.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsPaidGeoResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
