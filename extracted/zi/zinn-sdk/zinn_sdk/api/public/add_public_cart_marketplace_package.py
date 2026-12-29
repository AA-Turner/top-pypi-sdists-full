from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.public_cart import PublicCart
from ...models.public_cart_marketplace_create import PublicCartMarketplaceCreate
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: PublicCartMarketplaceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/cart/{token}/marketplace".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PublicCart | None:
    if response.status_code == 201:
        response_201 = PublicCart.from_dict(response.json())

        return response_201

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PublicCart]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartMarketplaceCreate,
) -> Response[Error | PublicCart]:
    """Add one marketplace package to an anonymous cart.

     Guest checkout for the marketplace. The anonymous half of `POST /v1/carts/{cartId}/lines` with
    `kind=marketplace_package`.

    Only `listing_package_id` is read. The price, currency and listing come from the package on a
    **live** listing; the basket must be in the package's currency (the marketplace is USD-native), and
    one package may appear once. A package that is off sale, a test listing, or a currency mismatch is a
    `422` the visitor can act on. At checkout the line is re-validated with the buyer's new org, which
    is also where a seller buying their own listing is refused. A NEW marketplace package that is not
    reserved for you is refused: New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        token (str):
        body (PublicCartMarketplaceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartMarketplaceCreate,
) -> Error | PublicCart | None:
    """Add one marketplace package to an anonymous cart.

     Guest checkout for the marketplace. The anonymous half of `POST /v1/carts/{cartId}/lines` with
    `kind=marketplace_package`.

    Only `listing_package_id` is read. The price, currency and listing come from the package on a
    **live** listing; the basket must be in the package's currency (the marketplace is USD-native), and
    one package may appear once. A package that is off sale, a test listing, or a currency mismatch is a
    `422` the visitor can act on. At checkout the line is re-validated with the buyer's new org, which
    is also where a seller buying their own listing is refused. A NEW marketplace package that is not
    reserved for you is refused: New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        token (str):
        body (PublicCartMarketplaceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartMarketplaceCreate,
) -> Response[Error | PublicCart]:
    """Add one marketplace package to an anonymous cart.

     Guest checkout for the marketplace. The anonymous half of `POST /v1/carts/{cartId}/lines` with
    `kind=marketplace_package`.

    Only `listing_package_id` is read. The price, currency and listing come from the package on a
    **live** listing; the basket must be in the package's currency (the marketplace is USD-native), and
    one package may appear once. A package that is off sale, a test listing, or a currency mismatch is a
    `422` the visitor can act on. At checkout the line is re-validated with the buyer's new org, which
    is also where a seller buying their own listing is refused. A NEW marketplace package that is not
    reserved for you is refused: New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        token (str):
        body (PublicCartMarketplaceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PublicCart]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: PublicCartMarketplaceCreate,
) -> Error | PublicCart | None:
    """Add one marketplace package to an anonymous cart.

     Guest checkout for the marketplace. The anonymous half of `POST /v1/carts/{cartId}/lines` with
    `kind=marketplace_package`.

    Only `listing_package_id` is read. The price, currency and listing come from the package on a
    **live** listing; the basket must be in the package's currency (the marketplace is USD-native), and
    one package may appear once. A package that is off sale, a test listing, or a currency mismatch is a
    `422` the visitor can act on. At checkout the line is re-validated with the buyer's new org, which
    is also where a seller buying their own listing is refused. A NEW marketplace package that is not
    reserved for you is refused: New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/zinns/ (or `CLOSED`, with no address, for
    a branded reseller's client).

    Args:
        token (str):
        body (PublicCartMarketplaceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PublicCart
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
