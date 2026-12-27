from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing import MarketplaceListing
from ...models.marketplace_listing_update import MarketplaceListingUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    listing_id: UUID,
    *,
    body: MarketplaceListingUpdate,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/marketplace/listings/{listing_id}".format(
            listing_id=quote(str(listing_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListing | None:
    if response.status_code == 200:
        response_200 = MarketplaceListing.from_dict(response.json())

        return response_200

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
) -> Response[Error | MarketplaceListing]:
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
    body: MarketplaceListingUpdate,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceListing]:
    """Edit a Zinn®, or publish it.

     Requires `marketplace.sell` in the seller's organisation. `publish: true` validates every value
    against the stamped schema version, requires at least one package, recomputes the price cache and
    takes the listing live — in one transaction, because a listing that went live with a stale price
    sorts wrongly on every storefront page and quotes a price nobody agreed to, and nothing raises.

    ⛔ A live Zinn®'s `slug` is permanent: it is the public URL, and changing it breaks every link to it
    and loses the ranking that link earned.

    ⛔ A `domain` value is stored in the reveal table, never in `field_values` — the storefront's read
    path cannot leak what it cannot see.

    Args:
        listing_id (UUID):
        locale (str | Unset):
        body (MarketplaceListingUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingUpdate,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceListing | None:
    """Edit a Zinn®, or publish it.

     Requires `marketplace.sell` in the seller's organisation. `publish: true` validates every value
    against the stamped schema version, requires at least one package, recomputes the price cache and
    takes the listing live — in one transaction, because a listing that went live with a stale price
    sorts wrongly on every storefront page and quotes a price nobody agreed to, and nothing raises.

    ⛔ A live Zinn®'s `slug` is permanent: it is the public URL, and changing it breaks every link to it
    and loses the ranking that link earned.

    ⛔ A `domain` value is stored in the reveal table, never in `field_values` — the storefront's read
    path cannot leak what it cannot see.

    Args:
        listing_id (UUID):
        locale (str | Unset):
        body (MarketplaceListingUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return sync_detailed(
        listing_id=listing_id,
        client=client,
        body=body,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingUpdate,
    locale: str | Unset = UNSET,
) -> Response[Error | MarketplaceListing]:
    """Edit a Zinn®, or publish it.

     Requires `marketplace.sell` in the seller's organisation. `publish: true` validates every value
    against the stamped schema version, requires at least one package, recomputes the price cache and
    takes the listing live — in one transaction, because a listing that went live with a stale price
    sorts wrongly on every storefront page and quotes a price nobody agreed to, and nothing raises.

    ⛔ A live Zinn®'s `slug` is permanent: it is the public URL, and changing it breaks every link to it
    and loses the ranking that link earned.

    ⛔ A `domain` value is stored in the reveal table, never in `field_values` — the storefront's read
    path cannot leak what it cannot see.

    Args:
        listing_id (UUID):
        locale (str | Unset):
        body (MarketplaceListingUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
    """

    kwargs = _get_kwargs(
        listing_id=listing_id,
        body=body,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    listing_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingUpdate,
    locale: str | Unset = UNSET,
) -> Error | MarketplaceListing | None:
    """Edit a Zinn®, or publish it.

     Requires `marketplace.sell` in the seller's organisation. `publish: true` validates every value
    against the stamped schema version, requires at least one package, recomputes the price cache and
    takes the listing live — in one transaction, because a listing that went live with a stale price
    sorts wrongly on every storefront page and quotes a price nobody agreed to, and nothing raises.

    ⛔ A live Zinn®'s `slug` is permanent: it is the public URL, and changing it breaks every link to it
    and loses the ranking that link earned.

    ⛔ A `domain` value is stored in the reveal table, never in `field_values` — the storefront's read
    path cannot leak what it cannot see.

    Args:
        listing_id (UUID):
        locale (str | Unset):
        body (MarketplaceListingUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return (
        await asyncio_detailed(
            listing_id=listing_id,
            client=client,
            body=body,
            locale=locale,
        )
    ).parsed
