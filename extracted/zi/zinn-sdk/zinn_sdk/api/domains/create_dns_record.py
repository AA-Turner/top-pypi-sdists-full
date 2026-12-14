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
    *,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["confirm_mail_change"] = confirm_mail_change

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/{domain_id}/dns/records".format(
            domain_id=quote(str(domain_id), safe=""),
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
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | DnsRecord | Error]:
    """Create a DNS record.

     Adds a record to the domain's hosted zone. Requires `domains.dns.manage`. On the Footprint-Free line
    an A/AAAA record (or a `CNAME` to an IP literal, which resolves to one) is refused with a 422 —
    those are platform-managed. A `CNAME` at the zone apex (`@`) is refused with a 422
    (`refusal.dns.apexAliasNotSupported`) unless the record list's `apex_alias` is `true` for this
    zone's network (P6e-023).

    **Adding an apex `MX` is not additive**. MX preference is lowest-number-wins, so a new record at or
    below the best existing preference takes delivery away from the host the customer's mail reaches
    today, without removing its record. That is refused `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true`; a strictly higher preference number is an ordinary backup MX and is
    allowed, as is the first `MX` on a domain that has none.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        body=body,
        confirm_mail_change=confirm_mail_change,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | DnsRecord | Error | None:
    """Create a DNS record.

     Adds a record to the domain's hosted zone. Requires `domains.dns.manage`. On the Footprint-Free line
    an A/AAAA record (or a `CNAME` to an IP literal, which resolves to one) is refused with a 422 —
    those are platform-managed. A `CNAME` at the zone apex (`@`) is refused with a 422
    (`refusal.dns.apexAliasNotSupported`) unless the record list's `apex_alias` is `true` for this
    zone's network (P6e-023).

    **Adding an apex `MX` is not additive**. MX preference is lowest-number-wins, so a new record at or
    below the best existing preference takes delivery away from the host the customer's mail reaches
    today, without removing its record. That is refused `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true`; a strictly higher preference number is an ordinary backup MX and is
    allowed, as is the first `MX` on a domain that has none.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        client=client,
        body=body,
        confirm_mail_change=confirm_mail_change,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Response[Any | DnsRecord | Error]:
    """Create a DNS record.

     Adds a record to the domain's hosted zone. Requires `domains.dns.manage`. On the Footprint-Free line
    an A/AAAA record (or a `CNAME` to an IP literal, which resolves to one) is refused with a 422 —
    those are platform-managed. A `CNAME` at the zone apex (`@`) is refused with a 422
    (`refusal.dns.apexAliasNotSupported`) unless the record list's `apex_alias` is `true` for this
    zone's network (P6e-023).

    **Adding an apex `MX` is not additive**. MX preference is lowest-number-wins, so a new record at or
    below the best existing preference takes delivery away from the host the customer's mail reaches
    today, without removing its record. That is refused `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true`; a strictly higher preference number is an ordinary backup MX and is
    allowed, as is the first `MX` on a domain that has none.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        body=body,
        confirm_mail_change=confirm_mail_change,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DnsRecordWrite,
    confirm_mail_change: bool | Unset = UNSET,
) -> Any | DnsRecord | Error | None:
    """Create a DNS record.

     Adds a record to the domain's hosted zone. Requires `domains.dns.manage`. On the Footprint-Free line
    an A/AAAA record (or a `CNAME` to an IP literal, which resolves to one) is refused with a 422 —
    those are platform-managed. A `CNAME` at the zone apex (`@`) is refused with a 422
    (`refusal.dns.apexAliasNotSupported`) unless the record list's `apex_alias` is `true` for this
    zone's network (P6e-023).

    **Adding an apex `MX` is not additive**. MX preference is lowest-number-wins, so a new record at or
    below the best existing preference takes delivery away from the host the customer's mail reaches
    today, without removing its record. That is refused `409 MAIL_CHANGE_REFUSED` unless
    `confirm_mail_change=true`; a strictly higher preference number is an ordinary backup MX and is
    allowed, as is the first `MX` on a domain that has none.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
            client=client,
            body=body,
            confirm_mail_change=confirm_mail_change,
        )
    ).parsed
