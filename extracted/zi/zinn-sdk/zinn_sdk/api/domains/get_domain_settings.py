from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_settings import DomainSettings
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/settings".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DomainSettings | Error | None:
    if response.status_code == 200:
        response_200 = DomainSettings.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DomainSettings | Error]:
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
) -> Response[DomainSettings | Error]:
    """Get a domain's registrar settings.

     Auto-renew, registrar transfer lock, DNSSEC and WHOIS privacy for an owned domain. Served from our
    mirror of the registrar's state rather than a live vendor round-trip, so a detail screen never waits
    on a third party. Requires `sites.view`.

    **422 also covers a refusal that will never succeed.** A domain registered through the Cloudflare
    route has no API-writable transfer lock or WHOIS privacy — Cloudflare exposes neither for a
    registration made through its registrations endpoint — so the answer names the Cloudflare dashboard
    and offers support rather than `503 try again`, which is a sentence a customer would act on for
    ever.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSettings | Error]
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
) -> DomainSettings | Error | None:
    """Get a domain's registrar settings.

     Auto-renew, registrar transfer lock, DNSSEC and WHOIS privacy for an owned domain. Served from our
    mirror of the registrar's state rather than a live vendor round-trip, so a detail screen never waits
    on a third party. Requires `sites.view`.

    **422 also covers a refusal that will never succeed.** A domain registered through the Cloudflare
    route has no API-writable transfer lock or WHOIS privacy — Cloudflare exposes neither for a
    registration made through its registrations endpoint — so the answer names the Cloudflare dashboard
    and offers support rather than `503 try again`, which is a sentence a customer would act on for
    ever.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSettings | Error
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DomainSettings | Error]:
    """Get a domain's registrar settings.

     Auto-renew, registrar transfer lock, DNSSEC and WHOIS privacy for an owned domain. Served from our
    mirror of the registrar's state rather than a live vendor round-trip, so a detail screen never waits
    on a third party. Requires `sites.view`.

    **422 also covers a refusal that will never succeed.** A domain registered through the Cloudflare
    route has no API-writable transfer lock or WHOIS privacy — Cloudflare exposes neither for a
    registration made through its registrations endpoint — so the answer names the Cloudflare dashboard
    and offers support rather than `503 try again`, which is a sentence a customer would act on for
    ever.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSettings | Error]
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
) -> DomainSettings | Error | None:
    """Get a domain's registrar settings.

     Auto-renew, registrar transfer lock, DNSSEC and WHOIS privacy for an owned domain. Served from our
    mirror of the registrar's state rather than a live vendor round-trip, so a detail screen never waits
    on a third party. Requires `sites.view`.

    **422 also covers a refusal that will never succeed.** A domain registered through the Cloudflare
    route has no API-writable transfer lock or WHOIS privacy — Cloudflare exposes neither for a
    registration made through its registrations endpoint — so the answer names the Cloudflare dashboard
    and offers support rather than `503 try again`, which is a sentence a customer would act on for
    ever.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSettings | Error
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
