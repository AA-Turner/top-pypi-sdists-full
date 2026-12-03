from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_cdn_ip_access import SiteCdnIpAccess
from ...models.site_cdn_ip_access_update import SiteCdnIpAccessUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCdnIpAccessUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn/ip-access".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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
    body: SiteCdnIpAccessUpdate,
) -> Response[Error | SiteCdnIpAccess]:
    """Replace a site's edge IP allow and block lists.

     Each entry is an IPv4 or IPv6 address or a CIDR range; entries are normalised and de-duplicated. An
    address may not be on both lists. A range wider than /8 (IPv4) or /16 (IPv6), including `0.0.0.0/0`
    and `::/0`, is refused with `422` (`refusal.edge.ipAccessRangeTooWide`). `block_asns` is optional:
    when absent the site's network list is kept as it is. A reserved or private AS number is refused
    with `422`; a search crawler's network (Google, Microsoft, Yandex, Apple) with
    `refusal.edge.asnBlockProtectedSearch` and the edge's own with `refusal.edge.asnBlockProtectedEdge`,
    both `{asn}`. An empty list removes that rule. A site on a shared preview zone is refused with
    `422`. Audited as `site.cdn.ip_access_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnIpAccessUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnIpAccess]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnIpAccessUpdate,
) -> Error | SiteCdnIpAccess | None:
    """Replace a site's edge IP allow and block lists.

     Each entry is an IPv4 or IPv6 address or a CIDR range; entries are normalised and de-duplicated. An
    address may not be on both lists. A range wider than /8 (IPv4) or /16 (IPv6), including `0.0.0.0/0`
    and `::/0`, is refused with `422` (`refusal.edge.ipAccessRangeTooWide`). `block_asns` is optional:
    when absent the site's network list is kept as it is. A reserved or private AS number is refused
    with `422`; a search crawler's network (Google, Microsoft, Yandex, Apple) with
    `refusal.edge.asnBlockProtectedSearch` and the edge's own with `refusal.edge.asnBlockProtectedEdge`,
    both `{asn}`. An empty list removes that rule. A site on a shared preview zone is refused with
    `422`. Audited as `site.cdn.ip_access_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnIpAccessUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCdnIpAccess
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnIpAccessUpdate,
) -> Response[Error | SiteCdnIpAccess]:
    """Replace a site's edge IP allow and block lists.

     Each entry is an IPv4 or IPv6 address or a CIDR range; entries are normalised and de-duplicated. An
    address may not be on both lists. A range wider than /8 (IPv4) or /16 (IPv6), including `0.0.0.0/0`
    and `::/0`, is refused with `422` (`refusal.edge.ipAccessRangeTooWide`). `block_asns` is optional:
    when absent the site's network list is kept as it is. A reserved or private AS number is refused
    with `422`; a search crawler's network (Google, Microsoft, Yandex, Apple) with
    `refusal.edge.asnBlockProtectedSearch` and the edge's own with `refusal.edge.asnBlockProtectedEdge`,
    both `{asn}`. An empty list removes that rule. A site on a shared preview zone is refused with
    `422`. Audited as `site.cdn.ip_access_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnIpAccessUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCdnIpAccess]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteCdnIpAccessUpdate,
) -> Error | SiteCdnIpAccess | None:
    """Replace a site's edge IP allow and block lists.

     Each entry is an IPv4 or IPv6 address or a CIDR range; entries are normalised and de-duplicated. An
    address may not be on both lists. A range wider than /8 (IPv4) or /16 (IPv6), including `0.0.0.0/0`
    and `::/0`, is refused with `422` (`refusal.edge.ipAccessRangeTooWide`). `block_asns` is optional:
    when absent the site's network list is kept as it is. A reserved or private AS number is refused
    with `422`; a search crawler's network (Google, Microsoft, Yandex, Apple) with
    `refusal.edge.asnBlockProtectedSearch` and the edge's own with `refusal.edge.asnBlockProtectedEdge`,
    both `{asn}`. An empty list removes that rule. A site on a shared preview zone is refused with
    `422`. Audited as `site.cdn.ip_access_updated`. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCdnIpAccessUpdate):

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
            body=body,
        )
    ).parsed
