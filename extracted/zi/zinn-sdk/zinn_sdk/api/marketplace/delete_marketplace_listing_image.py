from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    image_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/marketplace/listings/{listing_id}/images/{image_id}".format(
            listing_id=quote(str(listing_id), safe=""),
            image_id=quote(str(image_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Remove an image, and its stored object.

     Requires `marketplace.sell` in the seller's organisation. The object is deleted too — an orphan is a
    bill that never stops and, for an image a seller removed precisely because they did not want it
    public, a URL that still works. Deleting the cover promotes the next image rather than leaving the
    listing coverless.

    Args:
        listing_id (UUID):
        image_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        image_id=image_id,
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
) -> Any | Error | None:
    """Remove an image, and its stored object.

     Requires `marketplace.sell` in the seller's organisation. The object is deleted too — an orphan is a
    bill that never stops and, for an image a seller removed precisely because they did not want it
    public, a URL that still works. Deleting the cover promotes the next image rather than leaving the
    listing coverless.

    Args:
        listing_id (UUID):
        image_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        listing_id=listing_id,
        image_id=image_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove an image, and its stored object.

     Requires `marketplace.sell` in the seller's organisation. The object is deleted too — an orphan is a
    bill that never stops and, for an image a seller removed precisely because they did not want it
    public, a URL that still works. Deleting the cover promotes the next image rather than leaving the
    listing coverless.

    Args:
        listing_id (UUID):
        image_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        image_id=image_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    image_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove an image, and its stored object.

     Requires `marketplace.sell` in the seller's organisation. The object is deleted too — an orphan is a
    bill that never stops and, for an image a seller removed precisely because they did not want it
    public, a URL that still works. Deleting the cover promotes the next image rather than leaving the
    listing coverless.

    Args:
        listing_id (UUID):
        image_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            image_id=image_id,
            client=client,
        )
    ).parsed
