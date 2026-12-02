from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_coupon_list import AdminCouponList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/coupons",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminCouponList | Error | None:
    if response.status_code == 200:
        response_200 = AdminCouponList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminCouponList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCouponList | Error]:
    """Every hosting/SEO-tool coupon, with its redemptions.

     Staff (`billing.entitlement.manage`). Newest first. `redemption_count` and `discount_totals` count
    redemptions on orders that were not cancelled, across every customer (docs/1311).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCouponList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCouponList | Error | None:
    """Every hosting/SEO-tool coupon, with its redemptions.

     Staff (`billing.entitlement.manage`). Newest first. `redemption_count` and `discount_totals` count
    redemptions on orders that were not cancelled, across every customer (docs/1311).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCouponList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCouponList | Error]:
    """Every hosting/SEO-tool coupon, with its redemptions.

     Staff (`billing.entitlement.manage`). Newest first. `redemption_count` and `discount_totals` count
    redemptions on orders that were not cancelled, across every customer (docs/1311).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCouponList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AdminCouponList | Error | None:
    """Every hosting/SEO-tool coupon, with its redemptions.

     Staff (`billing.entitlement.manage`). Newest first. `redemption_count` and `discount_totals` count
    redemptions on orders that were not cancelled, across every customer (docs/1311).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCouponList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
