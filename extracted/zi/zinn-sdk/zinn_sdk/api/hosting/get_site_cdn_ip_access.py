from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_ip_access import SiteCdnIpAccess
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/ip-access".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCdnIpAccess | None:
    if response.status_code == 200:
        response_200 = SiteCdnIpAccess.from_dict(response.json())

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

    if response.status_code == 502:
        response_502 = Error.from_dict(response.json())

        return response_502

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCdnIpAccess]:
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
) -> Response[Error | SiteCdnIpAccess]:
    """Read a site's edge IP allow and block lists.

     Addresses on `allow` skip every other firewall rule for the site (country block, flood challenge,
    the customer's own rules); addresses on `block` are refused at the edge. Scoped to the site's own
    hostnames (and `www.` only when that name is the site's), never the whole zone. `supported` is
    `false` when the site's CDN cannot express firewall rules. `block_asns` are whole networks (AS
    numbers) refused at the edge; an address on `allow` still gets through. `asn_presets` maps each one-
    click preset key (`datacentre`: data-centre and VPN-exit networks, never a search crawler's, a
    webhook sender's or our own fleet's) to its AS numbers. A site on a shared preview zone is refused
    with `422` (`refusal.edge.siteUsesSharedPreview2`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnIpAccess]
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
) -> Error | SiteCdnIpAccess | None:
    """Read a site's edge IP allow and block lists.

     Addresses on `allow` skip every other firewall rule for the site (country block, flood challenge,
    the customer's own rules); addresses on `block` are refused at the edge. Scoped to the site's own
    hostnames (and `www.` only when that name is the site's), never the whole zone. `supported` is
    `false` when the site's CDN cannot express firewall rules. `block_asns` are whole networks (AS
    numbers) refused at the edge; an address on `allow` still gets through. `asn_presets` maps each one-
    click preset key (`datacentre`: data-centre and VPN-exit networks, never a search crawler's, a
    webhook sender's or our own fleet's) to its AS numbers. A site on a shared preview zone is refused
    with `422` (`refusal.edge.siteUsesSharedPreview2`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnIpAccess
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCdnIpAccess]:
    """Read a site's edge IP allow and block lists.

     Addresses on `allow` skip every other firewall rule for the site (country block, flood challenge,
    the customer's own rules); addresses on `block` are refused at the edge. Scoped to the site's own
    hostnames (and `www.` only when that name is the site's), never the whole zone. `supported` is
    `false` when the site's CDN cannot express firewall rules. `block_asns` are whole networks (AS
    numbers) refused at the edge; an address on `allow` still gets through. `asn_presets` maps each one-
    click preset key (`datacentre`: data-centre and VPN-exit networks, never a search crawler's, a
    webhook sender's or our own fleet's) to its AS numbers. A site on a shared preview zone is refused
    with `422` (`refusal.edge.siteUsesSharedPreview2`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnIpAccess]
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
) -> Error | SiteCdnIpAccess | None:
    """Read a site's edge IP allow and block lists.

     Addresses on `allow` skip every other firewall rule for the site (country block, flood challenge,
    the customer's own rules); addresses on `block` are refused at the edge. Scoped to the site's own
    hostnames (and `www.` only when that name is the site's), never the whole zone. `supported` is
    `false` when the site's CDN cannot express firewall rules. `block_asns` are whole networks (AS
    numbers) refused at the edge; an address on `allow` still gets through. `asn_presets` maps each one-
    click preset key (`datacentre`: data-centre and VPN-exit networks, never a search crawler's, a
    webhook sender's or our own fleet's) to its AS numbers. A site on a shared preview zone is refused
    with `422` (`refusal.edge.siteUsesSharedPreview2`). Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnIpAccess
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
