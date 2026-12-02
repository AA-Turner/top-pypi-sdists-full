from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_dnssec import DomainDnssec
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/dnssec".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainDnssec | Error | None:
    if response.status_code == 200:
        response_200 = DomainDnssec.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainDnssec | Error]:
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
) -> Response[DomainDnssec | Error]:
    """Read DNSSEC for a domain's zone at its DNS network.

     P6e-017. Whether the zone is signed where its DNS is served, the DS record the parent must publish,
    and whether we publish it for you (domain registered with us on a registrar that takes the key) or
    you copy it to your registrar. `status` is `on` only after a DNS read of the parent returned a DS
    equal to the network's key. `available` is false with `unavailable_reason` (a refusal key) when the
    DNS is not hosted with us, the serving network cannot sign through us, or the product line is never
    signed. Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainDnssec | Error]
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
) -> DomainDnssec | Error | None:
    """Read DNSSEC for a domain's zone at its DNS network.

     P6e-017. Whether the zone is signed where its DNS is served, the DS record the parent must publish,
    and whether we publish it for you (domain registered with us on a registrar that takes the key) or
    you copy it to your registrar. `status` is `on` only after a DNS read of the parent returned a DS
    equal to the network's key. `available` is false with `unavailable_reason` (a refusal key) when the
    DNS is not hosted with us, the serving network cannot sign through us, or the product line is never
    signed. Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainDnssec | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainDnssec | Error]:
    """Read DNSSEC for a domain's zone at its DNS network.

     P6e-017. Whether the zone is signed where its DNS is served, the DS record the parent must publish,
    and whether we publish it for you (domain registered with us on a registrar that takes the key) or
    you copy it to your registrar. `status` is `on` only after a DNS read of the parent returned a DS
    equal to the network's key. `available` is false with `unavailable_reason` (a refusal key) when the
    DNS is not hosted with us, the serving network cannot sign through us, or the product line is never
    signed. Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainDnssec | Error]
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
) -> DomainDnssec | Error | None:
    """Read DNSSEC for a domain's zone at its DNS network.

     P6e-017. Whether the zone is signed where its DNS is served, the DS record the parent must publish,
    and whether we publish it for you (domain registered with us on a registrar that takes the key) or
    you copy it to your registrar. `status` is `on` only after a DNS read of the parent returned a DS
    equal to the network's key. `available` is false with `unavailable_reason` (a refusal key) when the
    DNS is not hosted with us, the serving network cannot sign through us, or the product line is never
    signed. Requires `sites.view`, RLS-scoped.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainDnssec | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
