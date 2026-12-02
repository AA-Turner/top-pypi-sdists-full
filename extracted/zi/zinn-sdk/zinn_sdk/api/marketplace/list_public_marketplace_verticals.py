from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.marketplace_vertical_public_list import MarketplaceVerticalPublicList
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/verticals",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> MarketplaceVerticalPublicList | None:
    if response.status_code == 200:
        response_200 = MarketplaceVerticalPublicList.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[MarketplaceVerticalPublicList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[MarketplaceVerticalPublicList]:
    """The marketplace verticals a buyer can browse.

     ⛔ **The storefront's front door, as data.** Both the per-vertical search and the listing endpoint
    take the vertical *from the URL*, so before this existed every caller had to already know one: a
    buyer landing anywhere but a deep link had no route in.

    Anonymous. A vertical is staff-authored platform configuration with no tenant scope — the same
    fields already returned in every search response's `marketplace` block. Archived verticals are
    omitted here while their URLs keep resolving (`docs/78` §4.5): hidden from the hub, never a broken
    link.

    `locale` returns each vertical's name and tagline in that language (per field, falling back to the
    source text), as `/v1/marketplace/overview` does — s1014 L32: the app's browse screen showed
    "Shopify stores for sale" in English to an Arabic buyer.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MarketplaceVerticalPublicList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> MarketplaceVerticalPublicList | None:
    """The marketplace verticals a buyer can browse.

     ⛔ **The storefront's front door, as data.** Both the per-vertical search and the listing endpoint
    take the vertical *from the URL*, so before this existed every caller had to already know one: a
    buyer landing anywhere but a deep link had no route in.

    Anonymous. A vertical is staff-authored platform configuration with no tenant scope — the same
    fields already returned in every search response's `marketplace` block. Archived verticals are
    omitted here while their URLs keep resolving (`docs/78` §4.5): hidden from the hub, never a broken
    link.

    `locale` returns each vertical's name and tagline in that language (per field, falling back to the
    source text), as `/v1/marketplace/overview` does — s1014 L32: the app's browse screen showed
    "Shopify stores for sale" in English to an Arabic buyer.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MarketplaceVerticalPublicList
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[MarketplaceVerticalPublicList]:
    """The marketplace verticals a buyer can browse.

     ⛔ **The storefront's front door, as data.** Both the per-vertical search and the listing endpoint
    take the vertical *from the URL*, so before this existed every caller had to already know one: a
    buyer landing anywhere but a deep link had no route in.

    Anonymous. A vertical is staff-authored platform configuration with no tenant scope — the same
    fields already returned in every search response's `marketplace` block. Archived verticals are
    omitted here while their URLs keep resolving (`docs/78` §4.5): hidden from the hub, never a broken
    link.

    `locale` returns each vertical's name and tagline in that language (per field, falling back to the
    source text), as `/v1/marketplace/overview` does — s1014 L32: the app's browse screen showed
    "Shopify stores for sale" in English to an Arabic buyer.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[MarketplaceVerticalPublicList]
    """

    kwargs = _get_kwargs(
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> MarketplaceVerticalPublicList | None:
    """The marketplace verticals a buyer can browse.

     ⛔ **The storefront's front door, as data.** Both the per-vertical search and the listing endpoint
    take the vertical *from the URL*, so before this existed every caller had to already know one: a
    buyer landing anywhere but a deep link had no route in.

    Anonymous. A vertical is staff-authored platform configuration with no tenant scope — the same
    fields already returned in every search response's `marketplace` block. Archived verticals are
    omitted here while their URLs keep resolving (`docs/78` §4.5): hidden from the hub, never a broken
    link.

    `locale` returns each vertical's name and tagline in that language (per field, falling back to the
    source text), as `/v1/marketplace/overview` does — s1014 L32: the app's browse screen showed
    "Shopify stores for sale" in English to an Arabic buyer.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        MarketplaceVerticalPublicList
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
