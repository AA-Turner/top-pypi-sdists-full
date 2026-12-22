from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.domain_bulk_action_request import DomainBulkActionRequest
from ...models.domain_bulk_results import DomainBulkResults
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DomainBulkActionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/bulk-actions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DomainBulkResults | Error | None:
    if response.status_code == 200:
        response_200 = DomainBulkResults.from_dict(response.json())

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
) -> Response[DomainBulkResults | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> Response[DomainBulkResults | Error]:
    """Apply one action to many domains, with a result per domain.

     Applies the action to each domain through **the same write path as the one-domain endpoints**
    (`updateDomainSettings`, `setNameservers`, `updateDomainContact`), so each row is refused for
    exactly the reasons, and in the words, those endpoints use. Each row is `applied`, `no_change`,
    `refused` (with `message` and, where the refusal is a registered one, `refusal` for a localized
    rendering), `unsupported` (held in a linked registrar account, named in `via`, whose connection
    cannot write this setting yet) or `elsewhere` (registered at another registrar no linked account
    holds; never sent to one). A nameserver change to a domain held in a linked account is written
    through that connection (the linked driver's own nameserver update, after the same empty-apex
    refusal) and the row carries `via`. One refused domain never undoes another.

    `mail_records` publishes each domain's SPF, DKIM and DMARC through the same write as
    `applyMailDeliverability` and needs `mail.manage` too: a domain whose records are already right is
    `no_change`, one with no email with us is `no_change` with `mail: none`, and one whose zone holds
    records the fix would replace (or whose apex MX is somebody else's) is `refused` with the one-domain
    refusal - bulk never confirms a replacement; that stays a deliberate act on the domain's own Email
    page.
    `mail_forwarder_add` adds ONE email forwarder (`forwarder`, a `MailForwarderCreate`) on every
    selected domain that has email with us, through the same write as `createMailForwarder`, and needs
    `mail.manage` too. A forwarder with no target is a 422 before any domain is asked; a domain that
    already forwards that source to the same targets is `no_change`; one with no email with us is
    `no_change` with `mail: none` (`cannot` in the preview); a source the domain cannot take (a full
    address on another domain) is `refused` on that row only.
    `mail_mailbox_add` adds ONE mailbox (`mailbox`: `local`, `send`, `receive`) on every selected domain
    that has email with us, through the same write as `createMailbox` (the domain's mailbox allowance
    included), and needs `mail.manage`. A `password` in the body is a 422: each applied row carries its
    own made `password` and the `address`, once. A domain that already has that mailbox is `no_change`
    with `mailbox_exists`; one with no email with us is `no_change` with `mail: none`; one at its
    mailbox allowance is `refused` on that row only, and nothing is made there.

    ⛔ At most 25 ids per call, and that is a transport bound, not a cap on the work: every row is a
    registrar round-trip inside this request. Send a larger selection in consecutive calls (the
    dashboard and MCP clients do), rendering each call's rows as they return; a longer list is refused,
    never silently truncated. Every change is audit-logged per domain. Requires `domains.dns.manage`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainBulkResults | Error]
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
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> DomainBulkResults | Error | None:
    """Apply one action to many domains, with a result per domain.

     Applies the action to each domain through **the same write path as the one-domain endpoints**
    (`updateDomainSettings`, `setNameservers`, `updateDomainContact`), so each row is refused for
    exactly the reasons, and in the words, those endpoints use. Each row is `applied`, `no_change`,
    `refused` (with `message` and, where the refusal is a registered one, `refusal` for a localized
    rendering), `unsupported` (held in a linked registrar account, named in `via`, whose connection
    cannot write this setting yet) or `elsewhere` (registered at another registrar no linked account
    holds; never sent to one). A nameserver change to a domain held in a linked account is written
    through that connection (the linked driver's own nameserver update, after the same empty-apex
    refusal) and the row carries `via`. One refused domain never undoes another.

    `mail_records` publishes each domain's SPF, DKIM and DMARC through the same write as
    `applyMailDeliverability` and needs `mail.manage` too: a domain whose records are already right is
    `no_change`, one with no email with us is `no_change` with `mail: none`, and one whose zone holds
    records the fix would replace (or whose apex MX is somebody else's) is `refused` with the one-domain
    refusal - bulk never confirms a replacement; that stays a deliberate act on the domain's own Email
    page.
    `mail_forwarder_add` adds ONE email forwarder (`forwarder`, a `MailForwarderCreate`) on every
    selected domain that has email with us, through the same write as `createMailForwarder`, and needs
    `mail.manage` too. A forwarder with no target is a 422 before any domain is asked; a domain that
    already forwards that source to the same targets is `no_change`; one with no email with us is
    `no_change` with `mail: none` (`cannot` in the preview); a source the domain cannot take (a full
    address on another domain) is `refused` on that row only.
    `mail_mailbox_add` adds ONE mailbox (`mailbox`: `local`, `send`, `receive`) on every selected domain
    that has email with us, through the same write as `createMailbox` (the domain's mailbox allowance
    included), and needs `mail.manage`. A `password` in the body is a 422: each applied row carries its
    own made `password` and the `address`, once. A domain that already has that mailbox is `no_change`
    with `mailbox_exists`; one with no email with us is `no_change` with `mail: none`; one at its
    mailbox allowance is `refused` on that row only, and nothing is made there.

    ⛔ At most 25 ids per call, and that is a transport bound, not a cap on the work: every row is a
    registrar round-trip inside this request. Send a larger selection in consecutive calls (the
    dashboard and MCP clients do), rendering each call's rows as they return; a longer list is refused,
    never silently truncated. Every change is audit-logged per domain. Requires `domains.dns.manage`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainBulkResults | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> Response[DomainBulkResults | Error]:
    """Apply one action to many domains, with a result per domain.

     Applies the action to each domain through **the same write path as the one-domain endpoints**
    (`updateDomainSettings`, `setNameservers`, `updateDomainContact`), so each row is refused for
    exactly the reasons, and in the words, those endpoints use. Each row is `applied`, `no_change`,
    `refused` (with `message` and, where the refusal is a registered one, `refusal` for a localized
    rendering), `unsupported` (held in a linked registrar account, named in `via`, whose connection
    cannot write this setting yet) or `elsewhere` (registered at another registrar no linked account
    holds; never sent to one). A nameserver change to a domain held in a linked account is written
    through that connection (the linked driver's own nameserver update, after the same empty-apex
    refusal) and the row carries `via`. One refused domain never undoes another.

    `mail_records` publishes each domain's SPF, DKIM and DMARC through the same write as
    `applyMailDeliverability` and needs `mail.manage` too: a domain whose records are already right is
    `no_change`, one with no email with us is `no_change` with `mail: none`, and one whose zone holds
    records the fix would replace (or whose apex MX is somebody else's) is `refused` with the one-domain
    refusal - bulk never confirms a replacement; that stays a deliberate act on the domain's own Email
    page.
    `mail_forwarder_add` adds ONE email forwarder (`forwarder`, a `MailForwarderCreate`) on every
    selected domain that has email with us, through the same write as `createMailForwarder`, and needs
    `mail.manage` too. A forwarder with no target is a 422 before any domain is asked; a domain that
    already forwards that source to the same targets is `no_change`; one with no email with us is
    `no_change` with `mail: none` (`cannot` in the preview); a source the domain cannot take (a full
    address on another domain) is `refused` on that row only.
    `mail_mailbox_add` adds ONE mailbox (`mailbox`: `local`, `send`, `receive`) on every selected domain
    that has email with us, through the same write as `createMailbox` (the domain's mailbox allowance
    included), and needs `mail.manage`. A `password` in the body is a 422: each applied row carries its
    own made `password` and the `address`, once. A domain that already has that mailbox is `no_change`
    with `mailbox_exists`; one with no email with us is `no_change` with `mail: none`; one at its
    mailbox allowance is `refused` on that row only, and nothing is made there.

    ⛔ At most 25 ids per call, and that is a transport bound, not a cap on the work: every row is a
    registrar round-trip inside this request. Send a larger selection in consecutive calls (the
    dashboard and MCP clients do), rendering each call's rows as they return; a longer list is refused,
    never silently truncated. Every change is audit-logged per domain. Requires `domains.dns.manage`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DomainBulkResults | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DomainBulkActionRequest,
) -> DomainBulkResults | Error | None:
    """Apply one action to many domains, with a result per domain.

     Applies the action to each domain through **the same write path as the one-domain endpoints**
    (`updateDomainSettings`, `setNameservers`, `updateDomainContact`), so each row is refused for
    exactly the reasons, and in the words, those endpoints use. Each row is `applied`, `no_change`,
    `refused` (with `message` and, where the refusal is a registered one, `refusal` for a localized
    rendering), `unsupported` (held in a linked registrar account, named in `via`, whose connection
    cannot write this setting yet) or `elsewhere` (registered at another registrar no linked account
    holds; never sent to one). A nameserver change to a domain held in a linked account is written
    through that connection (the linked driver's own nameserver update, after the same empty-apex
    refusal) and the row carries `via`. One refused domain never undoes another.

    `mail_records` publishes each domain's SPF, DKIM and DMARC through the same write as
    `applyMailDeliverability` and needs `mail.manage` too: a domain whose records are already right is
    `no_change`, one with no email with us is `no_change` with `mail: none`, and one whose zone holds
    records the fix would replace (or whose apex MX is somebody else's) is `refused` with the one-domain
    refusal - bulk never confirms a replacement; that stays a deliberate act on the domain's own Email
    page.
    `mail_forwarder_add` adds ONE email forwarder (`forwarder`, a `MailForwarderCreate`) on every
    selected domain that has email with us, through the same write as `createMailForwarder`, and needs
    `mail.manage` too. A forwarder with no target is a 422 before any domain is asked; a domain that
    already forwards that source to the same targets is `no_change`; one with no email with us is
    `no_change` with `mail: none` (`cannot` in the preview); a source the domain cannot take (a full
    address on another domain) is `refused` on that row only.
    `mail_mailbox_add` adds ONE mailbox (`mailbox`: `local`, `send`, `receive`) on every selected domain
    that has email with us, through the same write as `createMailbox` (the domain's mailbox allowance
    included), and needs `mail.manage`. A `password` in the body is a 422: each applied row carries its
    own made `password` and the `address`, once. A domain that already has that mailbox is `no_change`
    with `mailbox_exists`; one with no email with us is `no_change` with `mail: none`; one at its
    mailbox allowance is `refused` on that row only, and nothing is made there.

    ⛔ At most 25 ids per call, and that is a transport bound, not a cap on the work: every row is a
    registrar round-trip inside this request. Send a larger selection in consecutive calls (the
    dashboard and MCP clients do), rendering each call's rows as they return; a longer list is refused,
    never silently truncated. Every change is audit-logged per domain. Requires `domains.dns.manage`.

    Args:
        body (DomainBulkActionRequest): One bulk domain action over an explicit selection.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DomainBulkResults | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
