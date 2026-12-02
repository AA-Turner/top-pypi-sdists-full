from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.mail_allowance import MailAllowance
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["fqdn"] = fqdn

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/mail/allowance",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MailAllowance | None:
    if response.status_code == 200:
        response_200 = MailAllowance.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MailAllowance]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
) -> Response[Error | MailAllowance]:
    """What the caller's plan grants for mailboxes.

     The preflight the "set up email" screen reads: whether the governing plan includes mailboxes, how
    large each one is, and how many a domain may have. **Reports rather than refuses** — an organization
    with no plan gets `included: false` and an upgrade prompt, not an error, because this is a read
    screen.

    Resolution walks **up** the `parent_org` chain, so a reseller's client organization inherits the
    reseller's plan (CLAUDE.md §2.3). `source` names where the answer came from. `mailbox_limit` is the
    **smaller of the plan's `mailboxes` grant and the platform abuse ceiling**, so it does vary by plan;
    `-1` means both are uncapped. Requires `mail.view`.

    ⭐ **Pass `fqdn` whenever the question is about one domain, which is nearly always.** Since the
    owner's ruling of 2026-08-16 a domain registered with us — or transferred in — grants free mailboxes
    **on itself**, whatever the organization's hosting plan says, and that grant is only reachable when
    the hostname is supplied. Without `fqdn` this endpoint answers the narrower question "does anything
    the organization owns include mail at all", and a customer whose only product is a domain gets
    `included: false` followed by a successful mailbox creation — a screen disagreeing with its own API.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailAllowance]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        fqdn=fqdn,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
) -> Error | MailAllowance | None:
    """What the caller's plan grants for mailboxes.

     The preflight the "set up email" screen reads: whether the governing plan includes mailboxes, how
    large each one is, and how many a domain may have. **Reports rather than refuses** — an organization
    with no plan gets `included: false` and an upgrade prompt, not an error, because this is a read
    screen.

    Resolution walks **up** the `parent_org` chain, so a reseller's client organization inherits the
    reseller's plan (CLAUDE.md §2.3). `source` names where the answer came from. `mailbox_limit` is the
    **smaller of the plan's `mailboxes` grant and the platform abuse ceiling**, so it does vary by plan;
    `-1` means both are uncapped. Requires `mail.view`.

    ⭐ **Pass `fqdn` whenever the question is about one domain, which is nearly always.** Since the
    owner's ruling of 2026-08-16 a domain registered with us — or transferred in — grants free mailboxes
    **on itself**, whatever the organization's hosting plan says, and that grant is only reachable when
    the hostname is supplied. Without `fqdn` this endpoint answers the narrower question "does anything
    the organization owns include mail at all", and a customer whose only product is a domain gets
    `included: false` followed by a successful mailbox creation — a screen disagreeing with its own API.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailAllowance
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        fqdn=fqdn,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
) -> Response[Error | MailAllowance]:
    """What the caller's plan grants for mailboxes.

     The preflight the "set up email" screen reads: whether the governing plan includes mailboxes, how
    large each one is, and how many a domain may have. **Reports rather than refuses** — an organization
    with no plan gets `included: false` and an upgrade prompt, not an error, because this is a read
    screen.

    Resolution walks **up** the `parent_org` chain, so a reseller's client organization inherits the
    reseller's plan (CLAUDE.md §2.3). `source` names where the answer came from. `mailbox_limit` is the
    **smaller of the plan's `mailboxes` grant and the platform abuse ceiling**, so it does vary by plan;
    `-1` means both are uncapped. Requires `mail.view`.

    ⭐ **Pass `fqdn` whenever the question is about one domain, which is nearly always.** Since the
    owner's ruling of 2026-08-16 a domain registered with us — or transferred in — grants free mailboxes
    **on itself**, whatever the organization's hosting plan says, and that grant is only reachable when
    the hostname is supplied. Without `fqdn` this endpoint answers the narrower question "does anything
    the organization owns include mail at all", and a customer whose only product is a domain gets
    `included: false` followed by a successful mailbox creation — a screen disagreeing with its own API.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MailAllowance]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        fqdn=fqdn,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    fqdn: str | Unset = UNSET,
) -> Error | MailAllowance | None:
    """What the caller's plan grants for mailboxes.

     The preflight the "set up email" screen reads: whether the governing plan includes mailboxes, how
    large each one is, and how many a domain may have. **Reports rather than refuses** — an organization
    with no plan gets `included: false` and an upgrade prompt, not an error, because this is a read
    screen.

    Resolution walks **up** the `parent_org` chain, so a reseller's client organization inherits the
    reseller's plan (CLAUDE.md §2.3). `source` names where the answer came from. `mailbox_limit` is the
    **smaller of the plan's `mailboxes` grant and the platform abuse ceiling**, so it does vary by plan;
    `-1` means both are uncapped. Requires `mail.view`.

    ⭐ **Pass `fqdn` whenever the question is about one domain, which is nearly always.** Since the
    owner's ruling of 2026-08-16 a domain registered with us — or transferred in — grants free mailboxes
    **on itself**, whatever the organization's hosting plan says, and that grant is only reachable when
    the hostname is supplied. Without `fqdn` this endpoint answers the narrower question "does anything
    the organization owns include mail at all", and a customer whose only product is a domain gets
    `included: false` followed by a successful mailbox creation — a screen disagreeing with its own API.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        fqdn (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MailAllowance
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            fqdn=fqdn,
        )
    ).parsed
