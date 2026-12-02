from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_detail import AdminTicketDetail
from ...models.admin_ticket_update import AdminTicketUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
    *,
    body: AdminTicketUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/tickets/{ticket_id}".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTicketDetail | Error | None:
    if response.status_code == 200:
        response_200 = AdminTicketDetail.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminTicketDetail | Error]:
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
    body: AdminTicketUpdate,
) -> Response[AdminTicketDetail | Error]:
    """Triage a ticket (status, priority, assignment).

     Applies a staff triage change. Any field may be omitted to leave it unchanged; sending `assignee_id:
    null` explicitly unassigns. An `assignee_id` that is not an assignable agent (`GET
    /v1/admin/tickets/agents`) is a `422` coded `TICKET_ASSIGNEE_INVALID`, never a silent unassign.
    Staff may move a ticket to any status including reopening a closed one — that is the escape hatch
    the closed-thread rule depends on. Publishes `ticket.status_changed` and/or `ticket.assigned`. Staff
    only plus `tickets.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketUpdate): A staff triage change. Every field is optional; an omitted field
            is left alone. An explicit null `assignee_id` unassigns — that is why absent and null must
            not be conflated here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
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
    body: AdminTicketUpdate,
) -> AdminTicketDetail | Error | None:
    """Triage a ticket (status, priority, assignment).

     Applies a staff triage change. Any field may be omitted to leave it unchanged; sending `assignee_id:
    null` explicitly unassigns. An `assignee_id` that is not an assignable agent (`GET
    /v1/admin/tickets/agents`) is a `422` coded `TICKET_ASSIGNEE_INVALID`, never a silent unassign.
    Staff may move a ticket to any status including reopening a closed one — that is the escape hatch
    the closed-thread rule depends on. Publishes `ticket.status_changed` and/or `ticket.assigned`. Staff
    only plus `tickets.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketUpdate): A staff triage change. Every field is optional; an omitted field
            is left alone. An explicit null `assignee_id` unassigns — that is why absent and null must
            not be conflated here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketDetail | Error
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
    body: AdminTicketUpdate,
) -> Response[AdminTicketDetail | Error]:
    """Triage a ticket (status, priority, assignment).

     Applies a staff triage change. Any field may be omitted to leave it unchanged; sending `assignee_id:
    null` explicitly unassigns. An `assignee_id` that is not an assignable agent (`GET
    /v1/admin/tickets/agents`) is a `422` coded `TICKET_ASSIGNEE_INVALID`, never a silent unassign.
    Staff may move a ticket to any status including reopening a closed one — that is the escape hatch
    the closed-thread rule depends on. Publishes `ticket.status_changed` and/or `ticket.assigned`. Staff
    only plus `tickets.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketUpdate): A staff triage change. Every field is optional; an omitted field
            is left alone. An explicit null `assignee_id` unassigns — that is why absent and null must
            not be conflated here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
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
    body: AdminTicketUpdate,
) -> AdminTicketDetail | Error | None:
    """Triage a ticket (status, priority, assignment).

     Applies a staff triage change. Any field may be omitted to leave it unchanged; sending `assignee_id:
    null` explicitly unassigns. An `assignee_id` that is not an assignable agent (`GET
    /v1/admin/tickets/agents`) is a `422` coded `TICKET_ASSIGNEE_INVALID`, never a silent unassign.
    Staff may move a ticket to any status including reopening a closed one — that is the escape hatch
    the closed-thread rule depends on. Publishes `ticket.status_changed` and/or `ticket.assigned`. Staff
    only plus `tickets.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminTicketUpdate): A staff triage change. Every field is optional; an omitted field
            is left alone. An explicit null `assignee_id` unassigns — that is why absent and null must
            not be conflated here.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketDetail | Error
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            client=client,
            body=body,
        )
    ).parsed
