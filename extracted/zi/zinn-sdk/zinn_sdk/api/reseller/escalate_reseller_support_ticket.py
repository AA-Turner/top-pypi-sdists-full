from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_support_escalation import ResellerSupportEscalation
from ...models.reseller_support_ticket_detail import ResellerSupportTicketDetail
from ...types import UNSET, Response, Unset


def _get_kwargs(
    ticket_id: UUID,
    *,
    body: ResellerSupportEscalation,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/support/tickets/{ticket_id}/escalate".format(
            ticket_id=quote(str(ticket_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerSupportTicketDetail | None:
    if response.status_code == 201:
        response_201 = ResellerSupportTicketDetail.from_dict(response.json())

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
) -> Response[Error | ResellerSupportTicketDetail]:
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
    body: ResellerSupportEscalation,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerSupportTicketDetail]:
    """Escalate a client ticket to platform support.

     Opens a ticket in YOUR organization, on behalf of the client, with your note first and the client's
    thread quoted under it. Platform support answers you there and you relay the answer; the client's
    ticket stays on your desk with an internal note linking the two. Escalating the same ticket twice
    returns the first escalation. Requires `reseller.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerSupportEscalation):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerSupportTicketDetail]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerSupportEscalation,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerSupportTicketDetail | None:
    """Escalate a client ticket to platform support.

     Opens a ticket in YOUR organization, on behalf of the client, with your note first and the client's
    thread quoted under it. Platform support answers you there and you relay the answer; the client's
    ticket stays on your desk with an internal note linking the two. Escalating the same ticket twice
    returns the first escalation. Requires `reseller.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerSupportEscalation):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerSupportTicketDetail
    """

    return sync_detailed(
        ticket_id=ticket_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerSupportEscalation,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerSupportTicketDetail]:
    """Escalate a client ticket to platform support.

     Opens a ticket in YOUR organization, on behalf of the client, with your note first and the client's
    thread quoted under it. Platform support answers you there and you relay the answer; the client's
    ticket stays on your desk with an internal note linking the two. Escalating the same ticket twice
    returns the first escalation. Requires `reseller.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerSupportEscalation):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerSupportTicketDetail]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerSupportEscalation,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerSupportTicketDetail | None:
    """Escalate a client ticket to platform support.

     Opens a ticket in YOUR organization, on behalf of the client, with your note first and the client's
    thread quoted under it. Platform support answers you there and you relay the answer; the client's
    ticket stays on your desk with an internal note linking the two. Escalating the same ticket twice
    returns the first escalation. Requires `reseller.manage`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerSupportEscalation):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerSupportTicketDetail
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
