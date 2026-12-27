from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_listing import MarketplaceListing
from ...models.marketplace_listing_create import MarketplaceListingCreate
from ...types import Response


def _get_kwargs(
    *,
    body: MarketplaceListingCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/listings",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceListing | None:
    if response.status_code == 201:
        response_201 = MarketplaceListing.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | MarketplaceListing]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingCreate,
) -> Response[Error | MarketplaceListing]:
    """Start a Zinn®.

     Requires `marketplace.sell` in the seller's organisation. Creates a draft. The listing type's
    CURRENT schema version is stamped onto it here, once, and never moved — tightening the type's schema
    later must not retroactively invalidate what was authored under the old one (trap 2).

    ⛔ The Zinner® must be `approved`. our policy makes `under_review` the anti-fraud gate rather than a
    formality, and an account that can author listings while under review has walked straight through
    it.

    ⛔⛔ **New listings are made on Zinn Hub®.** A Zinner® that is not first-party is refused `422` with
    detail code `MOVED_TO_ZINNHUB` (its `message` is https://zinnhub.com/sell/) and nothing is created;
    existing listings stay editable. First-party (house) listings are unaffected.

    Args:
        body (MarketplaceListingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingCreate,
) -> Error | MarketplaceListing | None:
    """Start a Zinn®.

     Requires `marketplace.sell` in the seller's organisation. Creates a draft. The listing type's
    CURRENT schema version is stamped onto it here, once, and never moved — tightening the type's schema
    later must not retroactively invalidate what was authored under the old one (trap 2).

    ⛔ The Zinner® must be `approved`. our policy makes `under_review` the anti-fraud gate rather than a
    formality, and an account that can author listings while under review has walked straight through
    it.

    ⛔⛔ **New listings are made on Zinn Hub®.** A Zinner® that is not first-party is refused `422` with
    detail code `MOVED_TO_ZINNHUB` (its `message` is https://zinnhub.com/sell/) and nothing is created;
    existing listings stay editable. First-party (house) listings are unaffected.

    Args:
        body (MarketplaceListingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingCreate,
) -> Response[Error | MarketplaceListing]:
    """Start a Zinn®.

     Requires `marketplace.sell` in the seller's organisation. Creates a draft. The listing type's
    CURRENT schema version is stamped onto it here, once, and never moved — tightening the type's schema
    later must not retroactively invalidate what was authored under the old one (trap 2).

    ⛔ The Zinner® must be `approved`. our policy makes `under_review` the anti-fraud gate rather than a
    formality, and an account that can author listings while under review has walked straight through
    it.

    ⛔⛔ **New listings are made on Zinn Hub®.** A Zinner® that is not first-party is refused `422` with
    detail code `MOVED_TO_ZINNHUB` (its `message` is https://zinnhub.com/sell/) and nothing is created;
    existing listings stay editable. First-party (house) listings are unaffected.

    Args:
        body (MarketplaceListingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceListing]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MarketplaceListingCreate,
) -> Error | MarketplaceListing | None:
    """Start a Zinn®.

     Requires `marketplace.sell` in the seller's organisation. Creates a draft. The listing type's
    CURRENT schema version is stamped onto it here, once, and never moved — tightening the type's schema
    later must not retroactively invalidate what was authored under the old one (trap 2).

    ⛔ The Zinner® must be `approved`. our policy makes `under_review` the anti-fraud gate rather than a
    formality, and an account that can author listings while under review has walked straight through
    it.

    ⛔⛔ **New listings are made on Zinn Hub®.** A Zinner® that is not first-party is refused `422` with
    detail code `MOVED_TO_ZINNHUB` (its `message` is https://zinnhub.com/sell/) and nothing is created;
    existing listings stay editable. First-party (house) listings are unaffected.

    Args:
        body (MarketplaceListingCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceListing
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
