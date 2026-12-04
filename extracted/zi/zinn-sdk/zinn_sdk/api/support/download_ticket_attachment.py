from http import HTTPStatus
from io import BytesIO
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import File, Response


def _get_kwargs(
    ticket_id: UUID,
    attachment_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/tickets/{ticket_id}/attachments/{attachment_id}".format(
            ticket_id=quote(str(ticket_id), safe=""),
            attachment_id=quote(str(attachment_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | File | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.content))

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | File]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ticket_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | File]:
    """Download a ticket attachment.

     The file's bytes, served `Content-Disposition: attachment` with `nosniff` and a sandboxing CSP so it
    cannot execute in the caller's origin. An HTML attachment is served as `application/octet-stream`,
    never `text/html`.

    ⛔ Answers **422**, not 404, when the file exists but has not passed its malware scan — a customer
    whose upload is quarantined must not be told their file vanished. The error code distinguishes
    `pending` (wait) from `infected`/`error` (never served). Requires `tickets.view`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        attachment_id=attachment_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ticket_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | File | None:
    """Download a ticket attachment.

     The file's bytes, served `Content-Disposition: attachment` with `nosniff` and a sandboxing CSP so it
    cannot execute in the caller's origin. An HTML attachment is served as `application/octet-stream`,
    never `text/html`.

    ⛔ Answers **422**, not 404, when the file exists but has not passed its malware scan — a customer
    whose upload is quarantined must not be told their file vanished. The error code distinguishes
    `pending` (wait) from `infected`/`error` (never served). Requires `tickets.view`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return sync_detailed(
        ticket_id=ticket_id,
        attachment_id=attachment_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    ticket_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | File]:
    """Download a ticket attachment.

     The file's bytes, served `Content-Disposition: attachment` with `nosniff` and a sandboxing CSP so it
    cannot execute in the caller's origin. An HTML attachment is served as `application/octet-stream`,
    never `text/html`.

    ⛔ Answers **422**, not 404, when the file exists but has not passed its malware scan — a customer
    whose upload is quarantined must not be told their file vanished. The error code distinguishes
    `pending` (wait) from `infected`/`error` (never served). Requires `tickets.view`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        ticket_id=ticket_id,
        attachment_id=attachment_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ticket_id: UUID,
    attachment_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | File | None:
    """Download a ticket attachment.

     The file's bytes, served `Content-Disposition: attachment` with `nosniff` and a sandboxing CSP so it
    cannot execute in the caller's origin. An HTML attachment is served as `application/octet-stream`,
    never `text/html`.

    ⛔ Answers **422**, not 404, when the file exists but has not passed its malware scan — a customer
    whose upload is quarantined must not be told their file vanished. The error code distinguishes
    `pending` (wait) from `infected`/`error` (never served). Requires `tickets.view`.

    Args:
        ticket_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        attachment_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return (
        await asyncio_detailed(
            ticket_id=ticket_id,
            attachment_id=attachment_id,
            client=client,
        )
    ).parsed
