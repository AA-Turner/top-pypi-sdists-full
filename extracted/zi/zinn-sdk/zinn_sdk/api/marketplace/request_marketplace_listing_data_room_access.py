from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.request_marketplace_listing_data_room_access_body import RequestMarketplaceListingDataRoomAccessBody
from ...models.request_marketplace_listing_data_room_access_response_201 import (
    RequestMarketplaceListingDataRoomAccessResponse201,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    body: RequestMarketplaceListingDataRoomAccessBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings/{listing_id}/data-room/access-request".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RequestMarketplaceListingDataRoomAccessResponse201 | None:
    if response.status_code == 201:
        response_201 = RequestMarketplaceListingDataRoomAccessResponse201.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RequestMarketplaceListingDataRoomAccessResponse201]:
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
    body: RequestMarketplaceListingDataRoomAccessBody | Unset = UNSET,
) -> Response[Error | RequestMarketplaceListingDataRoomAccessResponse201]:
    """Ask the seller to open the data room to your organisation (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the NDA signed first (403
    `ndaRequired`). Asking again after a decline or a revocation puts the request back to the seller.
    Audited as `marketplace.data_room.access_requested`. Nothing is sent: the seller sees the request in
    Marketplace → Sell. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        listing_id (UUID):
        body (RequestMarketplaceListingDataRoomAccessBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RequestMarketplaceListingDataRoomAccessResponse201]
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
    body: RequestMarketplaceListingDataRoomAccessBody | Unset = UNSET,
) -> Error | RequestMarketplaceListingDataRoomAccessResponse201 | None:
    """Ask the seller to open the data room to your organisation (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the NDA signed first (403
    `ndaRequired`). Asking again after a decline or a revocation puts the request back to the seller.
    Audited as `marketplace.data_room.access_requested`. Nothing is sent: the seller sees the request in
    Marketplace → Sell. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        listing_id (UUID):
        body (RequestMarketplaceListingDataRoomAccessBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RequestMarketplaceListingDataRoomAccessResponse201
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
    body: RequestMarketplaceListingDataRoomAccessBody | Unset = UNSET,
) -> Response[Error | RequestMarketplaceListingDataRoomAccessResponse201]:
    """Ask the seller to open the data room to your organisation (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the NDA signed first (403
    `ndaRequired`). Asking again after a decline or a revocation puts the request back to the seller.
    Audited as `marketplace.data_room.access_requested`. Nothing is sent: the seller sees the request in
    Marketplace → Sell. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        listing_id (UUID):
        body (RequestMarketplaceListingDataRoomAccessBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RequestMarketplaceListingDataRoomAccessResponse201]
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
    body: RequestMarketplaceListingDataRoomAccessBody | Unset = UNSET,
) -> Error | RequestMarketplaceListingDataRoomAccessResponse201 | None:
    """Ask the seller to open the data room to your organisation (buyer).

     Requires `billing.payment.manage` in your organisation. Needs the NDA signed first (403
    `ndaRequired`). Asking again after a decline or a revocation puts the request back to the seller.
    Audited as `marketplace.data_room.access_requested`. Nothing is sent: the seller sees the request in
    Marketplace → Sell. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        listing_id (UUID):
        body (RequestMarketplaceListingDataRoomAccessBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RequestMarketplaceListingDataRoomAccessResponse201
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
        )
    ).parsed
