from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dns_record_live import DnsRecordLive
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    record_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dns/records/{record_id}/live".format(
            domain_id=quote(str(domain_id), safe=""),
            record_id=quote(str(record_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DnsRecordLive | Error | None:
    if response.status_code == 200:
        response_200 = DnsRecordLive.from_dict(response.json())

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
) -> Response[DnsRecordLive | Error]:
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
) -> Response[DnsRecordLive | Error]:
    """Check whether one DNS record is live for the public yet.

     P4-026. Asks, once and right now, the zone's own authoritative nameservers (the same set `getDnsSoa`
    asks) and two public resolvers (`1.1.1.1` and `8.8.8.8`, each on its own) for the record's name and
    type, and compares their answers. `live`: every public resolver that answered returns exactly what
    the authority serves. `spreading`: the authority has the change but a public resolver still returns
    its cached copy (or the authority does not hold the stored value yet); `wait_seconds` is the longest
    time a resolver said its cached copy has left, so the customer is told when. `unknown`: the
    authority, or every public resolver, could not be asked; never read it as live or not live.
    `published` says whether the authority holds the stored value, `null` when that cannot be judged
    from the answer (a proxied record, or a type without a comparison). Requires `sites.view`, RLS-
    scoped. A record that does not exist or is hidden from the domain's product line is the same `404`
    the record list gives.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsRecordLive | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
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
) -> DnsRecordLive | Error | None:
    """Check whether one DNS record is live for the public yet.

     P4-026. Asks, once and right now, the zone's own authoritative nameservers (the same set `getDnsSoa`
    asks) and two public resolvers (`1.1.1.1` and `8.8.8.8`, each on its own) for the record's name and
    type, and compares their answers. `live`: every public resolver that answered returns exactly what
    the authority serves. `spreading`: the authority has the change but a public resolver still returns
    its cached copy (or the authority does not hold the stored value yet); `wait_seconds` is the longest
    time a resolver said its cached copy has left, so the customer is told when. `unknown`: the
    authority, or every public resolver, could not be asked; never read it as live or not live.
    `published` says whether the authority holds the stored value, `null` when that cannot be judged
    from the answer (a proxied record, or a type without a comparison). Requires `sites.view`, RLS-
    scoped. A record that does not exist or is hidden from the domain's product line is the same `404`
    the record list gives.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsRecordLive | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        record_id=record_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DnsRecordLive | Error]:
    """Check whether one DNS record is live for the public yet.

     P4-026. Asks, once and right now, the zone's own authoritative nameservers (the same set `getDnsSoa`
    asks) and two public resolvers (`1.1.1.1` and `8.8.8.8`, each on its own) for the record's name and
    type, and compares their answers. `live`: every public resolver that answered returns exactly what
    the authority serves. `spreading`: the authority has the change but a public resolver still returns
    its cached copy (or the authority does not hold the stored value yet); `wait_seconds` is the longest
    time a resolver said its cached copy has left, so the customer is told when. `unknown`: the
    authority, or every public resolver, could not be asked; never read it as live or not live.
    `published` says whether the authority holds the stored value, `null` when that cannot be judged
    from the answer (a proxied record, or a type without a comparison). Requires `sites.view`, RLS-
    scoped. A record that does not exist or is hidden from the domain's product line is the same `404`
    the record list gives.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DnsRecordLive | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        record_id=record_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    record_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> DnsRecordLive | Error | None:
    """Check whether one DNS record is live for the public yet.

     P4-026. Asks, once and right now, the zone's own authoritative nameservers (the same set `getDnsSoa`
    asks) and two public resolvers (`1.1.1.1` and `8.8.8.8`, each on its own) for the record's name and
    type, and compares their answers. `live`: every public resolver that answered returns exactly what
    the authority serves. `spreading`: the authority has the change but a public resolver still returns
    its cached copy (or the authority does not hold the stored value yet); `wait_seconds` is the longest
    time a resolver said its cached copy has left, so the customer is told when. `unknown`: the
    authority, or every public resolver, could not be asked; never read it as live or not live.
    `published` says whether the authority holds the stored value, `null` when that cannot be judged
    from the answer (a proxied record, or a type without a comparison). Requires `sites.view`, RLS-
    scoped. A record that does not exist or is hidden from the domain's product line is the same `404`
    the record list gives.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        record_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DnsRecordLive | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            record_id=record_id,
            client=client,
        )
    ).parsed
