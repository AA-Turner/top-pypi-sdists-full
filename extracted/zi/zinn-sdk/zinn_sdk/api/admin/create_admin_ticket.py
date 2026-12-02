from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_create import AdminTicketCreate
from ...models.admin_ticket_detail import AdminTicketDetail
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: AdminTicketCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/tickets",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminTicketDetail | Error | None:
    if response.status_code == 201:
        response_201 = AdminTicketDetail.from_dict(response.json())

        return response_201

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
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketCreate,
) -> Response[AdminTicketDetail | Error]:
    """Start a thread with a customer (staff writes first).

     Opens a ticket in the customer's org whose FIRST message is staff's — an apology, a heads-up. It is
    filed `pending` with `channel: staff`, emits only `ticket.replied` (the customer gets exactly one
    "support has replied" notice) and never `ticket.created`, so no "thanks for getting in touch" mail
    is sent and the 24/7 ticket agent never answers it. `written_in` is the language of `body`: the
    customer's own language is sent as written, English is translated into the customer's account
    language. Staff only plus `tickets.reply`.

    Args:
        body (AdminTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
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
    body: AdminTicketCreate,
) -> AdminTicketDetail | Error | None:
    """Start a thread with a customer (staff writes first).

     Opens a ticket in the customer's org whose FIRST message is staff's — an apology, a heads-up. It is
    filed `pending` with `channel: staff`, emits only `ticket.replied` (the customer gets exactly one
    "support has replied" notice) and never `ticket.created`, so no "thanks for getting in touch" mail
    is sent and the 24/7 ticket agent never answers it. `written_in` is the language of `body`: the
    customer's own language is sent as written, English is translated into the customer's account
    language. Staff only plus `tickets.reply`.

    Args:
        body (AdminTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketDetail | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketCreate,
) -> Response[AdminTicketDetail | Error]:
    """Start a thread with a customer (staff writes first).

     Opens a ticket in the customer's org whose FIRST message is staff's — an apology, a heads-up. It is
    filed `pending` with `channel: staff`, emits only `ticket.replied` (the customer gets exactly one
    "support has replied" notice) and never `ticket.created`, so no "thanks for getting in touch" mail
    is sent and the 24/7 ticket agent never answers it. `written_in` is the language of `body`: the
    customer's own language is sent as written, English is translated into the customer's account
    language. Staff only plus `tickets.reply`.

    Args:
        body (AdminTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AdminTicketCreate,
) -> AdminTicketDetail | Error | None:
    """Start a thread with a customer (staff writes first).

     Opens a ticket in the customer's org whose FIRST message is staff's — an apology, a heads-up. It is
    filed `pending` with `channel: staff`, emits only `ticket.replied` (the customer gets exactly one
    "support has replied" notice) and never `ticket.created`, so no "thanks for getting in touch" mail
    is sent and the 24/7 ticket agent never answers it. `written_in` is the language of `body`: the
    customer's own language is sent as written, English is translated into the customer's account
    language. Staff only plus `tickets.reply`.

    Args:
        body (AdminTicketCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketDetail | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
