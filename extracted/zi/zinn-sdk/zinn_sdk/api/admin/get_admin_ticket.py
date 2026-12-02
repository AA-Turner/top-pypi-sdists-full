from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_ticket_detail import AdminTicketDetail
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    ticket_id: UUID,
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/tickets/{ticket_id}".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
        "params": params,
    }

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
    locale: str | Unset = UNSET,
) -> Response[AdminTicketDetail | Error]:
    """Get a ticket as staff, including internal notes.

     One ticket from any tenant with its **full** thread — staff-internal notes included. Staff only plus
    `tickets.view`. Each message carries `staff_translation`: the author's own words in the reading
    staff member's language (`?locale=`, else the console's `Accept-Language`), beside `body` and
    `body_original` (docs/1067 §5a).

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> AdminTicketDetail | Error | None:
    """Get a ticket as staff, including internal notes.

     One ticket from any tenant with its **full** thread — staff-internal notes included. Staff only plus
    `tickets.view`. Each message carries `staff_translation`: the author's own words in the reading
    staff member's language (`?locale=`, else the console's `Accept-Language`), beside `body` and
    `body_original` (docs/1067 §5a).

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminTicketDetail | Error
    """

    return sync_detailed(
        ticket_id=ticket_id,
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[AdminTicketDetail | Error]:
    """Get a ticket as staff, including internal notes.

     One ticket from any tenant with its **full** thread — staff-internal notes included. Staff only plus
    `tickets.view`. Each message carries `staff_translation`: the author's own words in the reading
    staff member's language (`?locale=`, else the console's `Accept-Language`), beside `body` and
    `body_original` (docs/1067 §5a).

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminTicketDetail | Error]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> AdminTicketDetail | Error | None:
    """Get a ticket as staff, including internal notes.

     One ticket from any tenant with its **full** thread — staff-internal notes included. Staff only plus
    `tickets.view`. Each message carries `staff_translation`: the author's own words in the reading
    staff member's language (`?locale=`, else the console's `Accept-Language`), beside `body` and
    `body_original` (docs/1067 §5a).

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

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
            locale=locale,
        )
    ).parsed
