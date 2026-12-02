from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_resources import PartnerSiteResources
from ...types import Response


def _get_kwargs(
    external_id: str,
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/customers/{external_id}/sites/{site_id}/resources".format(
            external_id=quote(str(external_id), safe=""),
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteResources | None:
    if response.status_code == 200:
        response_200 = PartnerSiteResources.from_dict(response.json())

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
) -> Response[Error | PartnerSiteResources]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSiteResources]:
    """Read a customer's site's resource tier, boost level, usage and the boosts it can buy.

     What one of your customer's sites runs on (`docs/866`): the rung its plan gives (`plan_tier`), the
    boost level it holds, its current limits, what it USED in the last 24 hours (`usage_24h`, `null`
    when metrics are unavailable — never a zero), the boost that sets the level (`held`), and every
    boost level that would lift it higher (`offers`; empty at the top tier). Order an offer's `code` on
    `createPartnerAddonOrder`. Another customer's site is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteResources]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSiteResources | None:
    """Read a customer's site's resource tier, boost level, usage and the boosts it can buy.

     What one of your customer's sites runs on (`docs/866`): the rung its plan gives (`plan_tier`), the
    boost level it holds, its current limits, what it USED in the last 24 hours (`usage_24h`, `null`
    when metrics are unavailable — never a zero), the boost that sets the level (`held`), and every
    boost level that would lift it higher (`offers`; empty at the top tier). Order an offer's `code` on
    `createPartnerAddonOrder`. Another customer's site is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteResources
    """

    return sync_detailed(
        external_id=external_id,
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PartnerSiteResources]:
    """Read a customer's site's resource tier, boost level, usage and the boosts it can buy.

     What one of your customer's sites runs on (`docs/866`): the rung its plan gives (`plan_tier`), the
    boost level it holds, its current limits, what it USED in the last 24 hours (`usage_24h`, `null`
    when metrics are unavailable — never a zero), the boost that sets the level (`held`), and every
    boost level that would lift it higher (`offers`; empty at the top tier). Order an offer's `code` on
    `createPartnerAddonOrder`. Another customer's site is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteResources]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | PartnerSiteResources | None:
    """Read a customer's site's resource tier, boost level, usage and the boosts it can buy.

     What one of your customer's sites runs on (`docs/866`): the rung its plan gives (`plan_tier`), the
    boost level it holds, its current limits, what it USED in the last 24 hours (`usage_24h`, `null`
    when metrics are unavailable — never a zero), the boost that sets the level (`held`), and every
    boost level that would lift it higher (`offers`; empty at the top tier). Order an offer's `code` on
    `createPartnerAddonOrder`. Another customer's site is a `404`. Requires `partner.domains`.

    Args:
        external_id (str):
        site_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteResources
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            site_id=site_id,
            client=client,
        )
    ).parsed
