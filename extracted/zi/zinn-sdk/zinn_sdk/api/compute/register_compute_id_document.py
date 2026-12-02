from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_id_document_upload import ComputeIdDocumentUpload
from ...models.compute_id_document_upload_request import ComputeIdDocumentUploadRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ComputeIdDocumentUploadRequest,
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
        "url": "/v1/compute/eligibility/document",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeIdDocumentUpload | Error | None:
    if response.status_code == 201:
        response_201 = ComputeIdDocumentUpload.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[ComputeIdDocumentUpload | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeIdDocumentUploadRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeIdDocumentUpload | Error]:
    """Get a presigned upload slot for the ID-check document.

     The bytes go straight from the browser to the private identity-document bucket and never through the
    engine: `PUT` the file to `upload.url` with `upload.headers` before `upload.expires_at`, then submit
    the check. ⛔ Refused `422` unless an ID check is required and not already under review — an identity
    document nobody asked for is one we would be holding without a purpose. JPEG, PNG or PDF, up to 10
    MB. `503` when document storage is not configured (nothing is stored). Requires
    `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeIdDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeIdDocumentUpload | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeIdDocumentUploadRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeIdDocumentUpload | Error | None:
    """Get a presigned upload slot for the ID-check document.

     The bytes go straight from the browser to the private identity-document bucket and never through the
    engine: `PUT` the file to `upload.url` with `upload.headers` before `upload.expires_at`, then submit
    the check. ⛔ Refused `422` unless an ID check is required and not already under review — an identity
    document nobody asked for is one we would be holding without a purpose. JPEG, PNG or PDF, up to 10
    MB. `503` when document storage is not configured (nothing is stored). Requires
    `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeIdDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeIdDocumentUpload | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeIdDocumentUploadRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[ComputeIdDocumentUpload | Error]:
    """Get a presigned upload slot for the ID-check document.

     The bytes go straight from the browser to the private identity-document bucket and never through the
    engine: `PUT` the file to `upload.url` with `upload.headers` before `upload.expires_at`, then submit
    the check. ⛔ Refused `422` unless an ID check is required and not already under review — an identity
    document nobody asked for is one we would be holding without a purpose. JPEG, PNG or PDF, up to 10
    MB. `503` when document storage is not configured (nothing is stored). Requires
    `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeIdDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeIdDocumentUpload | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ComputeIdDocumentUploadRequest,
    org_id: UUID | Unset = UNSET,
) -> ComputeIdDocumentUpload | Error | None:
    """Get a presigned upload slot for the ID-check document.

     The bytes go straight from the browser to the private identity-document bucket and never through the
    engine: `PUT` the file to `upload.url` with `upload.headers` before `upload.expires_at`, then submit
    the check. ⛔ Refused `422` unless an ID check is required and not already under review — an identity
    document nobody asked for is one we would be holding without a purpose. JPEG, PNG or PDF, up to 10
    MB. `503` when document storage is not configured (nothing is stored). Requires
    `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeIdDocumentUploadRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeIdDocumentUpload | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
