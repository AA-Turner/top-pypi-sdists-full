from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.missing_dns_record_list import MissingDnsRecordList
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dns/missing-records".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MissingDnsRecordList | None:
    if response.status_code == 200:
        response_200 = MissingDnsRecordList.from_dict(response.json())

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
) -> Response[Error | MissingDnsRecordList]:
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
) -> Response[Error | MissingDnsRecordList]:
    """List a domain's DNS records that vanished at the DNS host.

     Records of yours that the hourly check no longer found at the DNS host and that were not replaced by
    another value. Each stays listed until it is back, put back with `restoreMissingDnsRecord`, or
    dismissed with `dismissMissingDnsRecord`. A record you delete with `deleteDnsRecord` is never
    listed. Same access as `listDnsRecords`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MissingDnsRecordList]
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
) -> Error | MissingDnsRecordList | None:
    """List a domain's DNS records that vanished at the DNS host.

     Records of yours that the hourly check no longer found at the DNS host and that were not replaced by
    another value. Each stays listed until it is back, put back with `restoreMissingDnsRecord`, or
    dismissed with `dismissMissingDnsRecord`. A record you delete with `deleteDnsRecord` is never
    listed. Same access as `listDnsRecords`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MissingDnsRecordList
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MissingDnsRecordList]:
    """List a domain's DNS records that vanished at the DNS host.

     Records of yours that the hourly check no longer found at the DNS host and that were not replaced by
    another value. Each stays listed until it is back, put back with `restoreMissingDnsRecord`, or
    dismissed with `dismissMissingDnsRecord`. A record you delete with `deleteDnsRecord` is never
    listed. Same access as `listDnsRecords`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MissingDnsRecordList]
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
) -> Error | MissingDnsRecordList | None:
    """List a domain's DNS records that vanished at the DNS host.

     Records of yours that the hourly check no longer found at the DNS host and that were not replaced by
    another value. Each stays listed until it is back, put back with `restoreMissingDnsRecord`, or
    dismissed with `dismissMissingDnsRecord`. A record you delete with `deleteDnsRecord` is never
    listed. Same access as `listDnsRecords`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MissingDnsRecordList
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
