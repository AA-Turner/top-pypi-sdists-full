from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.transfer_platform_catalogue import TransferPlatformCatalogue
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/platform-transfers/platforms",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TransferPlatformCatalogue | None:
    if response.status_code == 200:
        response_200 = TransferPlatformCatalogue.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TransferPlatformCatalogue]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TransferPlatformCatalogue]:
    """Platforms we can move a store from and to, and what the calculator offers.

     Everything the price calculator is built from, in one response: the source and target platforms
    grouped for display, the optional add-ons, the aftercare levels, the store-access methods and the
    minimum price. Requires `billing.view`.

    **Targets (owner ruling 2026-10-25):** any platform we can land a store on is a target — Shopify,
    BigCommerce and Wix included. `can_host` says whether we can also BUILD the new store on our
    hosting, which the calculator offers first.

    `minimum_price_minor` is in the caller's currency, converted from the cached FX rates by the same
    function the charge captures. Send `X-Zinn-Currency` to choose.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferPlatformCatalogue]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TransferPlatformCatalogue | None:
    """Platforms we can move a store from and to, and what the calculator offers.

     Everything the price calculator is built from, in one response: the source and target platforms
    grouped for display, the optional add-ons, the aftercare levels, the store-access methods and the
    minimum price. Requires `billing.view`.

    **Targets (owner ruling 2026-10-25):** any platform we can land a store on is a target — Shopify,
    BigCommerce and Wix included. `can_host` says whether we can also BUILD the new store on our
    hosting, which the calculator offers first.

    `minimum_price_minor` is in the caller's currency, converted from the cached FX rates by the same
    function the charge captures. Send `X-Zinn-Currency` to choose.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferPlatformCatalogue
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | TransferPlatformCatalogue]:
    """Platforms we can move a store from and to, and what the calculator offers.

     Everything the price calculator is built from, in one response: the source and target platforms
    grouped for display, the optional add-ons, the aftercare levels, the store-access methods and the
    minimum price. Requires `billing.view`.

    **Targets (owner ruling 2026-10-25):** any platform we can land a store on is a target — Shopify,
    BigCommerce and Wix included. `can_host` says whether we can also BUILD the new store on our
    hosting, which the calculator offers first.

    `minimum_price_minor` is in the caller's currency, converted from the cached FX rates by the same
    function the charge captures. Send `X-Zinn-Currency` to choose.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TransferPlatformCatalogue]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | TransferPlatformCatalogue | None:
    """Platforms we can move a store from and to, and what the calculator offers.

     Everything the price calculator is built from, in one response: the source and target platforms
    grouped for display, the optional add-ons, the aftercare levels, the store-access methods and the
    minimum price. Requires `billing.view`.

    **Targets (owner ruling 2026-10-25):** any platform we can land a store on is a target — Shopify,
    BigCommerce and Wix included. `can_host` says whether we can also BUILD the new store on our
    hosting, which the calculator offers first.

    `minimum_price_minor` is in the caller's currency, converted from the cached FX rates by the same
    function the charge captures. Send `X-Zinn-Currency` to choose.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TransferPlatformCatalogue
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
