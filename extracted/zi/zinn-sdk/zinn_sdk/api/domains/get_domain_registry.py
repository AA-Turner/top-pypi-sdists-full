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
    domain_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/{domain_id}/registry".format(
            domain_id=quote(str(domain_id), safe=""),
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
) -> Response[Error | RegistryProfile]:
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
) -> Response[Error | RegistryProfile]:
    """What the public registry says about a domain (the WHOIS card).

     Registration dates, the registrar, the EPP status set and the DNSSEC flag, read from the registry's
    own **RDAP** service — the structured replacement for port-43 WHOIS.

    ⭐ **This answers for a domain registered somewhere else.** RDAP needs no credential, so a domain a
    customer registered at a registrar we have never integrated still returns its real expiry date and
    transfer lock. `GET /v1/domains/{domainId}` cannot: those columns are our own mirror of a registrar
    API, and for a connected (non-`registered`) domain we hold no account to mirror from, so they are
    empty and stay empty. Two sources, two endpoints, neither pretending to be the other.

    ⛔⛔ **Every field is nullable, and `null` means the registry did not publish it — never that the
    domain lacks it.** `transfer_locked: null` is "we did not read a status set", not "unlocked";
    rendering it as unlocked tells a customer to go and protect a domain that is already protected.
    `dnssec: null` is the same shape.

    ⛔ No registrant, admin or technical contact is returned, by decision: most registries redact them
    post-GDPR, and republishing the ones that do not would export personal data through our UI for no
    product reason.

    A registry that does not answer is a `503`, never an empty body and never a `404` — "the registry is
    quiet" and "this domain is not registered" are different facts and RDAP cannot reliably tell them
    apart (a stale bootstrap map 404s from the wrong registry). A domain REGISTERED through us whose
    registry does not answer (or publishes no RDAP at all, e.g. `.my`) is a `200` read from our own
    registrar record instead, `checked_at` being when we last recorded it. Requires `sites.view`, RLS-
    scoped; a domain the caller cannot see is a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistryProfile]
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
) -> Error | RegistryProfile | None:
    """What the public registry says about a domain (the WHOIS card).

     Registration dates, the registrar, the EPP status set and the DNSSEC flag, read from the registry's
    own **RDAP** service — the structured replacement for port-43 WHOIS.

    ⭐ **This answers for a domain registered somewhere else.** RDAP needs no credential, so a domain a
    customer registered at a registrar we have never integrated still returns its real expiry date and
    transfer lock. `GET /v1/domains/{domainId}` cannot: those columns are our own mirror of a registrar
    API, and for a connected (non-`registered`) domain we hold no account to mirror from, so they are
    empty and stay empty. Two sources, two endpoints, neither pretending to be the other.

    ⛔⛔ **Every field is nullable, and `null` means the registry did not publish it — never that the
    domain lacks it.** `transfer_locked: null` is "we did not read a status set", not "unlocked";
    rendering it as unlocked tells a customer to go and protect a domain that is already protected.
    `dnssec: null` is the same shape.

    ⛔ No registrant, admin or technical contact is returned, by decision: most registries redact them
    post-GDPR, and republishing the ones that do not would export personal data through our UI for no
    product reason.

    A registry that does not answer is a `503`, never an empty body and never a `404` — "the registry is
    quiet" and "this domain is not registered" are different facts and RDAP cannot reliably tell them
    apart (a stale bootstrap map 404s from the wrong registry). A domain REGISTERED through us whose
    registry does not answer (or publishes no RDAP at all, e.g. `.my`) is a `200` read from our own
    registrar record instead, `checked_at` being when we last recorded it. Requires `sites.view`, RLS-
    scoped; a domain the caller cannot see is a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistryProfile
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RegistryProfile]:
    """What the public registry says about a domain (the WHOIS card).

     Registration dates, the registrar, the EPP status set and the DNSSEC flag, read from the registry's
    own **RDAP** service — the structured replacement for port-43 WHOIS.

    ⭐ **This answers for a domain registered somewhere else.** RDAP needs no credential, so a domain a
    customer registered at a registrar we have never integrated still returns its real expiry date and
    transfer lock. `GET /v1/domains/{domainId}` cannot: those columns are our own mirror of a registrar
    API, and for a connected (non-`registered`) domain we hold no account to mirror from, so they are
    empty and stay empty. Two sources, two endpoints, neither pretending to be the other.

    ⛔⛔ **Every field is nullable, and `null` means the registry did not publish it — never that the
    domain lacks it.** `transfer_locked: null` is "we did not read a status set", not "unlocked";
    rendering it as unlocked tells a customer to go and protect a domain that is already protected.
    `dnssec: null` is the same shape.

    ⛔ No registrant, admin or technical contact is returned, by decision: most registries redact them
    post-GDPR, and republishing the ones that do not would export personal data through our UI for no
    product reason.

    A registry that does not answer is a `503`, never an empty body and never a `404` — "the registry is
    quiet" and "this domain is not registered" are different facts and RDAP cannot reliably tell them
    apart (a stale bootstrap map 404s from the wrong registry). A domain REGISTERED through us whose
    registry does not answer (or publishes no RDAP at all, e.g. `.my`) is a `200` read from our own
    registrar record instead, `checked_at` being when we last recorded it. Requires `sites.view`, RLS-
    scoped; a domain the caller cannot see is a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RegistryProfile]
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
) -> Error | RegistryProfile | None:
    """What the public registry says about a domain (the WHOIS card).

     Registration dates, the registrar, the EPP status set and the DNSSEC flag, read from the registry's
    own **RDAP** service — the structured replacement for port-43 WHOIS.

    ⭐ **This answers for a domain registered somewhere else.** RDAP needs no credential, so a domain a
    customer registered at a registrar we have never integrated still returns its real expiry date and
    transfer lock. `GET /v1/domains/{domainId}` cannot: those columns are our own mirror of a registrar
    API, and for a connected (non-`registered`) domain we hold no account to mirror from, so they are
    empty and stay empty. Two sources, two endpoints, neither pretending to be the other.

    ⛔⛔ **Every field is nullable, and `null` means the registry did not publish it — never that the
    domain lacks it.** `transfer_locked: null` is "we did not read a status set", not "unlocked";
    rendering it as unlocked tells a customer to go and protect a domain that is already protected.
    `dnssec: null` is the same shape.

    ⛔ No registrant, admin or technical contact is returned, by decision: most registries redact them
    post-GDPR, and republishing the ones that do not would export personal data through our UI for no
    product reason.

    A registry that does not answer is a `503`, never an empty body and never a `404` — "the registry is
    quiet" and "this domain is not registered" are different facts and RDAP cannot reliably tell them
    apart (a stale bootstrap map 404s from the wrong registry). A domain REGISTERED through us whose
    registry does not answer (or publishes no RDAP at all, e.g. `.my`) is a `200` read from our own
    registrar record instead, `checked_at` being when we last recorded it. Requires `sites.view`, RLS-
    scoped; a domain the caller cannot see is a `404`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RegistryProfile
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
        )
    ).parsed
