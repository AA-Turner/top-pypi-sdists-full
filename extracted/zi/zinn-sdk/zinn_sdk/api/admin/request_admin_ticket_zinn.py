from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_zinn_started import AdminTicketZinnStarted
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/tickets/{ticket_id}/zinn".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTicketZinnStarted | Error | None:
    if response.status_code == 202:
        response_202 = AdminTicketZinnStarted.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminTicketZinnStarted | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminTicketZinnStarted | Error]:
    """Let Zinn® handle this ticket.

     Starts the AI support agent on the customer's newest message now, whatever the agent's switch or
    rollout scope (V1's "Let Zinn® handle this ticket"; docs/1001 §1.1). The work runs in the background
    (`202`); pressing twice starts it once. `409` when there is nothing for Zinn® to do: the ticket is
    closed, it has no customer message, Zinn® already answered the newest one, or it is our own mailbox.
    A newest message Zinn® HANDED to staff can be given back: Zinn® runs on it again and answers it on
    the AI path. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketZinnStarted | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminTicketZinnStarted | Error | None:
    """Let Zinn® handle this ticket.

     Starts the AI support agent on the customer's newest message now, whatever the agent's switch or
    rollout scope (V1's "Let Zinn® handle this ticket"; docs/1001 §1.1). The work runs in the background
    (`202`); pressing twice starts it once. `409` when there is nothing for Zinn® to do: the ticket is
    closed, it has no customer message, Zinn® already answered the newest one, or it is our own mailbox.
    A newest message Zinn® HANDED to staff can be given back: Zinn® runs on it again and answers it on
    the AI path. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketZinnStarted | Error
    """

    return sync_detailed(
        ticket_id=ticket_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminTicketZinnStarted | Error]:
    """Let Zinn® handle this ticket.

     Starts the AI support agent on the customer's newest message now, whatever the agent's switch or
    rollout scope (V1's "Let Zinn® handle this ticket"; docs/1001 §1.1). The work runs in the background
    (`202`); pressing twice starts it once. `409` when there is nothing for Zinn® to do: the ticket is
    closed, it has no customer message, Zinn® already answered the newest one, or it is our own mailbox.
    A newest message Zinn® HANDED to staff can be given back: Zinn® runs on it again and answers it on
    the AI path. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketZinnStarted | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminTicketZinnStarted | Error | None:
    """Let Zinn® handle this ticket.

     Starts the AI support agent on the customer's newest message now, whatever the agent's switch or
    rollout scope (V1's "Let Zinn® handle this ticket"; docs/1001 §1.1). The work runs in the background
    (`202`); pressing twice starts it once. `409` when there is nothing for Zinn® to do: the ticket is
    closed, it has no customer message, Zinn® already answered the newest one, or it is our own mailbox.
    A newest message Zinn® HANDED to staff can be given back: Zinn® runs on it again and answers it on
    the AI path. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketZinnStarted | Error
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            client=client,
        )
    ).parsed
