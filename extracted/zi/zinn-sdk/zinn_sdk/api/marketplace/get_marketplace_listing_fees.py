from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing_fees import MarketplaceListingFees
from ...types import Response


def _get_kwargs(
    listing_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/listings/{listing_id}/fees".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListingFees | None:
    if response.status_code == 200:
        response_200 = MarketplaceListingFees.from_dict(response.json())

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
) -> Response[Error | MarketplaceListingFees]:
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
) -> Response[Error | MarketplaceListingFees]:
    """Our fee on each saved package of a listing, before it is listed.

     Q4. The success fee and what the seller receives on each saved package, priced by the same server
    function the sale uses: a tiered schedule (whole-deal or marginal) when one is in force for this
    seller and listing type, otherwise the flat commission rate. The seller never picks their own fee. A
    package with no rate in force comes back with priced false rather than a number nobody entered.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingFees]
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
) -> Error | MarketplaceListingFees | None:
    """Our fee on each saved package of a listing, before it is listed.

     Q4. The success fee and what the seller receives on each saved package, priced by the same server
    function the sale uses: a tiered schedule (whole-deal or marginal) when one is in force for this
    seller and listing type, otherwise the flat commission rate. The seller never picks their own fee. A
    package with no rate in force comes back with priced false rather than a number nobody entered.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingFees
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MarketplaceListingFees]:
    """Our fee on each saved package of a listing, before it is listed.

     Q4. The success fee and what the seller receives on each saved package, priced by the same server
    function the sale uses: a tiered schedule (whole-deal or marginal) when one is in force for this
    seller and listing type, otherwise the flat commission rate. The seller never picks their own fee. A
    package with no rate in force comes back with priced false rather than a number nobody entered.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListingFees]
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
) -> Error | MarketplaceListingFees | None:
    """Our fee on each saved package of a listing, before it is listed.

     Q4. The success fee and what the seller receives on each saved package, priced by the same server
    function the sale uses: a tiered schedule (whole-deal or marginal) when one is in force for this
    seller and listing type, otherwise the flat commission rate. The seller never picks their own fee. A
    package with no rate in force comes back with priced false rather than a number nobody entered.

    Args:
        listing_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListingFees
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
        )
    ).parsed
