from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_verification import AdminVerification
from ...models.admin_verification_document_request import AdminVerificationDocumentRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    verification_id: UUID,
    *,
    body: AdminVerificationDocumentRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/marketplace/verifications/{verification_id}/requests".format(
            verification_id=quote(str(verification_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminVerification | Error | None:
    if response.status_code == 201:
        response_201 = AdminVerification.from_dict(response.json())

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
) -> Response[AdminVerification | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationDocumentRequest,
) -> Response[AdminVerification | Error]:
    """Ask a seller for a fresh document, at any time.

     docs/82 §7a. Separate from expiry-driven refresh: this exists for when something looks wrong. It
    carries a reason and a due date the seller sees, moves the file back to `documents_requested`, and —
    at the reviewer's choice — **holds payouts** until it is satisfied.

    ⛔ `holds_payouts` defaults to false and is set explicitly. Defaulting it true would make every
    routine "send a clearer scan" a payment stoppage; having no way to set it would make the control
    useless the one time it matters.

    Args:
        verification_id (UUID):
        body (AdminVerificationDocumentRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationDocumentRequest,
) -> AdminVerification | Error | None:
    """Ask a seller for a fresh document, at any time.

     docs/82 §7a. Separate from expiry-driven refresh: this exists for when something looks wrong. It
    carries a reason and a due date the seller sees, moves the file back to `documents_requested`, and —
    at the reviewer's choice — **holds payouts** until it is satisfied.

    ⛔ `holds_payouts` defaults to false and is set explicitly. Defaulting it true would make every
    routine "send a clearer scan" a payment stoppage; having no way to set it would make the control
    useless the one time it matters.

    Args:
        verification_id (UUID):
        body (AdminVerificationDocumentRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return sync_detailed(
        verification_id=verification_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationDocumentRequest,
) -> Response[AdminVerification | Error]:
    """Ask a seller for a fresh document, at any time.

     docs/82 §7a. Separate from expiry-driven refresh: this exists for when something looks wrong. It
    carries a reason and a due date the seller sees, moves the file back to `documents_requested`, and —
    at the reviewer's choice — **holds payouts** until it is satisfied.

    ⛔ `holds_payouts` defaults to false and is set explicitly. Defaulting it true would make every
    routine "send a clearer scan" a payment stoppage; having no way to set it would make the control
    useless the one time it matters.

    Args:
        verification_id (UUID):
        body (AdminVerificationDocumentRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminVerification | Error]
    """

    kwargs = _get_kwargs(
        verification_id=verification_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    verification_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminVerificationDocumentRequest,
) -> AdminVerification | Error | None:
    """Ask a seller for a fresh document, at any time.

     docs/82 §7a. Separate from expiry-driven refresh: this exists for when something looks wrong. It
    carries a reason and a due date the seller sees, moves the file back to `documents_requested`, and —
    at the reviewer's choice — **holds payouts** until it is satisfied.

    ⛔ `holds_payouts` defaults to false and is set explicitly. Defaulting it true would make every
    routine "send a clearer scan" a payment stoppage; having no way to set it would make the control
    useless the one time it matters.

    Args:
        verification_id (UUID):
        body (AdminVerificationDocumentRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminVerification | Error
    """

    return (
        await asyncio_detailed(
            verification_id=verification_id,
            client=client,
            body=body,
        )
    ).parsed
