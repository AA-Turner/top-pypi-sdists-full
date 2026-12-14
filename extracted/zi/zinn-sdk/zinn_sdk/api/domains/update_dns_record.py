from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_record import DnsRecord
from ...models.dns_record_write import DnsRecordWrite
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    record_id: str,
    *,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["confirm_mail_change"] = confirm_mail_change

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/domains/{domain_id}/dns/records/{record_id}".format(
            domain_id=quote(str(domain_id), safe=""),
            record_id=quote(str(record_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | DnsRecord | Error | None:
    if response.status_code == 200:
        response_200 = DnsRecord.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 502:
        response_502 = cast(Any, None)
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
) -> Response[Any | DnsRecord | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | DnsRecord | Error]:
    """Update a DNS record.

     Replaces the record `recordId` in the domain's hosted zone. Requires `domains.dns.manage`. A record
    hidden from the caller's product line (an A/AAAA on the Footprint-Free line) is indistinguishable
    from an absent one — a 404 — so it cannot be probed by id (register #93). Editing a record into a
    `CNAME` at the zone apex is refused with a 422 (`refusal.dns.apexAliasNotSupported`) unless the
    record list's `apex_alias` is `true` for this zone's network (P6e-023).

    **Repointing a live apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true` — it silently stops the customer's email reaching the mailboxes it
    reaches today, which is data loss rather than a configuration change. So is moving the only apex
    `MX` onto a subdomain: the record survives, the domain's mail does not. A change that alters only
    TTL or preference is not refused, because mail still arrives at the same host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):
        body (DnsRecordWrite): Create/replace a DNS record. Priority is required for
            MX/SRV/SVCB/HTTPS and rejected otherwise. The value of a structured type (SRV, CAA, TLSA,
            PTR, SVCB, HTTPS) must fit its grammar (see `DnsRecordType`) or the write is a `422`
            naming the field; it is stored in the canonical spelling. A value the provider itself
            refuses is a `422` (`refusal.dns.recordRejected`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DnsRecord | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
        body=body,
        confirm_mail_change=confirm_mail_change,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | DnsRecord | Error | None:
    """Update a DNS record.

     Replaces the record `recordId` in the domain's hosted zone. Requires `domains.dns.manage`. A record
    hidden from the caller's product line (an A/AAAA on the Footprint-Free line) is indistinguishable
    from an absent one — a 404 — so it cannot be probed by id (register #93). Editing a record into a
    `CNAME` at the zone apex is refused with a 422 (`refusal.dns.apexAliasNotSupported`) unless the
    record list's `apex_alias` is `true` for this zone's network (P6e-023).

    **Repointing a live apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true` — it silently stops the customer's email reaching the mailboxes it
    reaches today, which is data loss rather than a configuration change. So is moving the only apex
    `MX` onto a subdomain: the record survives, the domain's mail does not. A change that alters only
    TTL or preference is not refused, because mail still arrives at the same host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):
        body (DnsRecordWrite): Create/replace a DNS record. Priority is required for
            MX/SRV/SVCB/HTTPS and rejected otherwise. The value of a structured type (SRV, CAA, TLSA,
            PTR, SVCB, HTTPS) must fit its grammar (see `DnsRecordType`) or the write is a `422`
            naming the field; it is stored in the canonical spelling. A value the provider itself
            refuses is a `422` (`refusal.dns.recordRejected`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DnsRecord | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        record_id=record_id,
        client=client,
        body=body,
        confirm_mail_change=confirm_mail_change,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | DnsRecord | Error]:
    """Update a DNS record.

     Replaces the record `recordId` in the domain's hosted zone. Requires `domains.dns.manage`. A record
    hidden from the caller's product line (an A/AAAA on the Footprint-Free line) is indistinguishable
    from an absent one — a 404 — so it cannot be probed by id (register #93). Editing a record into a
    `CNAME` at the zone apex is refused with a 422 (`refusal.dns.apexAliasNotSupported`) unless the
    record list's `apex_alias` is `true` for this zone's network (P6e-023).

    **Repointing a live apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true` — it silently stops the customer's email reaching the mailboxes it
    reaches today, which is data loss rather than a configuration change. So is moving the only apex
    `MX` onto a subdomain: the record survives, the domain's mail does not. A change that alters only
    TTL or preference is not refused, because mail still arrives at the same host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):
        body (DnsRecordWrite): Create/replace a DNS record. Priority is required for
            MX/SRV/SVCB/HTTPS and rejected otherwise. The value of a structured type (SRV, CAA, TLSA,
            PTR, SVCB, HTTPS) must fit its grammar (see `DnsRecordType`) or the write is a `422`
            naming the field; it is stored in the canonical spelling. A value the provider itself
            refuses is a `422` (`refusal.dns.recordRejected`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DnsRecord | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
        body=body,
        confirm_mail_change=confirm_mail_change,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | DnsRecord | Error | None:
    """Update a DNS record.

     Replaces the record `recordId` in the domain's hosted zone. Requires `domains.dns.manage`. A record
    hidden from the caller's product line (an A/AAAA on the Footprint-Free line) is indistinguishable
    from an absent one — a 404 — so it cannot be probed by id (register #93). Editing a record into a
    `CNAME` at the zone apex is refused with a 422 (`refusal.dns.apexAliasNotSupported`) unless the
    record list's `apex_alias` is `true` for this zone's network (P6e-023).

    **Repointing a live apex `MX` is refused** `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true` — it silently stops the customer's email reaching the mailboxes it
    reaches today, which is data loss rather than a configuration change. So is moving the only apex
    `MX` onto a subdomain: the record survives, the domain's mail does not. A change that alters only
    TTL or preference is not refused, because mail still arrives at the same host.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):
        confirm_mail_change (bool | Unset):
        body (DnsRecordWrite): Create/replace a DNS record. Priority is required for
            MX/SRV/SVCB/HTTPS and rejected otherwise. The value of a structured type (SRV, CAA, TLSA,
            PTR, SVCB, HTTPS) must fit its grammar (see `DnsRecordType`) or the write is a `422`
            naming the field; it is stored in the canonical spelling. A value the provider itself
            refuses is a `422` (`refusal.dns.recordRejected`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DnsRecord | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            record_id=record_id,
            client=client,
            body=body,
            confirm_mail_change=confirm_mail_change,
        )
    ).parsed
