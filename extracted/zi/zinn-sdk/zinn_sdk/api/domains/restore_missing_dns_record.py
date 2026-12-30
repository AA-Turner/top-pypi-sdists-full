from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_record import DnsRecord
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    missing_id: UUID,
    *,
    confirm_mail_change: bool | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["confirm_mail_change"] = confirm_mail_change

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/dns/missing-records/{missing_id}/restore".format(
            domain_id=quote(str(domain_id), safe=""),
            missing_id=quote(str(missing_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DnsRecord | Error | None:
    if response.status_code == 201:
        response_201 = DnsRecord.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DnsRecord | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    missing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[DnsRecord | Error]:
    """Put a missing DNS record back at the DNS host.

     Writes the record again with the value, TTL and priority it had. The same rules as `createDnsRecord`
    apply, `confirm_mail_change` included. A record that is back already is not written twice. Audited
    as `domain.dns.missing_record_restored`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        missing_id (UUID):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsRecord | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        missing_id=missing_id,
        confirm_mail_change=confirm_mail_change,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    missing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> DnsRecord | Error | None:
    """Put a missing DNS record back at the DNS host.

     Writes the record again with the value, TTL and priority it had. The same rules as `createDnsRecord`
    apply, `confirm_mail_change` included. A record that is back already is not written twice. Audited
    as `domain.dns.missing_record_restored`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        missing_id (UUID):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsRecord | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        missing_id=missing_id,
        client=client,
        confirm_mail_change=confirm_mail_change,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    missing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[DnsRecord | Error]:
    """Put a missing DNS record back at the DNS host.

     Writes the record again with the value, TTL and priority it had. The same rules as `createDnsRecord`
    apply, `confirm_mail_change` included. A record that is back already is not written twice. Audited
    as `domain.dns.missing_record_restored`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        missing_id (UUID):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsRecord | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        missing_id=missing_id,
        confirm_mail_change=confirm_mail_change,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    missing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    confirm_mail_change: bool | Unset = UNSET,
) -> DnsRecord | Error | None:
    """Put a missing DNS record back at the DNS host.

     Writes the record again with the value, TTL and priority it had. The same rules as `createDnsRecord`
    apply, `confirm_mail_change` included. A record that is back already is not written twice. Audited
    as `domain.dns.missing_record_restored`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        missing_id (UUID):
        confirm_mail_change (bool | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsRecord | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            missing_id=missing_id,
            client=client,
            confirm_mail_change=confirm_mail_change,
        )
    ).parsed
