from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_image import MarketplaceImage
from ...models.marketplace_image_update import MarketplaceImageUpdate
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    image_id: UUID,
    *,
    body: MarketplaceImageUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/marketplace/listings/{listing_id}/images/{image_id}".format(
            listing_id=quote(str(listing_id), safe=""),
            image_id=quote(str(image_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceImage | None:
    if response.status_code == 200:
        response_200 = MarketplaceImage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceImageUpdate,
) -> Response[Error | MarketplaceImage]:
    """Set the alt text, the gallery position, or make this the cover.

     Requires `marketplace.sell` in the seller's organisation. Promoting a cover demotes the incumbent in
    the same write — there is a partial unique constraint allowing exactly one cover per listing, so
    doing it in two steps would fail.

    Args:
        listing_id (UUID):
        image_id (UUID):
        body (MarketplaceImageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceImage]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        image_id=image_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceImageUpdate,
) -> Error | MarketplaceImage | None:
    """Set the alt text, the gallery position, or make this the cover.

     Requires `marketplace.sell` in the seller's organisation. Promoting a cover demotes the incumbent in
    the same write — there is a partial unique constraint allowing exactly one cover per listing, so
    doing it in two steps would fail.

    Args:
        listing_id (UUID):
        image_id (UUID):
        body (MarketplaceImageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceImage
    """

    return sync_detailed(
        listing_id=listing_id,
        image_id=image_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceImageUpdate,
) -> Response[Error | MarketplaceImage]:
    """Set the alt text, the gallery position, or make this the cover.

     Requires `marketplace.sell` in the seller's organisation. Promoting a cover demotes the incumbent in
    the same write — there is a partial unique constraint allowing exactly one cover per listing, so
    doing it in two steps would fail.

    Args:
        listing_id (UUID):
        image_id (UUID):
        body (MarketplaceImageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceImage]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        image_id=image_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceImageUpdate,
) -> Error | MarketplaceImage | None:
    """Set the alt text, the gallery position, or make this the cover.

     Requires `marketplace.sell` in the seller's organisation. Promoting a cover demotes the incumbent in
    the same write — there is a partial unique constraint allowing exactly one cover per listing, so
    doing it in two steps would fail.

    Args:
        listing_id (UUID):
        image_id (UUID):
        body (MarketplaceImageUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceImage
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            image_id=image_id,
            client=client,
            body=body,
        )
    ).parsed
