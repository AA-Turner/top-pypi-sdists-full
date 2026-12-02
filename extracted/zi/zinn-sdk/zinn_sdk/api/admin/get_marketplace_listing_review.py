from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_review import MarketplaceListingReview
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/marketplace/listings/{listing_id}/review".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingReview | None:
    if response.status_code == 200:
        response_200 = MarketplaceListingReview.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceListingReview]:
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
) -> Response[Error | MarketplaceListingReview]:
    """One submitted listing, rendered and raw, side by side (staff).

     docs/78 §5: *"side-by-side: the rendered listing exactly as a buyer would see it, and the raw field
    values."* Both come from one payload and one schema read — two endpoints assembled independently
    would be free to agree when the real page does not.

    ⛔ `rendered` is produced by the SAME serializer the public page uses, so a reviewer is looking at
    the storefront's output rather than an admin imitation of it.

    ⛔⛔ `reveal` carries the REAL identifying value — docs/10 §0a puts the domain first among the things
    a content policy applies to, and a moderator approving `site****.com` is approving nothing. Staff-
    gated, and every open is audit-logged. The `rendered` payload beside it still carries the mask.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingReview]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceListingReview | None:
    """One submitted listing, rendered and raw, side by side (staff).

     docs/78 §5: *"side-by-side: the rendered listing exactly as a buyer would see it, and the raw field
    values."* Both come from one payload and one schema read — two endpoints assembled independently
    would be free to agree when the real page does not.

    ⛔ `rendered` is produced by the SAME serializer the public page uses, so a reviewer is looking at
    the storefront's output rather than an admin imitation of it.

    ⛔⛔ `reveal` carries the REAL identifying value — docs/10 §0a puts the domain first among the things
    a content policy applies to, and a moderator approving `site****.com` is approving nothing. Staff-
    gated, and every open is audit-logged. The `rendered` payload beside it still carries the mask.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingReview
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceListingReview]:
    """One submitted listing, rendered and raw, side by side (staff).

     docs/78 §5: *"side-by-side: the rendered listing exactly as a buyer would see it, and the raw field
    values."* Both come from one payload and one schema read — two endpoints assembled independently
    would be free to agree when the real page does not.

    ⛔ `rendered` is produced by the SAME serializer the public page uses, so a reviewer is looking at
    the storefront's output rather than an admin imitation of it.

    ⛔⛔ `reveal` carries the REAL identifying value — docs/10 §0a puts the domain first among the things
    a content policy applies to, and a moderator approving `site****.com` is approving nothing. Staff-
    gated, and every open is audit-logged. The `rendered` payload beside it still carries the mask.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingReview]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MarketplaceListingReview | None:
    """One submitted listing, rendered and raw, side by side (staff).

     docs/78 §5: *"side-by-side: the rendered listing exactly as a buyer would see it, and the raw field
    values."* Both come from one payload and one schema read — two endpoints assembled independently
    would be free to agree when the real page does not.

    ⛔ `rendered` is produced by the SAME serializer the public page uses, so a reviewer is looking at
    the storefront's output rather than an admin imitation of it.

    ⛔⛔ `reveal` carries the REAL identifying value — docs/10 §0a puts the domain first among the things
    a content policy applies to, and a moderator approving `site****.com` is approving nothing. Staff-
    gated, and every open is audit-logged. The `rendered` payload beside it still carries the mask.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingReview
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
