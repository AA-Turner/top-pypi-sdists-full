from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_support_discarded import PluginSupportDiscarded
from ...models.plugin_support_ticket_created import PluginSupportTicketCreated
from ...models.plugin_support_ticket_input import PluginSupportTicketInput
from ...types import Response


def _get_kwargs(
    *,
    body: PluginSupportTicketInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/plugin-support/tickets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginSupportDiscarded | PluginSupportTicketCreated | None:
    if response.status_code == 201:
        response_201 = PluginSupportTicketCreated.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = PluginSupportDiscarded.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | PluginSupportDiscarded | PluginSupportTicketCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: PluginSupportTicketInput,
) -> Response[Error | PluginSupportDiscarded | PluginSupportTicketCreated]:
    """Open a plugin support ticket — from a plugin or a product website's form.

     One intake for every plugin support request (X1, ADR 0035). Either a connection token (a connected
    plugin) or no credential and an `email` (the product websites' forms,
    `zinndigital.com/support/plugins`, and a plugin that has not connected). The ticket lands in the one
    Zinn-owned "Zinn® plugin support" organization, tagged with its product; staff see it in the
    ordinary ticket queue.

    `diagnostics` is stored ONLY when `consent_diagnostics` is `true`. Each `credentials[].secret` is
    written to Vault — never to the database, never logged, never returned by a list or read — and
    purged **30 days after the ticket closes** (owner, D32). Staff read one with
    `revealPluginSupportCredential`, which is audited.

    `licence` is a **claim**. Pro licences no longer buy priority (owner, 2026-11-12): priority is
    `high` only when the engine has VERIFIED the install and its licence with Freemius AND that licence
    was live at the 2026-11-12 cut, until the renewal that was due at the cut (a lifetime licence held
    at the cut keeps it forever). Every other ticket, including an unverifiable claim, files at `normal`
    and the staff screen says why.

    The contact gets the standard confirmation e-mail in their own language; staff replies reach them by
    e-mail with the reply in the message, and a reply from their address files onto the ticket as
    theirs.

    CORS is answered on this path for exactly `https://tranzly.io`, `https://www.tranzly.io`,
    `https://pagebuildersandwich.com`, `https://www.pagebuildersandwich.com` and
    `https://zinndigital.com`. Budgets: 10/hour per IP, 5/hour per e-mail, 30/day per connection (`429`
    with `Retry-After`). A filled `website` honeypot answers `202` and stores nothing.

    Args:
        body (PluginSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | PluginSupportTicketCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
    body: PluginSupportTicketInput,
) -> Error | PluginSupportDiscarded | PluginSupportTicketCreated | None:
    """Open a plugin support ticket — from a plugin or a product website's form.

     One intake for every plugin support request (X1, ADR 0035). Either a connection token (a connected
    plugin) or no credential and an `email` (the product websites' forms,
    `zinndigital.com/support/plugins`, and a plugin that has not connected). The ticket lands in the one
    Zinn-owned "Zinn® plugin support" organization, tagged with its product; staff see it in the
    ordinary ticket queue.

    `diagnostics` is stored ONLY when `consent_diagnostics` is `true`. Each `credentials[].secret` is
    written to Vault — never to the database, never logged, never returned by a list or read — and
    purged **30 days after the ticket closes** (owner, D32). Staff read one with
    `revealPluginSupportCredential`, which is audited.

    `licence` is a **claim**. Pro licences no longer buy priority (owner, 2026-11-12): priority is
    `high` only when the engine has VERIFIED the install and its licence with Freemius AND that licence
    was live at the 2026-11-12 cut, until the renewal that was due at the cut (a lifetime licence held
    at the cut keeps it forever). Every other ticket, including an unverifiable claim, files at `normal`
    and the staff screen says why.

    The contact gets the standard confirmation e-mail in their own language; staff replies reach them by
    e-mail with the reply in the message, and a reply from their address files onto the ticket as
    theirs.

    CORS is answered on this path for exactly `https://tranzly.io`, `https://www.tranzly.io`,
    `https://pagebuildersandwich.com`, `https://www.pagebuildersandwich.com` and
    `https://zinndigital.com`. Budgets: 10/hour per IP, 5/hour per e-mail, 30/day per connection (`429`
    with `Retry-After`). A filled `website` honeypot answers `202` and stores nothing.

    Args:
        body (PluginSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | PluginSupportTicketCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: PluginSupportTicketInput,
) -> Response[Error | PluginSupportDiscarded | PluginSupportTicketCreated]:
    """Open a plugin support ticket — from a plugin or a product website's form.

     One intake for every plugin support request (X1, ADR 0035). Either a connection token (a connected
    plugin) or no credential and an `email` (the product websites' forms,
    `zinndigital.com/support/plugins`, and a plugin that has not connected). The ticket lands in the one
    Zinn-owned "Zinn® plugin support" organization, tagged with its product; staff see it in the
    ordinary ticket queue.

    `diagnostics` is stored ONLY when `consent_diagnostics` is `true`. Each `credentials[].secret` is
    written to Vault — never to the database, never logged, never returned by a list or read — and
    purged **30 days after the ticket closes** (owner, D32). Staff read one with
    `revealPluginSupportCredential`, which is audited.

    `licence` is a **claim**. Pro licences no longer buy priority (owner, 2026-11-12): priority is
    `high` only when the engine has VERIFIED the install and its licence with Freemius AND that licence
    was live at the 2026-11-12 cut, until the renewal that was due at the cut (a lifetime licence held
    at the cut keeps it forever). Every other ticket, including an unverifiable claim, files at `normal`
    and the staff screen says why.

    The contact gets the standard confirmation e-mail in their own language; staff replies reach them by
    e-mail with the reply in the message, and a reply from their address files onto the ticket as
    theirs.

    CORS is answered on this path for exactly `https://tranzly.io`, `https://www.tranzly.io`,
    `https://pagebuildersandwich.com`, `https://www.pagebuildersandwich.com` and
    `https://zinndigital.com`. Budgets: 10/hour per IP, 5/hour per e-mail, 30/day per connection (`429`
    with `Retry-After`). A filled `website` honeypot answers `202` and stores nothing.

    Args:
        body (PluginSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginSupportDiscarded | PluginSupportTicketCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: PluginSupportTicketInput,
) -> Error | PluginSupportDiscarded | PluginSupportTicketCreated | None:
    """Open a plugin support ticket — from a plugin or a product website's form.

     One intake for every plugin support request (X1, ADR 0035). Either a connection token (a connected
    plugin) or no credential and an `email` (the product websites' forms,
    `zinndigital.com/support/plugins`, and a plugin that has not connected). The ticket lands in the one
    Zinn-owned "Zinn® plugin support" organization, tagged with its product; staff see it in the
    ordinary ticket queue.

    `diagnostics` is stored ONLY when `consent_diagnostics` is `true`. Each `credentials[].secret` is
    written to Vault — never to the database, never logged, never returned by a list or read — and
    purged **30 days after the ticket closes** (owner, D32). Staff read one with
    `revealPluginSupportCredential`, which is audited.

    `licence` is a **claim**. Pro licences no longer buy priority (owner, 2026-11-12): priority is
    `high` only when the engine has VERIFIED the install and its licence with Freemius AND that licence
    was live at the 2026-11-12 cut, until the renewal that was due at the cut (a lifetime licence held
    at the cut keeps it forever). Every other ticket, including an unverifiable claim, files at `normal`
    and the staff screen says why.

    The contact gets the standard confirmation e-mail in their own language; staff replies reach them by
    e-mail with the reply in the message, and a reply from their address files onto the ticket as
    theirs.

    CORS is answered on this path for exactly `https://tranzly.io`, `https://www.tranzly.io`,
    `https://pagebuildersandwich.com`, `https://www.pagebuildersandwich.com` and
    `https://zinndigital.com`. Budgets: 10/hour per IP, 5/hour per e-mail, 30/day per connection (`429`
    with `Retry-After`). A filled `website` honeypot answers `202` and stores nothing.

    Args:
        body (PluginSupportTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginSupportDiscarded | PluginSupportTicketCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
