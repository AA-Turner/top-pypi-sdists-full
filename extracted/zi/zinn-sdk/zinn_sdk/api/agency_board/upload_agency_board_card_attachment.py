from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_attachment import AgencyBoardAttachment
from ...models.error import Error
from ...models.upload_agency_board_card_attachment_body import UploadAgencyBoardCardAttachmentBody
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    card_id: UUID,
    *,
    body: UploadAgencyBoardCardAttachmentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/cards/{card_id}/attachments".format(
            board_id=quote(str(board_id), safe=""),
            card_id=quote(str(card_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardAttachment | Error | None:
    if response.status_code == 201:
        response_201 = AgencyBoardAttachment.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardAttachment | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyBoardCardAttachmentBody,
) -> Response[AgencyBoardAttachment | Error]:
    """Attach a file to a card.

     ⚖️ 25 MB per file and 2 GB per organisation, owner-ruled 2026-09-03. The organisation quota is
    counted across every board it owns, because a per-board cap is escaped by making another board.

    ⛔⛔ A stored file is `pending` and **not downloadable by anybody, including the agency's own staff**,
    until a malware scan has passed it. A client's upload is the best phishing route into an agency
    there is, and the person opening it has production access to that client's sites. `pending`,
    `infected` and `error` all refuse — an unscannable file is not a clean file.

    Accepted types are PNG, JPEG, GIF, WebP, PDF, plain text and CSV, each validated by its magic bytes
    rather than by the declared content type. No archives (a way to smuggle every format not on the
    list), no Office documents (macros), no SVG (a script container browsers execute).

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyBoardCardAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAttachment | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        card_id=card_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyBoardCardAttachmentBody,
) -> AgencyBoardAttachment | Error | None:
    """Attach a file to a card.

     ⚖️ 25 MB per file and 2 GB per organisation, owner-ruled 2026-09-03. The organisation quota is
    counted across every board it owns, because a per-board cap is escaped by making another board.

    ⛔⛔ A stored file is `pending` and **not downloadable by anybody, including the agency's own staff**,
    until a malware scan has passed it. A client's upload is the best phishing route into an agency
    there is, and the person opening it has production access to that client's sites. `pending`,
    `infected` and `error` all refuse — an unscannable file is not a clean file.

    Accepted types are PNG, JPEG, GIF, WebP, PDF, plain text and CSV, each validated by its magic bytes
    rather than by the declared content type. No archives (a way to smuggle every format not on the
    list), no Office documents (macros), no SVG (a script container browsers execute).

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyBoardCardAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAttachment | Error
    """

    return sync_detailed(
        board_id=board_id,
        card_id=card_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyBoardCardAttachmentBody,
) -> Response[AgencyBoardAttachment | Error]:
    """Attach a file to a card.

     ⚖️ 25 MB per file and 2 GB per organisation, owner-ruled 2026-09-03. The organisation quota is
    counted across every board it owns, because a per-board cap is escaped by making another board.

    ⛔⛔ A stored file is `pending` and **not downloadable by anybody, including the agency's own staff**,
    until a malware scan has passed it. A client's upload is the best phishing route into an agency
    there is, and the person opening it has production access to that client's sites. `pending`,
    `infected` and `error` all refuse — an unscannable file is not a clean file.

    Accepted types are PNG, JPEG, GIF, WebP, PDF, plain text and CSV, each validated by its magic bytes
    rather than by the declared content type. No archives (a way to smuggle every format not on the
    list), no Office documents (macros), no SVG (a script container browsers execute).

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyBoardCardAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardAttachment | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        card_id=card_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    card_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyBoardCardAttachmentBody,
) -> AgencyBoardAttachment | Error | None:
    """Attach a file to a card.

     ⚖️ 25 MB per file and 2 GB per organisation, owner-ruled 2026-09-03. The organisation quota is
    counted across every board it owns, because a per-board cap is escaped by making another board.

    ⛔⛔ A stored file is `pending` and **not downloadable by anybody, including the agency's own staff**,
    until a malware scan has passed it. A client's upload is the best phishing route into an agency
    there is, and the person opening it has production access to that client's sites. `pending`,
    `infected` and `error` all refuse — an unscannable file is not a clean file.

    Accepted types are PNG, JPEG, GIF, WebP, PDF, plain text and CSV, each validated by its magic bytes
    rather than by the declared content type. No archives (a way to smuggle every format not on the
    list), no Office documents (macros), no SVG (a script container browsers execute).

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        card_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyBoardCardAttachmentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardAttachment | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            card_id=card_id,
            client=client,
            body=body,
        )
    ).parsed
