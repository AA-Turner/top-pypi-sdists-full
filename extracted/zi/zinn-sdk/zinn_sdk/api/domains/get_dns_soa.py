from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_soa import DnsSoa
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dns/soa".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DnsSoa | Error | None:
    if response.status_code == 200:
        response_200 = DnsSoa.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DnsSoa | Error]:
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
) -> Response[DnsSoa | Error]:
    """Read a domain's zone SOA (read-only).

     The zone's start-of-authority record as its own authoritative nameservers serve it — the provider's
    nameserver pair when it has one (`ns1`/`ns2.zinndigital.com`), else our zone's own pair as the last
    delegation reading recorded it (`expected`), and only then the domain's delegation, so the SOA comes
    from the same zone the records list shows (P6e-064). `nameservers` names the servers asked. Read-
    only: the provider owns the SOA and bumps its serial on every change, so it is never written through
    the record editor. Requires `sites.view`, RLS-scoped. `soa` is `null` only when there are no
    nameservers to ask; a read that could not be made is a `503`, never an empty answer.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsSoa | Error]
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
) -> DnsSoa | Error | None:
    """Read a domain's zone SOA (read-only).

     The zone's start-of-authority record as its own authoritative nameservers serve it — the provider's
    nameserver pair when it has one (`ns1`/`ns2.zinndigital.com`), else our zone's own pair as the last
    delegation reading recorded it (`expected`), and only then the domain's delegation, so the SOA comes
    from the same zone the records list shows (P6e-064). `nameservers` names the servers asked. Read-
    only: the provider owns the SOA and bumps its serial on every change, so it is never written through
    the record editor. Requires `sites.view`, RLS-scoped. `soa` is `null` only when there are no
    nameservers to ask; a read that could not be made is a `503`, never an empty answer.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsSoa | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsSoa | Error]:
    """Read a domain's zone SOA (read-only).

     The zone's start-of-authority record as its own authoritative nameservers serve it — the provider's
    nameserver pair when it has one (`ns1`/`ns2.zinndigital.com`), else our zone's own pair as the last
    delegation reading recorded it (`expected`), and only then the domain's delegation, so the SOA comes
    from the same zone the records list shows (P6e-064). `nameservers` names the servers asked. Read-
    only: the provider owns the SOA and bumps its serial on every change, so it is never written through
    the record editor. Requires `sites.view`, RLS-scoped. `soa` is `null` only when there are no
    nameservers to ask; a read that could not be made is a `503`, never an empty answer.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsSoa | Error]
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
) -> DnsSoa | Error | None:
    """Read a domain's zone SOA (read-only).

     The zone's start-of-authority record as its own authoritative nameservers serve it — the provider's
    nameserver pair when it has one (`ns1`/`ns2.zinndigital.com`), else our zone's own pair as the last
    delegation reading recorded it (`expected`), and only then the domain's delegation, so the SOA comes
    from the same zone the records list shows (P6e-064). `nameservers` names the servers asked. Read-
    only: the provider owns the SOA and bumps its serial on every change, so it is never written through
    the record editor. Requires `sites.view`, RLS-scoped. `soa` is `null` only when there are no
    nameservers to ask; a read that could not be made is a `503`, never an empty answer.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsSoa | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
