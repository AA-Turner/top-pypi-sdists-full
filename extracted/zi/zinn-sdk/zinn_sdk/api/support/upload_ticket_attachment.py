from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.ticket_attachment import TicketAttachment
from ...models.upload_ticket_attachment_body import UploadTicketAttachmentBody
from ...types import Response


def _get_kwargs(
    ticket_id: UUID,
    message_id: UUID,
    *,
    body: UploadTicketAttachmentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/tickets/{ticket_id}/messages/{message_id}/attachments".format(
            ticket_id=quote(str(ticket_id), safe=""),
            message_id=quote(str(message_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TicketAttachment | None:
    if response.status_code == 201:
        response_201 = TicketAttachment.from_dict(response.json())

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
) -> Response[Error | TicketAttachment]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ticket_id: UUID,
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadTicketAttachmentBody,
) -> Response[Error | TicketAttachment]:
    """Attach a file to a ticket message.

     Uploads one file and records it against the message. The file is accepted immediately and is **not
    downloadable by anyone — including staff — until a malware scan has passed** (`scan_state: clean`).

    ⛔ Only the types on the allow-list are accepted, and the declared content type is verified against
    the file's own leading bytes: a `.png` beginning `MZ` is refused whatever the header says. Maximum
    25 MB. Requires `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        message_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadTicketAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketAttachment]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        message_id=message_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadTicketAttachmentBody,
) -> Error | TicketAttachment | None:
    """Attach a file to a ticket message.

     Uploads one file and records it against the message. The file is accepted immediately and is **not
    downloadable by anyone — including staff — until a malware scan has passed** (`scan_state: clean`).

    ⛔ Only the types on the allow-list are accepted, and the declared content type is verified against
    the file's own leading bytes: a `.png` beginning `MZ` is refused whatever the header says. Maximum
    25 MB. Requires `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        message_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadTicketAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketAttachment
    """

    return sync_detailed(
        ticket_id=ticket_id,
        message_id=message_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadTicketAttachmentBody,
) -> Response[Error | TicketAttachment]:
    """Attach a file to a ticket message.

     Uploads one file and records it against the message. The file is accepted immediately and is **not
    downloadable by anyone — including staff — until a malware scan has passed** (`scan_state: clean`).

    ⛔ Only the types on the allow-list are accepted, and the declared content type is verified against
    the file's own leading bytes: a `.png` beginning `MZ` is refused whatever the header says. Maximum
    25 MB. Requires `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        message_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadTicketAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TicketAttachment]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        message_id=message_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    message_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadTicketAttachmentBody,
) -> Error | TicketAttachment | None:
    """Attach a file to a ticket message.

     Uploads one file and records it against the message. The file is accepted immediately and is **not
    downloadable by anyone — including staff — until a malware scan has passed** (`scan_state: clean`).

    ⛔ Only the types on the allow-list are accepted, and the declared content type is verified against
    the file's own leading bytes: a `.png` beginning `MZ` is refused whatever the header says. Maximum
    25 MB. Requires `tickets.reply`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        message_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadTicketAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TicketAttachment
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            message_id=message_id,
            client=client,
            body=body,
        )
    ).parsed
