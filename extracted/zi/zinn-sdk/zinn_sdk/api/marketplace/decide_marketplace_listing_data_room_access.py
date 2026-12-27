from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_marketplace_listing_data_room_access_body import DecideMarketplaceListingDataRoomAccessBody
from ...models.decide_marketplace_listing_data_room_access_response_200 import (
    DecideMarketplaceListingDataRoomAccessResponse200,
)
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
    access_id: UUID,
    *,
    body: DecideMarketplaceListingDataRoomAccessBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/marketplace/listings/{listing_id}/data-room/access/{access_id}".format(
            listing_id=quote(str(listing_id), safe=""),
            access_id=quote(str(access_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DecideMarketplaceListingDataRoomAccessResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DecideMarketplaceListingDataRoomAccessResponse200.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DecideMarketplaceListingDataRoomAccessResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    listing_id: UUID,
    access_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMarketplaceListingDataRoomAccessBody,
) -> Response[DecideMarketplaceListingDataRoomAccessResponse200 | Error]:
    """Approve, decline or revoke a buyer's data-room access (seller).

     Requires `marketplace.sell` in the seller's organisation. approve from requested/declined, decline
    from requested, revoke from approved (409 `decisionNotAllowed` otherwise). Audited as
    `marketplace.data_room.access_decided`.

    Args:
        listing_id (UUID):
        access_id (UUID):
        body (DecideMarketplaceListingDataRoomAccessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DecideMarketplaceListingDataRoomAccessResponse200 | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        access_id=access_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    access_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMarketplaceListingDataRoomAccessBody,
) -> DecideMarketplaceListingDataRoomAccessResponse200 | Error | None:
    """Approve, decline or revoke a buyer's data-room access (seller).

     Requires `marketplace.sell` in the seller's organisation. approve from requested/declined, decline
    from requested, revoke from approved (409 `decisionNotAllowed` otherwise). Audited as
    `marketplace.data_room.access_decided`.

    Args:
        listing_id (UUID):
        access_id (UUID):
        body (DecideMarketplaceListingDataRoomAccessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DecideMarketplaceListingDataRoomAccessResponse200 | Error
    """

    return sync_detailed(
        listing_id=listing_id,
        access_id=access_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    access_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMarketplaceListingDataRoomAccessBody,
) -> Response[DecideMarketplaceListingDataRoomAccessResponse200 | Error]:
    """Approve, decline or revoke a buyer's data-room access (seller).

     Requires `marketplace.sell` in the seller's organisation. approve from requested/declined, decline
    from requested, revoke from approved (409 `decisionNotAllowed` otherwise). Audited as
    `marketplace.data_room.access_decided`.

    Args:
        listing_id (UUID):
        access_id (UUID):
        body (DecideMarketplaceListingDataRoomAccessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DecideMarketplaceListingDataRoomAccessResponse200 | Error]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        access_id=access_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    access_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecideMarketplaceListingDataRoomAccessBody,
) -> DecideMarketplaceListingDataRoomAccessResponse200 | Error | None:
    """Approve, decline or revoke a buyer's data-room access (seller).

     Requires `marketplace.sell` in the seller's organisation. approve from requested/declined, decline
    from requested, revoke from approved (409 `decisionNotAllowed` otherwise). Audited as
    `marketplace.data_room.access_decided`.

    Args:
        listing_id (UUID):
        access_id (UUID):
        body (DecideMarketplaceListingDataRoomAccessBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DecideMarketplaceListingDataRoomAccessResponse200 | Error
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            access_id=access_id,
            client=client,
            body=body,
        )
    ).parsed
