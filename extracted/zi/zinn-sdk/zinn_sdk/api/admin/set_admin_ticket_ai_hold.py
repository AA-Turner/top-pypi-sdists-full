from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_ai_hold_result import AdminTicketAiHoldResult
from ...models.admin_ticket_ai_hold_update import AdminTicketAiHoldUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
    *,
    body: AdminTicketAiHoldUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/tickets/{ticket_id}/ai-hold".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTicketAiHoldResult | Error | None:
    if response.status_code == 200:
        response_200 = AdminTicketAiHoldResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminTicketAiHoldResult | Error]:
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
    body: AdminTicketAiHoldUpdate,
) -> Response[AdminTicketAiHoldResult | Error]:
    """Stop or release the AI on one ticket.

     A per-ticket exception set by staff, off by default. While held, no AI reply is written or posted on
    this ticket (a run already in flight is stopped at its post), and a customer message still reaches
    staff and raises an alert. Releasing it restores normal handling from the next customer message.
    Idempotent; a change is audit-logged. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketAiHoldUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketAiHoldResult | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketAiHoldUpdate,
) -> AdminTicketAiHoldResult | Error | None:
    """Stop or release the AI on one ticket.

     A per-ticket exception set by staff, off by default. While held, no AI reply is written or posted on
    this ticket (a run already in flight is stopped at its post), and a customer message still reaches
    staff and raises an alert. Releasing it restores normal handling from the next customer message.
    Idempotent; a change is audit-logged. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketAiHoldUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketAiHoldResult | Error
    """

    return sync_detailed(
        ticket_id=ticket_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketAiHoldUpdate,
) -> Response[AdminTicketAiHoldResult | Error]:
    """Stop or release the AI on one ticket.

     A per-ticket exception set by staff, off by default. While held, no AI reply is written or posted on
    this ticket (a run already in flight is stopped at its post), and a customer message still reaches
    staff and raises an alert. Releasing it restores normal handling from the next customer message.
    Idempotent; a change is audit-logged. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketAiHoldUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketAiHoldResult | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketAiHoldUpdate,
) -> AdminTicketAiHoldResult | Error | None:
    """Stop or release the AI on one ticket.

     A per-ticket exception set by staff, off by default. While held, no AI reply is written or posted on
    this ticket (a run already in flight is stopped at its post), and a customer message still reaches
    staff and raises an alert. Releasing it restores normal handling from the next customer message.
    Idempotent; a change is audit-logged. Staff only plus `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketAiHoldUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketAiHoldResult | Error
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            client=client,
            body=body,
        )
    ).parsed
