from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_surge_boost import SiteSurgeBoost
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/surge-boost".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSurgeBoost | None:
    if response.status_code == 200:
        response_200 = SiteSurgeBoost.from_dict(response.json())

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
) -> Response[Error | SiteSurgeBoost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSurgeBoost]:
    """Read a website's surge autoboost set-up, prices, monthly spend and recent surges.

     Surge autoboost (P7-260, [A253] [A269] [A288]): when a website meets its server limits under a real
    traffic surge (not an attack, not sustained growth), it can be raised one, two or three rungs for
    one day, paid in advance from Zinn® credit at the moment the boost starts, all or nothing. No credit
    means no boost and nothing is billed later. The three levels are catalogue rows
    (`surge_boost_level_1`..`surge_boost_level_3`); a monthly cap (default USD 15.99, at most USD
    106.99) bounds the spend. Returns whether it is offered (a live website on our own servers, never a
    reseller's client), the set-up, the prices in USD cents, this month's spend, the level running now
    (0 = none) and the last five surge episodes, each with its measured numbers, its outcome and the ONE
    offer that fits it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSurgeBoost]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSurgeBoost | None:
    """Read a website's surge autoboost set-up, prices, monthly spend and recent surges.

     Surge autoboost (P7-260, [A253] [A269] [A288]): when a website meets its server limits under a real
    traffic surge (not an attack, not sustained growth), it can be raised one, two or three rungs for
    one day, paid in advance from Zinn® credit at the moment the boost starts, all or nothing. No credit
    means no boost and nothing is billed later. The three levels are catalogue rows
    (`surge_boost_level_1`..`surge_boost_level_3`); a monthly cap (default USD 15.99, at most USD
    106.99) bounds the spend. Returns whether it is offered (a live website on our own servers, never a
    reseller's client), the set-up, the prices in USD cents, this month's spend, the level running now
    (0 = none) and the last five surge episodes, each with its measured numbers, its outcome and the ONE
    offer that fits it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSurgeBoost
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSurgeBoost]:
    """Read a website's surge autoboost set-up, prices, monthly spend and recent surges.

     Surge autoboost (P7-260, [A253] [A269] [A288]): when a website meets its server limits under a real
    traffic surge (not an attack, not sustained growth), it can be raised one, two or three rungs for
    one day, paid in advance from Zinn® credit at the moment the boost starts, all or nothing. No credit
    means no boost and nothing is billed later. The three levels are catalogue rows
    (`surge_boost_level_1`..`surge_boost_level_3`); a monthly cap (default USD 15.99, at most USD
    106.99) bounds the spend. Returns whether it is offered (a live website on our own servers, never a
    reseller's client), the set-up, the prices in USD cents, this month's spend, the level running now
    (0 = none) and the last five surge episodes, each with its measured numbers, its outcome and the ONE
    offer that fits it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSurgeBoost]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSurgeBoost | None:
    """Read a website's surge autoboost set-up, prices, monthly spend and recent surges.

     Surge autoboost (P7-260, [A253] [A269] [A288]): when a website meets its server limits under a real
    traffic surge (not an attack, not sustained growth), it can be raised one, two or three rungs for
    one day, paid in advance from Zinn® credit at the moment the boost starts, all or nothing. No credit
    means no boost and nothing is billed later. The three levels are catalogue rows
    (`surge_boost_level_1`..`surge_boost_level_3`); a monthly cap (default USD 15.99, at most USD
    106.99) bounds the spend. Returns whether it is offered (a live website on our own servers, never a
    reseller's client), the set-up, the prices in USD cents, this month's spend, the level running now
    (0 = none) and the last five surge episodes, each with its measured numbers, its outcome and the ONE
    offer that fits it. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSurgeBoost
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
