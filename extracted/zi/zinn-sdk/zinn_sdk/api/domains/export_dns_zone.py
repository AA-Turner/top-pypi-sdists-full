from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_zone_file import DnsZoneFile
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dns/zone-file".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DnsZoneFile | Error | None:
    if response.status_code == 200:
        response_200 = DnsZoneFile.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DnsZoneFile | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsZoneFile | Error]:
    """Export a domain's DNS zone as a standard zone file.

     The domain's DNS records as one RFC 1035 zone file, ready to keep, compare or load into another DNS
    provider: `$ORIGIN` and `$TTL` first, owner names relative to the zone (`@` is the apex), host
    targets fully qualified with a final dot, and a TXT value longer than 255 bytes split into quoted
    strings. The SOA is left out (the provider manages it). It holds every record the record list shows
    across all of its pages, with the same product-line filter: a Footprint-Free domain never exports
    the platform address records the editor hides. Requires `sites.view`, RLS-scoped. The same two 404s
    as the record list: `NOT_FOUND` (no such domain in your scope) and `DNS_NOT_HOSTED` (we do not host
    this domain's DNS, so there is no zone to export).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsZoneFile | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DnsZoneFile | Error | None:
    """Export a domain's DNS zone as a standard zone file.

     The domain's DNS records as one RFC 1035 zone file, ready to keep, compare or load into another DNS
    provider: `$ORIGIN` and `$TTL` first, owner names relative to the zone (`@` is the apex), host
    targets fully qualified with a final dot, and a TXT value longer than 255 bytes split into quoted
    strings. The SOA is left out (the provider manages it). It holds every record the record list shows
    across all of its pages, with the same product-line filter: a Footprint-Free domain never exports
    the platform address records the editor hides. Requires `sites.view`, RLS-scoped. The same two 404s
    as the record list: `NOT_FOUND` (no such domain in your scope) and `DNS_NOT_HOSTED` (we do not host
    this domain's DNS, so there is no zone to export).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsZoneFile | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsZoneFile | Error]:
    """Export a domain's DNS zone as a standard zone file.

     The domain's DNS records as one RFC 1035 zone file, ready to keep, compare or load into another DNS
    provider: `$ORIGIN` and `$TTL` first, owner names relative to the zone (`@` is the apex), host
    targets fully qualified with a final dot, and a TXT value longer than 255 bytes split into quoted
    strings. The SOA is left out (the provider manages it). It holds every record the record list shows
    across all of its pages, with the same product-line filter: a Footprint-Free domain never exports
    the platform address records the editor hides. Requires `sites.view`, RLS-scoped. The same two 404s
    as the record list: `NOT_FOUND` (no such domain in your scope) and `DNS_NOT_HOSTED` (we do not host
    this domain's DNS, so there is no zone to export).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsZoneFile | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> DnsZoneFile | Error | None:
    """Export a domain's DNS zone as a standard zone file.

     The domain's DNS records as one RFC 1035 zone file, ready to keep, compare or load into another DNS
    provider: `$ORIGIN` and `$TTL` first, owner names relative to the zone (`@` is the apex), host
    targets fully qualified with a final dot, and a TXT value longer than 255 bytes split into quoted
    strings. The SOA is left out (the provider manages it). It holds every record the record list shows
    across all of its pages, with the same product-line filter: a Footprint-Free domain never exports
    the platform address records the editor hides. Requires `sites.view`, RLS-scoped. The same two 404s
    as the record list: `NOT_FOUND` (no such domain in your scope) and `DNS_NOT_HOSTED` (we do not host
    this domain's DNS, so there is no zone to export).

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsZoneFile | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
