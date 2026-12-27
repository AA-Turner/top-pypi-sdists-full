from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.upload_marketplace_listing_data_room_document_body import UploadMarketplaceListingDataRoomDocumentBody
from ...models.upload_marketplace_listing_data_room_document_response_201 import (
    UploadMarketplaceListingDataRoomDocumentResponse201,
)
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: UploadMarketplaceListingDataRoomDocumentBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/data-room/documents".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UploadMarketplaceListingDataRoomDocumentResponse201 | None:
    if response.status_code == 201:
        response_201 = UploadMarketplaceListingDataRoomDocumentResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UploadMarketplaceListingDataRoomDocumentResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingDataRoomDocumentBody,
) -> Response[Error | UploadMarketplaceListingDataRoomDocumentResponse201]:
    """Add a document to your listing's data room (seller).

     Requires `marketplace.sell` in the seller's organisation. multipart/form-data with `file` (PDF, PNG,
    JPEG or CSV, at most 25 MB, checked against its bytes) and `title`. Scanned for malware BEFORE it is
    stored — anything but clean is refused. Needs the listing's NDA policy on (409 `ndaPolicyRequired`).
    Waits for staff review before any buyer sees it. 503 `storageUnavailable` when the private bucket is
    not configured — nothing is stored. Audited as `marketplace.data_room.document_uploaded`.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingDataRoomDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadMarketplaceListingDataRoomDocumentResponse201]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingDataRoomDocumentBody,
) -> Error | UploadMarketplaceListingDataRoomDocumentResponse201 | None:
    """Add a document to your listing's data room (seller).

     Requires `marketplace.sell` in the seller's organisation. multipart/form-data with `file` (PDF, PNG,
    JPEG or CSV, at most 25 MB, checked against its bytes) and `title`. Scanned for malware BEFORE it is
    stored — anything but clean is refused. Needs the listing's NDA policy on (409 `ndaPolicyRequired`).
    Waits for staff review before any buyer sees it. 503 `storageUnavailable` when the private bucket is
    not configured — nothing is stored. Audited as `marketplace.data_room.document_uploaded`.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingDataRoomDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadMarketplaceListingDataRoomDocumentResponse201
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingDataRoomDocumentBody,
) -> Response[Error | UploadMarketplaceListingDataRoomDocumentResponse201]:
    """Add a document to your listing's data room (seller).

     Requires `marketplace.sell` in the seller's organisation. multipart/form-data with `file` (PDF, PNG,
    JPEG or CSV, at most 25 MB, checked against its bytes) and `title`. Scanned for malware BEFORE it is
    stored — anything but clean is refused. Needs the listing's NDA policy on (409 `ndaPolicyRequired`).
    Waits for staff review before any buyer sees it. 503 `storageUnavailable` when the private bucket is
    not configured — nothing is stored. Audited as `marketplace.data_room.document_uploaded`.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingDataRoomDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UploadMarketplaceListingDataRoomDocumentResponse201]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: UploadMarketplaceListingDataRoomDocumentBody,
) -> Error | UploadMarketplaceListingDataRoomDocumentResponse201 | None:
    """Add a document to your listing's data room (seller).

     Requires `marketplace.sell` in the seller's organisation. multipart/form-data with `file` (PDF, PNG,
    JPEG or CSV, at most 25 MB, checked against its bytes) and `title`. Scanned for malware BEFORE it is
    stored — anything but clean is refused. Needs the listing's NDA policy on (409 `ndaPolicyRequired`).
    Waits for staff review before any buyer sees it. 503 `storageUnavailable` when the private bucket is
    not configured — nothing is stored. Audited as `marketplace.data_room.document_uploaded`.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingDataRoomDocumentBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UploadMarketplaceListingDataRoomDocumentResponse201
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
