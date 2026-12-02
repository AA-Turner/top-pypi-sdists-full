from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_presales_ticket_response_202 import CreatePresalesTicketResponse202
from ...models.error import Error
from ...models.presales_ticket_accepted import PresalesTicketAccepted
from ...models.presales_ticket_input import PresalesTicketInput
from ...types import Response


def _get_kwargs(
    *,
    body: PresalesTicketInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/presales-tickets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted | None:
    if response.status_code == 201:
        response_201 = PresalesTicketAccepted.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = CreatePresalesTicketResponse202.from_dict(response.json())

        return response_202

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
) -> Response[CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesTicketInput,
) -> Response[CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted]:
    """Ask a question before you buy — no account.

     The "Ask before you buy" form on the public site (owner ruling 2026-11-02). Files a GUEST ticket on
    the sales desk with category `presales`; the presales AI answers it and the reply reaches the asker
    by e-mail, and staff are notified with a subject that starts `Pre-sales ticket:`.

    **Anonymous** — no credential, no tenant. Controls fire cheapest first: a fail-closed per-IP
    (3/hour) and global (300/hour) budget, a honeypot field (`website`, answered `202` silently), the
    per-address ticket budget, a blocked sender (`202` silently), then Cloudflare Turnstile. A question
    the content filter flags is still filed and answered, as `presales_spam` at low priority — only a
    Turnstile failure or a rate limit refuses one.

    Args:
        body (PresalesTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted]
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
    body: PresalesTicketInput,
) -> CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted | None:
    """Ask a question before you buy — no account.

     The "Ask before you buy" form on the public site (owner ruling 2026-11-02). Files a GUEST ticket on
    the sales desk with category `presales`; the presales AI answers it and the reply reaches the asker
    by e-mail, and staff are notified with a subject that starts `Pre-sales ticket:`.

    **Anonymous** — no credential, no tenant. Controls fire cheapest first: a fail-closed per-IP
    (3/hour) and global (300/hour) budget, a honeypot field (`website`, answered `202` silently), the
    per-address ticket budget, a blocked sender (`202` silently), then Cloudflare Turnstile. A question
    the content filter flags is still filed and answered, as `presales_spam` at low priority — only a
    Turnstile failure or a rate limit refuses one.

    Args:
        body (PresalesTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesTicketInput,
) -> Response[CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted]:
    """Ask a question before you buy — no account.

     The "Ask before you buy" form on the public site (owner ruling 2026-11-02). Files a GUEST ticket on
    the sales desk with category `presales`; the presales AI answers it and the reply reaches the asker
    by e-mail, and staff are notified with a subject that starts `Pre-sales ticket:`.

    **Anonymous** — no credential, no tenant. Controls fire cheapest first: a fail-closed per-IP
    (3/hour) and global (300/hour) budget, a honeypot field (`website`, answered `202` silently), the
    per-address ticket budget, a blocked sender (`202` silently), then Cloudflare Turnstile. A question
    the content filter flags is still filed and answered, as `presales_spam` at low priority — only a
    Turnstile failure or a rate limit refuses one.

    Args:
        body (PresalesTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PresalesTicketInput,
) -> CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted | None:
    """Ask a question before you buy — no account.

     The "Ask before you buy" form on the public site (owner ruling 2026-11-02). Files a GUEST ticket on
    the sales desk with category `presales`; the presales AI answers it and the reply reaches the asker
    by e-mail, and staff are notified with a subject that starts `Pre-sales ticket:`.

    **Anonymous** — no credential, no tenant. Controls fire cheapest first: a fail-closed per-IP
    (3/hour) and global (300/hour) budget, a honeypot field (`website`, answered `202` silently), the
    per-address ticket budget, a blocked sender (`202` silently), then Cloudflare Turnstile. A question
    the content filter flags is still filed and answered, as `presales_spam` at low priority — only a
    Turnstile failure or a rate limit refuses one.

    Args:
        body (PresalesTicketInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatePresalesTicketResponse202 | Error | PresalesTicketAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
