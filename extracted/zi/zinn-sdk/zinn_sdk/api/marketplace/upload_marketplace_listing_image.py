from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_image import MarketplaceImage
from ...models.upload_marketplace_listing_image_body import UploadMarketplaceListingImageBody
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    *,
    body: UploadMarketplaceListingImageBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/images".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceImage | None:
    if response.status_code == 201:
        response_201 = MarketplaceImage.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceImage]:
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
    body: UploadMarketplaceListingImageBody,
) -> Response[Error | MarketplaceImage]:
    """Upload one image to a listing.

     Requires `marketplace.sell` in the seller's organisation. The bytes are decoded to decide the format
    — the declared `Content-Type` and the filename are both caller-chosen — checked against the listing
    type's policy, stripped of EXIF and re-encoded with orientation applied, and only then stored. A
    rejected upload leaves nothing behind: no object, no row.

    ⛔⛔ **EXIF is removed before storage, not on the way out.** A phone photo of a house for sale carries
    the GPS coordinates of the house.

    ⛔ **An image is content**, so adding one to a live third-party listing takes it off sale and back
    into the review queue.

    A 422 carries `code` and `params` in `details` — `TOO_SMALL` with the actual and required
    dimensions, for example — so the surface renders the sentence in the seller's own language rather
    than the engine hardcoding English.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceImage]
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
    body: UploadMarketplaceListingImageBody,
) -> Error | MarketplaceImage | None:
    """Upload one image to a listing.

     Requires `marketplace.sell` in the seller's organisation. The bytes are decoded to decide the format
    — the declared `Content-Type` and the filename are both caller-chosen — checked against the listing
    type's policy, stripped of EXIF and re-encoded with orientation applied, and only then stored. A
    rejected upload leaves nothing behind: no object, no row.

    ⛔⛔ **EXIF is removed before storage, not on the way out.** A phone photo of a house for sale carries
    the GPS coordinates of the house.

    ⛔ **An image is content**, so adding one to a live third-party listing takes it off sale and back
    into the review queue.

    A 422 carries `code` and `params` in `details` — `TOO_SMALL` with the actual and required
    dimensions, for example — so the surface renders the sentence in the seller's own language rather
    than the engine hardcoding English.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceImage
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
    body: UploadMarketplaceListingImageBody,
) -> Response[Error | MarketplaceImage]:
    """Upload one image to a listing.

     Requires `marketplace.sell` in the seller's organisation. The bytes are decoded to decide the format
    — the declared `Content-Type` and the filename are both caller-chosen — checked against the listing
    type's policy, stripped of EXIF and re-encoded with orientation applied, and only then stored. A
    rejected upload leaves nothing behind: no object, no row.

    ⛔⛔ **EXIF is removed before storage, not on the way out.** A phone photo of a house for sale carries
    the GPS coordinates of the house.

    ⛔ **An image is content**, so adding one to a live third-party listing takes it off sale and back
    into the review queue.

    A 422 carries `code` and `params` in `details` — `TOO_SMALL` with the actual and required
    dimensions, for example — so the surface renders the sentence in the seller's own language rather
    than the engine hardcoding English.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceImage]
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
    body: UploadMarketplaceListingImageBody,
) -> Error | MarketplaceImage | None:
    """Upload one image to a listing.

     Requires `marketplace.sell` in the seller's organisation. The bytes are decoded to decide the format
    — the declared `Content-Type` and the filename are both caller-chosen — checked against the listing
    type's policy, stripped of EXIF and re-encoded with orientation applied, and only then stored. A
    rejected upload leaves nothing behind: no object, no row.

    ⛔⛔ **EXIF is removed before storage, not on the way out.** A phone photo of a house for sale carries
    the GPS coordinates of the house.

    ⛔ **An image is content**, so adding one to a live third-party listing takes it off sale and back
    into the review queue.

    A 422 carries `code` and `params` in `details` — `TOO_SMALL` with the actual and required
    dimensions, for example — so the surface renders the sentence in the seller's own language rather
    than the engine hardcoding English.

    Args:
        listing_id (UUID):
        body (UploadMarketplaceListingImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceImage
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
