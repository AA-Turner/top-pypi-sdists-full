from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sellable_listing_type_list import SellableListingTypeList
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
        "url": "/v1/marketplace/listing-types",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SellableListingTypeList | None:
    if response.status_code == 200:
        response_200 = SellableListingTypeList.from_dict(response.json())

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
) -> Response[Error | SellableListingTypeList]:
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
) -> Response[Error | SellableListingTypeList]:
    """The kinds of Zinn® this account may sell.

     What populates the chooser on the seller's "start a listing" form. Requires an **approved** Zinner®
    — the same gate `createMarketplaceListing` applies, so the chooser and the create call can never
    disagree about who may sell.

    ⛔ Excludes archived types, types with no vertical, and `first_party_only` types (ruling 7 — those
    skip review and carry no commission row, so offering one to a third party would publish straight to
    the storefront with no queue). `createMarketplaceListing` already refuses them with
    `FIRST_PARTY_ONLY`, and a chooser that offers a choice the next call rejects is the defect in
    another costume.

    ⭐ This endpoint existed nowhere. The only list of listing types was the staff-only one, which a
    vendor cannot call — so the seller form had no way to populate a picker, and the create control was
    simply never built. Measured in a browser on 2026-08-19 as an approved vendor: `/sell` rendered its
    heading and "You have not listed anything yet." with **no button, link or input** on the page.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SellableListingTypeList]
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
) -> Error | SellableListingTypeList | None:
    """The kinds of Zinn® this account may sell.

     What populates the chooser on the seller's "start a listing" form. Requires an **approved** Zinner®
    — the same gate `createMarketplaceListing` applies, so the chooser and the create call can never
    disagree about who may sell.

    ⛔ Excludes archived types, types with no vertical, and `first_party_only` types (ruling 7 — those
    skip review and carry no commission row, so offering one to a third party would publish straight to
    the storefront with no queue). `createMarketplaceListing` already refuses them with
    `FIRST_PARTY_ONLY`, and a chooser that offers a choice the next call rejects is the defect in
    another costume.

    ⭐ This endpoint existed nowhere. The only list of listing types was the staff-only one, which a
    vendor cannot call — so the seller form had no way to populate a picker, and the create control was
    simply never built. Measured in a browser on 2026-08-19 as an approved vendor: `/sell` rendered its
    heading and "You have not listed anything yet." with **no button, link or input** on the page.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SellableListingTypeList
    """

    return sync_detailed(
        client=client,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
) -> Response[Error | SellableListingTypeList]:
    """The kinds of Zinn® this account may sell.

     What populates the chooser on the seller's "start a listing" form. Requires an **approved** Zinner®
    — the same gate `createMarketplaceListing` applies, so the chooser and the create call can never
    disagree about who may sell.

    ⛔ Excludes archived types, types with no vertical, and `first_party_only` types (ruling 7 — those
    skip review and carry no commission row, so offering one to a third party would publish straight to
    the storefront with no queue). `createMarketplaceListing` already refuses them with
    `FIRST_PARTY_ONLY`, and a chooser that offers a choice the next call rejects is the defect in
    another costume.

    ⭐ This endpoint existed nowhere. The only list of listing types was the staff-only one, which a
    vendor cannot call — so the seller form had no way to populate a picker, and the create control was
    simply never built. Measured in a browser on 2026-08-19 as an approved vendor: `/sell` rendered its
    heading and "You have not listed anything yet." with **no button, link or input** on the page.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SellableListingTypeList]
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
) -> Error | SellableListingTypeList | None:
    """The kinds of Zinn® this account may sell.

     What populates the chooser on the seller's "start a listing" form. Requires an **approved** Zinner®
    — the same gate `createMarketplaceListing` applies, so the chooser and the create call can never
    disagree about who may sell.

    ⛔ Excludes archived types, types with no vertical, and `first_party_only` types (ruling 7 — those
    skip review and carry no commission row, so offering one to a third party would publish straight to
    the storefront with no queue). `createMarketplaceListing` already refuses them with
    `FIRST_PARTY_ONLY`, and a chooser that offers a choice the next call rejects is the defect in
    another costume.

    ⭐ This endpoint existed nowhere. The only list of listing types was the staff-only one, which a
    vendor cannot call — so the seller form had no way to populate a picker, and the create control was
    simply never built. Measured in a browser on 2026-08-19 as an approved vendor: `/sell` rendered its
    heading and "You have not listed anything yet." with **no button, link or input** on the page.

    Args:
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SellableListingTypeList
    """

    return (
        await asyncio_detailed(
            client=client,
            locale=locale,
        )
    ).parsed
