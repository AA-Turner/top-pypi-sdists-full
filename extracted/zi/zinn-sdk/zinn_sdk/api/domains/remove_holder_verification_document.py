from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.holder_verification import HolderVerification
from ...types import Response


def _get_kwargs(
    case_id: UUID,
    document_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/domains/holder-verifications/{case_id}/documents/{document_id}".format(
            case_id=quote(str(case_id), safe=""),
            document_id=quote(str(document_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerification | None:
    if response.status_code == 200:
        response_200 = HolderVerification.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HolderVerification]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    case_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | HolderVerification]:
    """Take back a document before submitting.

     The encrypted copy is destroyed immediately. Allowed while the case is `awaiting_documents` or
    `changes_requested`. Requires `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        document_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerification]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        document_id=document_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | HolderVerification | None:
    """Take back a document before submitting.

     The encrypted copy is destroyed immediately. Allowed while the case is `awaiting_documents` or
    `changes_requested`. Requires `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        document_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerification
    """

    return sync_detailed(
        case_id=case_id,
        document_id=document_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | HolderVerification]:
    """Take back a document before submitting.

     The encrypted copy is destroyed immediately. Allowed while the case is `awaiting_documents` or
    `changes_requested`. Requires `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        document_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerification]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        document_id=document_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    document_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | HolderVerification | None:
    """Take back a document before submitting.

     The encrypted copy is destroyed immediately. Allowed while the case is `awaiting_documents` or
    `changes_requested`. Requires `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        document_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerification
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            document_id=document_id,
            client=client,
        )
    ).parsed
