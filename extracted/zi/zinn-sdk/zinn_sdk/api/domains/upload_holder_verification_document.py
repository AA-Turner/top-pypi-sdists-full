from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.holder_verification import HolderVerification
from ...models.upload_holder_verification_document_body import UploadHolderVerificationDocumentBody
from ...types import Response


def _get_kwargs(
    case_id: UUID,
    *,
    body: UploadHolderVerificationDocumentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/domains/holder-verifications/{case_id}/documents".format(
            case_id=quote(str(case_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HolderVerification | None:
    if response.status_code == 201:
        response_201 = HolderVerification.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    *,
    client: AuthenticatedClient | Client,
    body: UploadHolderVerificationDocumentBody,
) -> Response[Error | HolderVerification]:
    """Upload one holder document (PDF, JPEG or PNG, 10 MB at most).

     The file is checked against its declared type by its first bytes, scanned for malware, encrypted
    (AES-256-GCM) and stored privately. It is read only by our verification team and, after their
    approval, by the registry through a signed link that expires after 7 days. Documents are deleted 30
    days after the verification closes. `kind` must be one the case asks for (`required_documents`).
    Allowed while the case is `awaiting_documents` or `changes_requested`. Requires
    `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadHolderVerificationDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerification]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadHolderVerificationDocumentBody,
) -> Error | HolderVerification | None:
    """Upload one holder document (PDF, JPEG or PNG, 10 MB at most).

     The file is checked against its declared type by its first bytes, scanned for malware, encrypted
    (AES-256-GCM) and stored privately. It is read only by our verification team and, after their
    approval, by the registry through a signed link that expires after 7 days. Documents are deleted 30
    days after the verification closes. `kind` must be one the case asks for (`required_documents`).
    Allowed while the case is `awaiting_documents` or `changes_requested`. Requires
    `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadHolderVerificationDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerification
    """

    return sync_detailed(
        case_id=case_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadHolderVerificationDocumentBody,
) -> Response[Error | HolderVerification]:
    """Upload one holder document (PDF, JPEG or PNG, 10 MB at most).

     The file is checked against its declared type by its first bytes, scanned for malware, encrypted
    (AES-256-GCM) and stored privately. It is read only by our verification team and, after their
    approval, by the registry through a signed link that expires after 7 days. Documents are deleted 30
    days after the verification closes. `kind` must be one the case asks for (`required_documents`).
    Allowed while the case is `awaiting_documents` or `changes_requested`. Requires
    `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadHolderVerificationDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HolderVerification]
    """

    kwargs = _get_kwargs(
        case_id=case_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    case_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadHolderVerificationDocumentBody,
) -> Error | HolderVerification | None:
    """Upload one holder document (PDF, JPEG or PNG, 10 MB at most).

     The file is checked against its declared type by its first bytes, scanned for malware, encrypted
    (AES-256-GCM) and stored privately. It is read only by our verification team and, after their
    approval, by the registry through a signed link that expires after 7 days. Documents are deleted 30
    days after the verification closes. `kind` must be one the case asks for (`required_documents`).
    Allowed while the case is `awaiting_documents` or `changes_requested`. Requires
    `billing.payment.manage`.

    Args:
        case_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadHolderVerificationDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HolderVerification
    """

    return (
        await asyncio_detailed(
            case_id=case_id,
            client=client,
            body=body,
        )
    ).parsed
