from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_record_list import DnsRecordList
from ...models.error import Error
from ...models.list_dns_records_not_hosted import ListDnsRecordsNotHosted
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    not_hosted: ListDnsRecordsNotHosted | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_not_hosted: str | Unset = UNSET
    if not isinstance(not_hosted, Unset):
        json_not_hosted = not_hosted.value

    params["not_hosted"] = json_not_hosted

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dns/records".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | DnsRecordList | Error | None:
    if response.status_code == 200:
        response_200 = DnsRecordList.from_dict(response.json())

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
) -> Response[Any | DnsRecordList | Error]:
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
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    not_hosted: ListDnsRecordsNotHosted | Unset = UNSET,
) -> Response[Any | DnsRecordList | Error]:
    """List a page of a domain's DNS records.

     The resource records in the domain's hosted authoritative zone. Requires `sites.view`, RLS-scoped.
    **Footprint-Free (PBN) line:** the A/AAAA records publish the shared fleet IP and are hidden
    entirely from this line (they are platform-managed) — the returned set never contains them (register
    #93).

    **Paginated.** Keyset cursor over `(name, type, value, id)`, default page size 50, hard maximum 200.
    Filtering by product line happens **before** pagination, so a hidden record can never surface on a
    later page. A client must follow `page.next_cursor` until `page.has_more` is false; reading only the
    first page reads only the first page.

    **Two different 404s, and a client MUST branch on the `code` rather than the status.** `NOT_FOUND`
    is the ordinary miss — no such domain, or not in your scope. `DNS_NOT_HOSTED` means the domain
    exists and is yours, but its nameservers point at another DNS provider, so there is no zone here to
    read. The second is **permanent until the customer re-delegates** and retrying can never succeed; on
    a Footprint-Free estate, where most names are registered elsewhere and merely pointed at us, it is
    the normal answer for most domains rather than an edge case. Both carry the identical message,
    deliberately, so that a caller who may not see the domain cannot tell the two apart by wording.

    **`?not_hosted=empty`** asks for the `DNS_NOT_HOSTED` case as an ordinary answer instead: `200` with
    `data: []`, `has_more: false` and `hosted: false`. The dashboard sends it because it reads this list
    on every domain page and whether we host a zone cannot be told from `delegation_state` (a delegated
    domain can still have no zone here). `NOT_FOUND` is unchanged by it: a domain you cannot see is
    still a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        not_hosted (ListDnsRecordsNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DnsRecordList | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        cursor=cursor,
        limit=limit,
        not_hosted=not_hosted,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    not_hosted: ListDnsRecordsNotHosted | Unset = UNSET,
) -> Any | DnsRecordList | Error | None:
    """List a page of a domain's DNS records.

     The resource records in the domain's hosted authoritative zone. Requires `sites.view`, RLS-scoped.
    **Footprint-Free (PBN) line:** the A/AAAA records publish the shared fleet IP and are hidden
    entirely from this line (they are platform-managed) — the returned set never contains them (register
    #93).

    **Paginated.** Keyset cursor over `(name, type, value, id)`, default page size 50, hard maximum 200.
    Filtering by product line happens **before** pagination, so a hidden record can never surface on a
    later page. A client must follow `page.next_cursor` until `page.has_more` is false; reading only the
    first page reads only the first page.

    **Two different 404s, and a client MUST branch on the `code` rather than the status.** `NOT_FOUND`
    is the ordinary miss — no such domain, or not in your scope. `DNS_NOT_HOSTED` means the domain
    exists and is yours, but its nameservers point at another DNS provider, so there is no zone here to
    read. The second is **permanent until the customer re-delegates** and retrying can never succeed; on
    a Footprint-Free estate, where most names are registered elsewhere and merely pointed at us, it is
    the normal answer for most domains rather than an edge case. Both carry the identical message,
    deliberately, so that a caller who may not see the domain cannot tell the two apart by wording.

    **`?not_hosted=empty`** asks for the `DNS_NOT_HOSTED` case as an ordinary answer instead: `200` with
    `data: []`, `has_more: false` and `hosted: false`. The dashboard sends it because it reads this list
    on every domain page and whether we host a zone cannot be told from `delegation_state` (a delegated
    domain can still have no zone here). `NOT_FOUND` is unchanged by it: a domain you cannot see is
    still a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        not_hosted (ListDnsRecordsNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DnsRecordList | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        cursor=cursor,
        limit=limit,
        not_hosted=not_hosted,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    not_hosted: ListDnsRecordsNotHosted | Unset = UNSET,
) -> Response[Any | DnsRecordList | Error]:
    """List a page of a domain's DNS records.

     The resource records in the domain's hosted authoritative zone. Requires `sites.view`, RLS-scoped.
    **Footprint-Free (PBN) line:** the A/AAAA records publish the shared fleet IP and are hidden
    entirely from this line (they are platform-managed) — the returned set never contains them (register
    #93).

    **Paginated.** Keyset cursor over `(name, type, value, id)`, default page size 50, hard maximum 200.
    Filtering by product line happens **before** pagination, so a hidden record can never surface on a
    later page. A client must follow `page.next_cursor` until `page.has_more` is false; reading only the
    first page reads only the first page.

    **Two different 404s, and a client MUST branch on the `code` rather than the status.** `NOT_FOUND`
    is the ordinary miss — no such domain, or not in your scope. `DNS_NOT_HOSTED` means the domain
    exists and is yours, but its nameservers point at another DNS provider, so there is no zone here to
    read. The second is **permanent until the customer re-delegates** and retrying can never succeed; on
    a Footprint-Free estate, where most names are registered elsewhere and merely pointed at us, it is
    the normal answer for most domains rather than an edge case. Both carry the identical message,
    deliberately, so that a caller who may not see the domain cannot tell the two apart by wording.

    **`?not_hosted=empty`** asks for the `DNS_NOT_HOSTED` case as an ordinary answer instead: `200` with
    `data: []`, `has_more: false` and `hosted: false`. The dashboard sends it because it reads this list
    on every domain page and whether we host a zone cannot be told from `delegation_state` (a delegated
    domain can still have no zone here). `NOT_FOUND` is unchanged by it: a domain you cannot see is
    still a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        not_hosted (ListDnsRecordsNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | DnsRecordList | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        cursor=cursor,
        limit=limit,
        not_hosted=not_hosted,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    not_hosted: ListDnsRecordsNotHosted | Unset = UNSET,
) -> Any | DnsRecordList | Error | None:
    """List a page of a domain's DNS records.

     The resource records in the domain's hosted authoritative zone. Requires `sites.view`, RLS-scoped.
    **Footprint-Free (PBN) line:** the A/AAAA records publish the shared fleet IP and are hidden
    entirely from this line (they are platform-managed) — the returned set never contains them (register
    #93).

    **Paginated.** Keyset cursor over `(name, type, value, id)`, default page size 50, hard maximum 200.
    Filtering by product line happens **before** pagination, so a hidden record can never surface on a
    later page. A client must follow `page.next_cursor` until `page.has_more` is false; reading only the
    first page reads only the first page.

    **Two different 404s, and a client MUST branch on the `code` rather than the status.** `NOT_FOUND`
    is the ordinary miss — no such domain, or not in your scope. `DNS_NOT_HOSTED` means the domain
    exists and is yours, but its nameservers point at another DNS provider, so there is no zone here to
    read. The second is **permanent until the customer re-delegates** and retrying can never succeed; on
    a Footprint-Free estate, where most names are registered elsewhere and merely pointed at us, it is
    the normal answer for most domains rather than an edge case. Both carry the identical message,
    deliberately, so that a caller who may not see the domain cannot tell the two apart by wording.

    **`?not_hosted=empty`** asks for the `DNS_NOT_HOSTED` case as an ordinary answer instead: `200` with
    `data: []`, `has_more: false` and `hosted: false`. The dashboard sends it because it reads this list
    on every domain page and whether we host a zone cannot be told from `delegation_state` (a delegated
    domain can still have no zone here). `NOT_FOUND` is unchanged by it: a domain you cannot see is
    still a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        not_hosted (ListDnsRecordsNotHosted | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | DnsRecordList | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            cursor=cursor,
            limit=limit,
            not_hosted=not_hosted,
        )
    ).parsed
