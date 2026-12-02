from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_offers import SiteCdnOffers
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/offers".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCdnOffers | None:
    if response.status_code == 200:
        response_200 = SiteCdnOffers.from_dict(response.json())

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
) -> Response[Error | SiteCdnOffers]:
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
) -> Response[Error | SiteCdnOffers]:
    """The CDNs this site's product line can actually buy.

     Keyed on the **pair** `(product line, vendor)`, never on the vendor alone. The same network is a
    different product on different lines: Bunny on Footprint-Free is platform-managed footprint
    machinery and is included, while Bunny on mainstream is a speed upgrade the customer pays for. A
    catalogue keyed on the vendor has one answer for both, and whichever answer it gives is wrong for
    one line — either a mainstream customer gets a paid upgrade free, or a Footprint-Free customer is
    asked to buy the CDN their product already is.

    Every offer **names its network** (`vendor` + `label`), Footprint-Free included: the customer picks
    the network (owner rulings 2026-09-09 and 2026-11-26). What stays hidden on a managed line is the
    pool ACCOUNT a site sits on, never the network. The one unnamed row is the free CDN's `included`
    offer off the managed lines, whose `vendor` and `label` are omitted entirely rather than blanked.

    `region_weights` is how a flat allowance stays honest across geography. A gigabyte served to Africa
    costs us six times one served to Frankfurt, so allowance is denominated in base-region-equivalent
    gigabytes and dearer regions spend it faster. That makes `allowance_gb x base_rate` the exact worst
    case whatever traffic mix the customer serves. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnOffers]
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
) -> Error | SiteCdnOffers | None:
    """The CDNs this site's product line can actually buy.

     Keyed on the **pair** `(product line, vendor)`, never on the vendor alone. The same network is a
    different product on different lines: Bunny on Footprint-Free is platform-managed footprint
    machinery and is included, while Bunny on mainstream is a speed upgrade the customer pays for. A
    catalogue keyed on the vendor has one answer for both, and whichever answer it gives is wrong for
    one line — either a mainstream customer gets a paid upgrade free, or a Footprint-Free customer is
    asked to buy the CDN their product already is.

    Every offer **names its network** (`vendor` + `label`), Footprint-Free included: the customer picks
    the network (owner rulings 2026-09-09 and 2026-11-26). What stays hidden on a managed line is the
    pool ACCOUNT a site sits on, never the network. The one unnamed row is the free CDN's `included`
    offer off the managed lines, whose `vendor` and `label` are omitted entirely rather than blanked.

    `region_weights` is how a flat allowance stays honest across geography. A gigabyte served to Africa
    costs us six times one served to Frankfurt, so allowance is denominated in base-region-equivalent
    gigabytes and dearer regions spend it faster. That makes `allowance_gb x base_rate` the exact worst
    case whatever traffic mix the customer serves. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnOffers
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnOffers]:
    """The CDNs this site's product line can actually buy.

     Keyed on the **pair** `(product line, vendor)`, never on the vendor alone. The same network is a
    different product on different lines: Bunny on Footprint-Free is platform-managed footprint
    machinery and is included, while Bunny on mainstream is a speed upgrade the customer pays for. A
    catalogue keyed on the vendor has one answer for both, and whichever answer it gives is wrong for
    one line — either a mainstream customer gets a paid upgrade free, or a Footprint-Free customer is
    asked to buy the CDN their product already is.

    Every offer **names its network** (`vendor` + `label`), Footprint-Free included: the customer picks
    the network (owner rulings 2026-09-09 and 2026-11-26). What stays hidden on a managed line is the
    pool ACCOUNT a site sits on, never the network. The one unnamed row is the free CDN's `included`
    offer off the managed lines, whose `vendor` and `label` are omitted entirely rather than blanked.

    `region_weights` is how a flat allowance stays honest across geography. A gigabyte served to Africa
    costs us six times one served to Frankfurt, so allowance is denominated in base-region-equivalent
    gigabytes and dearer regions spend it faster. That makes `allowance_gb x base_rate` the exact worst
    case whatever traffic mix the customer serves. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnOffers]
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
) -> Error | SiteCdnOffers | None:
    """The CDNs this site's product line can actually buy.

     Keyed on the **pair** `(product line, vendor)`, never on the vendor alone. The same network is a
    different product on different lines: Bunny on Footprint-Free is platform-managed footprint
    machinery and is included, while Bunny on mainstream is a speed upgrade the customer pays for. A
    catalogue keyed on the vendor has one answer for both, and whichever answer it gives is wrong for
    one line — either a mainstream customer gets a paid upgrade free, or a Footprint-Free customer is
    asked to buy the CDN their product already is.

    Every offer **names its network** (`vendor` + `label`), Footprint-Free included: the customer picks
    the network (owner rulings 2026-09-09 and 2026-11-26). What stays hidden on a managed line is the
    pool ACCOUNT a site sits on, never the network. The one unnamed row is the free CDN's `included`
    offer off the managed lines, whose `vendor` and `label` are omitted entirely rather than blanked.

    `region_weights` is how a flat allowance stays honest across geography. A gigabyte served to Africa
    costs us six times one served to Frankfurt, so allowance is denominated in base-region-equivalent
    gigabytes and dearer regions spend it faster. That makes `allowance_gb x base_rate` the exact worst
    case whatever traffic mix the customer serves. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnOffers
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
