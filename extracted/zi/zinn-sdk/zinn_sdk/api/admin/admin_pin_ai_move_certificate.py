from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_pin_ai_move_certificate_body import AdminPinAiMoveCertificateBody
from ...models.ai_move_staff import AiMoveStaff
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    move_id: UUID,
    *,
    body: AdminPinAiMoveCertificateBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai-moves/{move_id}/certificate-pin".format(
            move_id=quote(str(move_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AiMoveStaff | Error | None:
    if response.status_code == 200:
        response_200 = AiMoveStaff.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AiMoveStaff | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPinAiMoveCertificateBody,
) -> Response[AiMoveStaff | Error]:
    """Trust one source panel certificate for one AI Move, after the customer confirmed it (staff).

     A source panel whose certificate we cannot verify (`source_certificate_untrusted`) is offered to the
    customer on the ticket with its SHA-256 fingerprint; a customer reply carrying that exact
    fingerprint confirms it (`tls_offer.confirmed_at`). Only then may staff pin it here: the panel is
    read again and must still present that certificate. The pin is the connection's only trust anchor,
    scoped to this move and host, audited (`admin.ai_move.pin_certificate`) and removed when the move
    ends. Self-signed certificates are never trusted in general (coordinator ruling 2026-10-22).
    Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):
        body (AdminPinAiMoveCertificateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPinAiMoveCertificateBody,
) -> AiMoveStaff | Error | None:
    """Trust one source panel certificate for one AI Move, after the customer confirmed it (staff).

     A source panel whose certificate we cannot verify (`source_certificate_untrusted`) is offered to the
    customer on the ticket with its SHA-256 fingerprint; a customer reply carrying that exact
    fingerprint confirms it (`tls_offer.confirmed_at`). Only then may staff pin it here: the panel is
    read again and must still present that certificate. The pin is the connection's only trust anchor,
    scoped to this move and host, audited (`admin.ai_move.pin_certificate`) and removed when the move
    ends. Self-signed certificates are never trusted in general (coordinator ruling 2026-10-22).
    Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):
        body (AdminPinAiMoveCertificateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
    """

    return sync_detailed(
        move_id=move_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPinAiMoveCertificateBody,
) -> Response[AiMoveStaff | Error]:
    """Trust one source panel certificate for one AI Move, after the customer confirmed it (staff).

     A source panel whose certificate we cannot verify (`source_certificate_untrusted`) is offered to the
    customer on the ticket with its SHA-256 fingerprint; a customer reply carrying that exact
    fingerprint confirms it (`tls_offer.confirmed_at`). Only then may staff pin it here: the panel is
    read again and must still present that certificate. The pin is the connection's only trust anchor,
    scoped to this move and host, audited (`admin.ai_move.pin_certificate`) and removed when the move
    ends. Self-signed certificates are never trusted in general (coordinator ruling 2026-10-22).
    Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):
        body (AdminPinAiMoveCertificateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AiMoveStaff | Error]
    """

    kwargs = _get_kwargs(
        move_id=move_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    move_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPinAiMoveCertificateBody,
) -> AiMoveStaff | Error | None:
    """Trust one source panel certificate for one AI Move, after the customer confirmed it (staff).

     A source panel whose certificate we cannot verify (`source_certificate_untrusted`) is offered to the
    customer on the ticket with its SHA-256 fingerprint; a customer reply carrying that exact
    fingerprint confirms it (`tls_offer.confirmed_at`). Only then may staff pin it here: the panel is
    read again and must still present that certificate. The pin is the connection's only trust anchor,
    scoped to this move and host, audited (`admin.ai_move.pin_certificate`) and removed when the move
    ends. Self-signed certificates are never trusted in general (coordinator ruling 2026-10-22).
    Requires staff `extras.fulfil`.

    Args:
        move_id (UUID):
        body (AdminPinAiMoveCertificateBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AiMoveStaff | Error
    """

    return (
        await asyncio_detailed(
            move_id=move_id,
            client=client,
            body=body,
        )
    ).parsed
