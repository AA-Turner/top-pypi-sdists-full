from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.site_shop_checkout_check import SiteShopCheckoutCheck
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/shop-checkout-check".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> SiteShopCheckoutCheck | None:
    if response.status_code == 200:
        response_200 = SiteShopCheckoutCheck.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[SiteShopCheckoutCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteShopCheckoutCheck]:
    """Does this shop's checkout page load?

     The last result of the hourly checkout check for a shop site (WooCommerce, PrestaShop, OpenCart and
    the other shop applications we host). The check loads the checkout page only: it places no order and
    never touches a payment gateway. `state` is `ok`, `failing` (two checks in a row failed),
    `not_checked` (a shop not probed yet; never read this as ok) or `not_applicable` (the site is not a
    shop). Sites that are not in good standing are not checked.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteShopCheckoutCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> SiteShopCheckoutCheck | None:
    """Does this shop's checkout page load?

     The last result of the hourly checkout check for a shop site (WooCommerce, PrestaShop, OpenCart and
    the other shop applications we host). The check loads the checkout page only: it places no order and
    never touches a payment gateway. `state` is `ok`, `failing` (two checks in a row failed),
    `not_checked` (a shop not probed yet; never read this as ok) or `not_applicable` (the site is not a
    shop). Sites that are not in good standing are not checked.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteShopCheckoutCheck
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[SiteShopCheckoutCheck]:
    """Does this shop's checkout page load?

     The last result of the hourly checkout check for a shop site (WooCommerce, PrestaShop, OpenCart and
    the other shop applications we host). The check loads the checkout page only: it places no order and
    never touches a payment gateway. `state` is `ok`, `failing` (two checks in a row failed),
    `not_checked` (a shop not probed yet; never read this as ok) or `not_applicable` (the site is not a
    shop). Sites that are not in good standing are not checked.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[SiteShopCheckoutCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> SiteShopCheckoutCheck | None:
    """Does this shop's checkout page load?

     The last result of the hourly checkout check for a shop site (WooCommerce, PrestaShop, OpenCart and
    the other shop applications we host). The check loads the checkout page only: it places no order and
    never touches a payment gateway. `state` is `ok`, `failing` (two checks in a row failed),
    `not_checked` (a shop not probed yet; never read this as ok) or `not_applicable` (the site is not a
    shop). Sites that are not in good standing are not checked.

    Args:
        site_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        SiteShopCheckoutCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
