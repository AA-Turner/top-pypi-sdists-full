from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_dnssec import DomainDnssec
from ...models.error import Error
from ...models.set_domain_dnssec_body import SetDomainDnssecBody
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: SetDomainDnssecBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/domains/{domain_id}/dnssec".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainDnssec | Error | None:
    if response.status_code == 202:
        response_202 = DomainDnssec.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
    body: SetDomainDnssecBody,
) -> Response[DomainDnssec | Error]:
    """Switch DNSSEC on or off for one zone.

     P6e-017. `enabled: true` signs the zone at its DNS network, publishes the DS at the registrar when
    the domain is registered with us (otherwise shows it to copy) and reports `on` only once the parent
    publishes it. `enabled: false` withdraws the DS first, waits until the parent stops publishing it
    and its cached copies have expired (the DS TTL, a day when unknown), and only then stops signing.
    Both run in the background (202); sending the current value again re-checks now. One zone per
    request: there is no bulk form. While DNSSEC is not `off`, a nameserver change is refused and a CDN
    or DNS-network move waits for `off`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetDomainDnssecBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainDnssec | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetDomainDnssecBody,
) -> DomainDnssec | Error | None:
    """Switch DNSSEC on or off for one zone.

     P6e-017. `enabled: true` signs the zone at its DNS network, publishes the DS at the registrar when
    the domain is registered with us (otherwise shows it to copy) and reports `on` only once the parent
    publishes it. `enabled: false` withdraws the DS first, waits until the parent stops publishing it
    and its cached copies have expired (the DS TTL, a day when unknown), and only then stops signing.
    Both run in the background (202); sending the current value again re-checks now. One zone per
    request: there is no bulk form. While DNSSEC is not `off`, a nameserver change is refused and a CDN
    or DNS-network move waits for `off`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetDomainDnssecBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainDnssec | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetDomainDnssecBody,
) -> Response[DomainDnssec | Error]:
    """Switch DNSSEC on or off for one zone.

     P6e-017. `enabled: true` signs the zone at its DNS network, publishes the DS at the registrar when
    the domain is registered with us (otherwise shows it to copy) and reports `on` only once the parent
    publishes it. `enabled: false` withdraws the DS first, waits until the parent stops publishing it
    and its cached copies have expired (the DS TTL, a day when unknown), and only then stops signing.
    Both run in the background (202); sending the current value again re-checks now. One zone per
    request: there is no bulk form. While DNSSEC is not `off`, a nameserver change is refused and a CDN
    or DNS-network move waits for `off`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetDomainDnssecBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainDnssec | Error]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetDomainDnssecBody,
) -> DomainDnssec | Error | None:
    """Switch DNSSEC on or off for one zone.

     P6e-017. `enabled: true` signs the zone at its DNS network, publishes the DS at the registrar when
    the domain is registered with us (otherwise shows it to copy) and reports `on` only once the parent
    publishes it. `enabled: false` withdraws the DS first, waits until the parent stops publishing it
    and its cached copies have expired (the DS TTL, a day when unknown), and only then stops signing.
    Both run in the background (202); sending the current value again re-checks now. One zone per
    request: there is no bulk form. While DNSSEC is not `off`, a nameserver change is refused and a CDN
    or DNS-network move waits for `off`. Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetDomainDnssecBody):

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
            body=body,
        )
    ).parsed
