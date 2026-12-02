from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_preflight import MailPreflight
from ...models.mail_provider import MailProvider
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    fqdn: str,
    provider: MailProvider | Unset = UNSET,
    mx_hosts: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["fqdn"] = fqdn

    json_provider: str | Unset = UNSET
    if not isinstance(provider, Unset):
        json_provider = provider.value

    params["provider"] = json_provider

    params["mx_hosts"] = mx_hosts

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/preflight",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailPreflight | None:
    if response.status_code == 200:
        response_200 = MailPreflight.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | MailPreflight]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    fqdn: str,
    provider: MailProvider | Unset = UNSET,
    mx_hosts: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MailPreflight]:
    """What setting email up on a domain would do to its DNS.

     Read-only. Answers **before the customer commits** whether this domain can take our mail records,
    and exactly what publishing them would remove (#662).

    Setting mail up rewrites the domain's apex `MX`. If the domain already receives email somewhere
    else, that stops inbound mail reaching the mailboxes it is addressed to — an outage the customer
    usually learns about from the people who could not reach them. Without this endpoint the only way to
    discover the refusal was to create a service and watch it fail asynchronously, which is a refusal
    arriving *after* the decision.

    `safe: false` means `POST /v1/mail/services` will refuse unless it is called with the override flag.
    `foreign_mx` and `would_delete` are listed **verbatim**, not counted, because a customer must be
    able to see what they are about to destroy before confirming it.

    `zone_unreadable: true` is **never** `safe`: there is no DNS resolver in the platform, so "we could
    not read the zone" is the normal answer for a domain whose DNS is hosted elsewhere, and treating
    that as safe would disable the guard exactly where it matters most.

    ⚠️ A safe answer is not a promise — the zone can change between this call and the apply, so
    provisioning repeats the check inside its workflow. Requires `mail.view`.

    Args:
        fqdn (str):
        provider (MailProvider | Unset): Which provider serves a domain's mail. `custom` is **the
            reseller's own provider** (W40-MAIL, owner ruling 2026-09-06): a white-label reseller
            sells mail they buy elsewhere, declares its MX / SPF / DKIM / autodiscover / client
            hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is defaulted for
            it.
        mx_hosts (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailPreflight]
    """

    kwargs = _get_kwargs(
        fqdn=fqdn,
        provider=provider,
        mx_hosts=mx_hosts,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    fqdn: str,
    provider: MailProvider | Unset = UNSET,
    mx_hosts: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | MailPreflight | None:
    """What setting email up on a domain would do to its DNS.

     Read-only. Answers **before the customer commits** whether this domain can take our mail records,
    and exactly what publishing them would remove (#662).

    Setting mail up rewrites the domain's apex `MX`. If the domain already receives email somewhere
    else, that stops inbound mail reaching the mailboxes it is addressed to — an outage the customer
    usually learns about from the people who could not reach them. Without this endpoint the only way to
    discover the refusal was to create a service and watch it fail asynchronously, which is a refusal
    arriving *after* the decision.

    `safe: false` means `POST /v1/mail/services` will refuse unless it is called with the override flag.
    `foreign_mx` and `would_delete` are listed **verbatim**, not counted, because a customer must be
    able to see what they are about to destroy before confirming it.

    `zone_unreadable: true` is **never** `safe`: there is no DNS resolver in the platform, so "we could
    not read the zone" is the normal answer for a domain whose DNS is hosted elsewhere, and treating
    that as safe would disable the guard exactly where it matters most.

    ⚠️ A safe answer is not a promise — the zone can change between this call and the apply, so
    provisioning repeats the check inside its workflow. Requires `mail.view`.

    Args:
        fqdn (str):
        provider (MailProvider | Unset): Which provider serves a domain's mail. `custom` is **the
            reseller's own provider** (W40-MAIL, owner ruling 2026-09-06): a white-label reseller
            sells mail they buy elsewhere, declares its MX / SPF / DKIM / autodiscover / client
            hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is defaulted for
            it.
        mx_hosts (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailPreflight
    """

    return sync_detailed(
        client=client,
        fqdn=fqdn,
        provider=provider,
        mx_hosts=mx_hosts,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    fqdn: str,
    provider: MailProvider | Unset = UNSET,
    mx_hosts: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | MailPreflight]:
    """What setting email up on a domain would do to its DNS.

     Read-only. Answers **before the customer commits** whether this domain can take our mail records,
    and exactly what publishing them would remove (#662).

    Setting mail up rewrites the domain's apex `MX`. If the domain already receives email somewhere
    else, that stops inbound mail reaching the mailboxes it is addressed to — an outage the customer
    usually learns about from the people who could not reach them. Without this endpoint the only way to
    discover the refusal was to create a service and watch it fail asynchronously, which is a refusal
    arriving *after* the decision.

    `safe: false` means `POST /v1/mail/services` will refuse unless it is called with the override flag.
    `foreign_mx` and `would_delete` are listed **verbatim**, not counted, because a customer must be
    able to see what they are about to destroy before confirming it.

    `zone_unreadable: true` is **never** `safe`: there is no DNS resolver in the platform, so "we could
    not read the zone" is the normal answer for a domain whose DNS is hosted elsewhere, and treating
    that as safe would disable the guard exactly where it matters most.

    ⚠️ A safe answer is not a promise — the zone can change between this call and the apply, so
    provisioning repeats the check inside its workflow. Requires `mail.view`.

    Args:
        fqdn (str):
        provider (MailProvider | Unset): Which provider serves a domain's mail. `custom` is **the
            reseller's own provider** (W40-MAIL, owner ruling 2026-09-06): a white-label reseller
            sells mail they buy elsewhere, declares its MX / SPF / DKIM / autodiscover / client
            hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is defaulted for
            it.
        mx_hosts (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailPreflight]
    """

    kwargs = _get_kwargs(
        fqdn=fqdn,
        provider=provider,
        mx_hosts=mx_hosts,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    fqdn: str,
    provider: MailProvider | Unset = UNSET,
    mx_hosts: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | MailPreflight | None:
    """What setting email up on a domain would do to its DNS.

     Read-only. Answers **before the customer commits** whether this domain can take our mail records,
    and exactly what publishing them would remove (#662).

    Setting mail up rewrites the domain's apex `MX`. If the domain already receives email somewhere
    else, that stops inbound mail reaching the mailboxes it is addressed to — an outage the customer
    usually learns about from the people who could not reach them. Without this endpoint the only way to
    discover the refusal was to create a service and watch it fail asynchronously, which is a refusal
    arriving *after* the decision.

    `safe: false` means `POST /v1/mail/services` will refuse unless it is called with the override flag.
    `foreign_mx` and `would_delete` are listed **verbatim**, not counted, because a customer must be
    able to see what they are about to destroy before confirming it.

    `zone_unreadable: true` is **never** `safe`: there is no DNS resolver in the platform, so "we could
    not read the zone" is the normal answer for a domain whose DNS is hosted elsewhere, and treating
    that as safe would disable the guard exactly where it matters most.

    ⚠️ A safe answer is not a promise — the zone can change between this call and the apply, so
    provisioning repeats the check inside its workflow. Requires `mail.view`.

    Args:
        fqdn (str):
        provider (MailProvider | Unset): Which provider serves a domain's mail. `custom` is **the
            reseller's own provider** (W40-MAIL, owner ruling 2026-09-06): a white-label reseller
            sells mail they buy elsewhere, declares its MX / SPF / DKIM / autodiscover / client
            hostnames in `MailProviderConfig`, and we publish exactly that. Nothing is defaulted for
            it.
        mx_hosts (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailPreflight
    """

    return (
        await asyncio_detailed(
            client=client,
            fqdn=fqdn,
            provider=provider,
            mx_hosts=mx_hosts,
            org_id=org_id,
        )
    ).parsed
