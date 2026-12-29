from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_guest_post_site_body import OrderGuestPostSiteBody
from ...models.order_guest_post_site_response_201 import OrderGuestPostSiteResponse201
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_uid: str,
    *,
    body: OrderGuestPostSiteBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/guest-post-sites/{site_uid}/order".format(
            site_uid=quote(str(site_uid), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderGuestPostSiteResponse201 | None:
    if response.status_code == 201:
        response_201 = OrderGuestPostSiteResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | OrderGuestPostSiteResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: OrderGuestPostSiteBody | Unset = UNSET,
) -> Response[Error | OrderGuestPostSiteResponse201]:
    """Start buying a guest post on one site — reserves the caller's own package to pay for.

     A guest-post site is a real order. This reserves a package for the chosen offer that only the
    caller's org can buy (`reserved_for_org_id`) and returns its id; nothing is charged here. The caller
    pays through the ordinary basket (`addCartLine` with kind `marketplace_package` and this
    `listing_package_id`, then checkout); payment creates the order, the marketplace sale
    (`listMarketplacePurchases`) and an order ticket. Ordering the same offer again before paying
    returns the same package. A site that leaves the catalogue or changes its price before payment is
    refused at the basket (`SITE_GONE`); after payment the order line is held for staff, never auto-
    refunded. Requires `billing.payment.manage` in the org (the caller's scope or `X-Zinn-Org`). An
    unknown site or offer index is 404. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/guest-post-marketplace/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        site_uid (str):
        body (OrderGuestPostSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderGuestPostSiteResponse201]
    """

    kwargs = _get_kwargs(
        site_uid=site_uid,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: OrderGuestPostSiteBody | Unset = UNSET,
) -> Error | OrderGuestPostSiteResponse201 | None:
    """Start buying a guest post on one site — reserves the caller's own package to pay for.

     A guest-post site is a real order. This reserves a package for the chosen offer that only the
    caller's org can buy (`reserved_for_org_id`) and returns its id; nothing is charged here. The caller
    pays through the ordinary basket (`addCartLine` with kind `marketplace_package` and this
    `listing_package_id`, then checkout); payment creates the order, the marketplace sale
    (`listMarketplacePurchases`) and an order ticket. Ordering the same offer again before paying
    returns the same package. A site that leaves the catalogue or changes its price before payment is
    refused at the basket (`SITE_GONE`); after payment the order line is held for staff, never auto-
    refunded. Requires `billing.payment.manage` in the org (the caller's scope or `X-Zinn-Org`). An
    unknown site or offer index is 404. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/guest-post-marketplace/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        site_uid (str):
        body (OrderGuestPostSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderGuestPostSiteResponse201
    """

    return sync_detailed(
        site_uid=site_uid,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: OrderGuestPostSiteBody | Unset = UNSET,
) -> Response[Error | OrderGuestPostSiteResponse201]:
    """Start buying a guest post on one site — reserves the caller's own package to pay for.

     A guest-post site is a real order. This reserves a package for the chosen offer that only the
    caller's org can buy (`reserved_for_org_id`) and returns its id; nothing is charged here. The caller
    pays through the ordinary basket (`addCartLine` with kind `marketplace_package` and this
    `listing_package_id`, then checkout); payment creates the order, the marketplace sale
    (`listMarketplacePurchases`) and an order ticket. Ordering the same offer again before paying
    returns the same package. A site that leaves the catalogue or changes its price before payment is
    refused at the basket (`SITE_GONE`); after payment the order line is held for staff, never auto-
    refunded. Requires `billing.payment.manage` in the org (the caller's scope or `X-Zinn-Org`). An
    unknown site or offer index is 404. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/guest-post-marketplace/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        site_uid (str):
        body (OrderGuestPostSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderGuestPostSiteResponse201]
    """

    kwargs = _get_kwargs(
        site_uid=site_uid,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_uid: str,
    *,
    client: AuthenticatedClient | Client,
    body: OrderGuestPostSiteBody | Unset = UNSET,
) -> Error | OrderGuestPostSiteResponse201 | None:
    """Start buying a guest post on one site — reserves the caller's own package to pay for.

     A guest-post site is a real order. This reserves a package for the chosen offer that only the
    caller's org can buy (`reserved_for_org_id`) and returns its id; nothing is charged here. The caller
    pays through the ordinary basket (`addCartLine` with kind `marketplace_package` and this
    `listing_package_id`, then checkout); payment creates the order, the marketplace sale
    (`listMarketplacePurchases`) and an order ticket. Ordering the same offer again before paying
    returns the same package. A site that leaves the catalogue or changes its price before payment is
    refused at the basket (`SITE_GONE`); after payment the order line is held for staff, never auto-
    refunded. Requires `billing.payment.manage` in the org (the caller's scope or `X-Zinn-Org`). An
    unknown site or offer index is 404. New business here has moved to Zinn Hub®: `422` with detail code
    `MOVED_TO_ZINNHUB`, whose `message` is https://zinnhub.com/guest-post-marketplace/ (or `CLOSED`,
    with no address, for a branded reseller's client).

    Args:
        site_uid (str):
        body (OrderGuestPostSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderGuestPostSiteResponse201
    """

    return (
        await asyncio_detailed(
            site_uid=site_uid,
            client=client,
            body=body,
        )
    ).parsed
