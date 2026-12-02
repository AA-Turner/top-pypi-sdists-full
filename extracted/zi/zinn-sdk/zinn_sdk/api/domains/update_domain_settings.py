from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_settings import DomainSettings
from ...models.domain_settings_update import DomainSettingsUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    domain_id: UUID,
    *,
    body: DomainSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/domains/{domain_id}/settings".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    body: DomainSettingsUpdate,
) -> Response[DomainSettings | Error]:
    """Change a domain's registrar settings.

     A **partial** update: an omitted field is left alone, never reset. Each changed flag is applied at
    the **registrar first** and mirrored onto our record only once it succeeds — so this endpoint never
    reports a protection (a transfer lock, WHOIS privacy) that the registrar has not actually applied.
    `auto_renew` is decided here and a registrar that keeps its own auto-renew flag is made to agree
    with it, registrar first and read back (#7175) — so switching it off can never leave the registrar
    renewing and charging on its own. (On the Cloudflare route switching it **on** is applied by the
    renewal sweep once the renewal is paid.) A registrar that refuses or ignores the change is a `503`.
    Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainSettingsUpdate): A partial change. An omitted field is left as it is — it is
            never treated as `false`, so a client sending one toggle cannot silently clear another.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSettings | Error]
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
    body: DomainSettingsUpdate,
) -> DomainSettings | Error | None:
    """Change a domain's registrar settings.

     A **partial** update: an omitted field is left alone, never reset. Each changed flag is applied at
    the **registrar first** and mirrored onto our record only once it succeeds — so this endpoint never
    reports a protection (a transfer lock, WHOIS privacy) that the registrar has not actually applied.
    `auto_renew` is decided here and a registrar that keeps its own auto-renew flag is made to agree
    with it, registrar first and read back (#7175) — so switching it off can never leave the registrar
    renewing and charging on its own. (On the Cloudflare route switching it **on** is applied by the
    renewal sweep once the renewal is paid.) A registrar that refuses or ignores the change is a `503`.
    Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainSettingsUpdate): A partial change. An omitted field is left as it is — it is
            never treated as `false`, so a client sending one toggle cannot silently clear another.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainSettings | Error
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
    body: DomainSettingsUpdate,
) -> Response[DomainSettings | Error]:
    """Change a domain's registrar settings.

     A **partial** update: an omitted field is left alone, never reset. Each changed flag is applied at
    the **registrar first** and mirrored onto our record only once it succeeds — so this endpoint never
    reports a protection (a transfer lock, WHOIS privacy) that the registrar has not actually applied.
    `auto_renew` is decided here and a registrar that keeps its own auto-renew flag is made to agree
    with it, registrar first and read back (#7175) — so switching it off can never leave the registrar
    renewing and charging on its own. (On the Cloudflare route switching it **on** is applied by the
    renewal sweep once the renewal is paid.) A registrar that refuses or ignores the change is a `503`.
    Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainSettingsUpdate): A partial change. An omitted field is left as it is — it is
            never treated as `false`, so a client sending one toggle cannot silently clear another.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainSettings | Error]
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
    body: DomainSettingsUpdate,
) -> DomainSettings | Error | None:
    """Change a domain's registrar settings.

     A **partial** update: an omitted field is left alone, never reset. Each changed flag is applied at
    the **registrar first** and mirrored onto our record only once it succeeds — so this endpoint never
    reports a protection (a transfer lock, WHOIS privacy) that the registrar has not actually applied.
    `auto_renew` is decided here and a registrar that keeps its own auto-renew flag is made to agree
    with it, registrar first and read back (#7175) — so switching it off can never leave the registrar
    renewing and charging on its own. (On the Cloudflare route switching it **on** is applied by the
    renewal sweep once the renewal is paid.) A registrar that refuses or ignores the change is a `503`.
    Requires `domains.dns.manage`.

    Args:
        domain_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DomainSettingsUpdate): A partial change. An omitted field is left as it is — it is
            never treated as `false`, so a client sending one toggle cannot silently clear another.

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
            body=body,
        )
    ).parsed
