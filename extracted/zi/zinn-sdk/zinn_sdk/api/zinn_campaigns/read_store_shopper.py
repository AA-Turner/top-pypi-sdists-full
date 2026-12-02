from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_shopper import StoreShopper
from ...models.store_shopper_query import StoreShopperQuery
from ...types import Response


def _get_kwargs(
    *,
    body: StoreShopperQuery,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/shopper",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StoreShopper | None:
    if response.status_code == 200:
        response_200 = StoreShopper.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StoreShopper]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreShopperQuery,
) -> Response[Error | StoreShopper]:
    """The store plugin reads one shopper's text preferences and the last 20 texts this store sent them.

     Store token only. Feeds the shopper's My Account "Messages" panel (docs/1297 §8.3). The plugin asks
    only for a number that is the billing phone on one of the signed-in shopper's OWN orders, and lists
    only the texts whose `ref` is one of those orders (an account phone is typed, so it proves nothing).
    Scoped to the token's ONE store: another store's consents or texts, even of the same organisation,
    are never returned. `consents` is every channel + purpose this number has at this store (`active:
    false` once withdrawn); `messages` holds only texts that were sent, newest first, at most 20. POST
    so the phone number never appears in a URL or a log. A preference change is posted back to
    `recordStoreConsents` (`withdrawn: true` to stop).

    Args:
        body (StoreShopperQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreShopper]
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
    body: StoreShopperQuery,
) -> Error | StoreShopper | None:
    """The store plugin reads one shopper's text preferences and the last 20 texts this store sent them.

     Store token only. Feeds the shopper's My Account "Messages" panel (docs/1297 §8.3). The plugin asks
    only for a number that is the billing phone on one of the signed-in shopper's OWN orders, and lists
    only the texts whose `ref` is one of those orders (an account phone is typed, so it proves nothing).
    Scoped to the token's ONE store: another store's consents or texts, even of the same organisation,
    are never returned. `consents` is every channel + purpose this number has at this store (`active:
    false` once withdrawn); `messages` holds only texts that were sent, newest first, at most 20. POST
    so the phone number never appears in a URL or a log. A preference change is posted back to
    `recordStoreConsents` (`withdrawn: true` to stop).

    Args:
        body (StoreShopperQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreShopper
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreShopperQuery,
) -> Response[Error | StoreShopper]:
    """The store plugin reads one shopper's text preferences and the last 20 texts this store sent them.

     Store token only. Feeds the shopper's My Account "Messages" panel (docs/1297 §8.3). The plugin asks
    only for a number that is the billing phone on one of the signed-in shopper's OWN orders, and lists
    only the texts whose `ref` is one of those orders (an account phone is typed, so it proves nothing).
    Scoped to the token's ONE store: another store's consents or texts, even of the same organisation,
    are never returned. `consents` is every channel + purpose this number has at this store (`active:
    false` once withdrawn); `messages` holds only texts that were sent, newest first, at most 20. POST
    so the phone number never appears in a URL or a log. A preference change is posted back to
    `recordStoreConsents` (`withdrawn: true` to stop).

    Args:
        body (StoreShopperQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreShopper]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StoreShopperQuery,
) -> Error | StoreShopper | None:
    """The store plugin reads one shopper's text preferences and the last 20 texts this store sent them.

     Store token only. Feeds the shopper's My Account "Messages" panel (docs/1297 §8.3). The plugin asks
    only for a number that is the billing phone on one of the signed-in shopper's OWN orders, and lists
    only the texts whose `ref` is one of those orders (an account phone is typed, so it proves nothing).
    Scoped to the token's ONE store: another store's consents or texts, even of the same organisation,
    are never returned. `consents` is every channel + purpose this number has at this store (`active:
    false` once withdrawn); `messages` holds only texts that were sent, newest first, at most 20. POST
    so the phone number never appears in a URL or a log. A preference change is posted back to
    `recordStoreConsents` (`withdrawn: true` to stop).

    Args:
        body (StoreShopperQuery):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreShopper
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
