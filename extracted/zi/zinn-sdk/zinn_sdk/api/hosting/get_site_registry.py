from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.registry_profile import RegistryProfile
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/registry".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RegistryProfile | None:
    if response.status_code == 200:
        response_200 = RegistryProfile.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RegistryProfile]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistryProfile]:
    """What the public registry says about a hosted site's domain.

     The WHOIS card for a site: registration dates, the registrar, the EPP status set and the DNSSEC
    flag, read from the registry's own **RDAP** service. Same response shape as `getDomainRegistry`,
    reached from the site instead of from a `Domain` row.

    ⭐ **It answers for a domain registered somewhere else**, which is the whole point: RDAP needs no
    credential, so a site whose name was registered at a registrar we have never integrated still
    returns its real expiry date and transfer lock. Nothing is spent and no allowance is consumed, which
    is why this is affordable on every site when a paid authority reading would not be.

    ⛔ The site's `primary_domain` is a **hostname** and may sit below the registration —
    `blog.example.com` has no registry record of its own. The name that answered is returned in `fqdn`,
    so a client should render that rather than assuming it matches the site's hostname.

    Every field is nullable and `null` means the registry did not publish it, never that the domain
    lacks it — `transfer_locked: null` is "we did not read a status set", not "unlocked". No registrant,
    admin or technical contact is returned, by decision.

    A registry that does not answer is a `503`, never an empty body and never a `404`. A site with no
    domain name yet is also a `503`, with a message saying so.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistryProfile]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistryProfile | None:
    """What the public registry says about a hosted site's domain.

     The WHOIS card for a site: registration dates, the registrar, the EPP status set and the DNSSEC
    flag, read from the registry's own **RDAP** service. Same response shape as `getDomainRegistry`,
    reached from the site instead of from a `Domain` row.

    ⭐ **It answers for a domain registered somewhere else**, which is the whole point: RDAP needs no
    credential, so a site whose name was registered at a registrar we have never integrated still
    returns its real expiry date and transfer lock. Nothing is spent and no allowance is consumed, which
    is why this is affordable on every site when a paid authority reading would not be.

    ⛔ The site's `primary_domain` is a **hostname** and may sit below the registration —
    `blog.example.com` has no registry record of its own. The name that answered is returned in `fqdn`,
    so a client should render that rather than assuming it matches the site's hostname.

    Every field is nullable and `null` means the registry did not publish it, never that the domain
    lacks it — `transfer_locked: null` is "we did not read a status set", not "unlocked". No registrant,
    admin or technical contact is returned, by decision.

    A registry that does not answer is a `503`, never an empty body and never a `404`. A site with no
    domain name yet is also a `503`, with a message saying so.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistryProfile
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistryProfile]:
    """What the public registry says about a hosted site's domain.

     The WHOIS card for a site: registration dates, the registrar, the EPP status set and the DNSSEC
    flag, read from the registry's own **RDAP** service. Same response shape as `getDomainRegistry`,
    reached from the site instead of from a `Domain` row.

    ⭐ **It answers for a domain registered somewhere else**, which is the whole point: RDAP needs no
    credential, so a site whose name was registered at a registrar we have never integrated still
    returns its real expiry date and transfer lock. Nothing is spent and no allowance is consumed, which
    is why this is affordable on every site when a paid authority reading would not be.

    ⛔ The site's `primary_domain` is a **hostname** and may sit below the registration —
    `blog.example.com` has no registry record of its own. The name that answered is returned in `fqdn`,
    so a client should render that rather than assuming it matches the site's hostname.

    Every field is nullable and `null` means the registry did not publish it, never that the domain
    lacks it — `transfer_locked: null` is "we did not read a status set", not "unlocked". No registrant,
    admin or technical contact is returned, by decision.

    A registry that does not answer is a `503`, never an empty body and never a `404`. A site with no
    domain name yet is also a `503`, with a message saying so.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistryProfile]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RegistryProfile | None:
    """What the public registry says about a hosted site's domain.

     The WHOIS card for a site: registration dates, the registrar, the EPP status set and the DNSSEC
    flag, read from the registry's own **RDAP** service. Same response shape as `getDomainRegistry`,
    reached from the site instead of from a `Domain` row.

    ⭐ **It answers for a domain registered somewhere else**, which is the whole point: RDAP needs no
    credential, so a site whose name was registered at a registrar we have never integrated still
    returns its real expiry date and transfer lock. Nothing is spent and no allowance is consumed, which
    is why this is affordable on every site when a paid authority reading would not be.

    ⛔ The site's `primary_domain` is a **hostname** and may sit below the registration —
    `blog.example.com` has no registry record of its own. The name that answered is returned in `fqdn`,
    so a client should render that rather than assuming it matches the site's hostname.

    Every field is nullable and `null` means the registry did not publish it, never that the domain
    lacks it — `transfer_locked: null` is "we did not read a status set", not "unlocked". No registrant,
    admin or technical contact is returned, by decision.

    A registry that does not answer is a `503`, never an empty body and never a `404`. A site with no
    domain name yet is also a `503`, with a message saying so.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistryProfile
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
