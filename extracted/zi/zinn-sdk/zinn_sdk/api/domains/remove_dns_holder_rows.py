from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_holder_rows_removed import DnsHolderRowsRemoved
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/dns/holder-rows/remove".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DnsHolderRowsRemoved | Error | None:
    if response.status_code == 200:
        response_200 = DnsHolderRowsRemoved.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DnsHolderRowsRemoved | Error]:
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
) -> Response[DnsHolderRowsRemoved | Error]:
    """Remove the parking-holder rows from a hostname that also points at the site.

     s1014 DNSSTATE. A hostname publishing BOTH the parking holder's addresses and the site's own target
    sends some visitors to the holder page. This deletes only the holder rows at a name that, re-read
    from the DNS provider now, still carries a non-holder target; a name holding only holder rows (a
    parked name) is never touched, and the client sends no list. Answers what was removed (empty when
    nothing was mixed). Audited as `domain.dns.holder_rows_removed`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsHolderRowsRemoved | Error]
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
) -> DnsHolderRowsRemoved | Error | None:
    """Remove the parking-holder rows from a hostname that also points at the site.

     s1014 DNSSTATE. A hostname publishing BOTH the parking holder's addresses and the site's own target
    sends some visitors to the holder page. This deletes only the holder rows at a name that, re-read
    from the DNS provider now, still carries a non-holder target; a name holding only holder rows (a
    parked name) is never touched, and the client sends no list. Answers what was removed (empty when
    nothing was mixed). Audited as `domain.dns.holder_rows_removed`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsHolderRowsRemoved | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsHolderRowsRemoved | Error]:
    """Remove the parking-holder rows from a hostname that also points at the site.

     s1014 DNSSTATE. A hostname publishing BOTH the parking holder's addresses and the site's own target
    sends some visitors to the holder page. This deletes only the holder rows at a name that, re-read
    from the DNS provider now, still carries a non-holder target; a name holding only holder rows (a
    parked name) is never touched, and the client sends no list. Answers what was removed (empty when
    nothing was mixed). Audited as `domain.dns.holder_rows_removed`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsHolderRowsRemoved | Error]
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
) -> DnsHolderRowsRemoved | Error | None:
    """Remove the parking-holder rows from a hostname that also points at the site.

     s1014 DNSSTATE. A hostname publishing BOTH the parking holder's addresses and the site's own target
    sends some visitors to the holder page. This deletes only the holder rows at a name that, re-read
    from the DNS provider now, still carries a non-holder target; a name holding only holder rows (a
    parked name) is never touched, and the client sends no list. Answers what was removed (empty when
    nothing was mixed). Audited as `domain.dns.holder_rows_removed`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsHolderRowsRemoved | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
