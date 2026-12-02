from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_coupon import AdminCoupon
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    coupon_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/coupons/{coupon_id}/deactivate".format(
            coupon_id=quote(str(coupon_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminCoupon | Error | None:
    if response.status_code == 200:
        response_200 = AdminCoupon.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdminCoupon | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    coupon_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCoupon | Error]:
    """Stop a coupon being used.

     Staff (`billing.entitlement.manage`), audit-logged as `billing.coupon.deactivated`. Idempotent.
    Orders already placed keep their price; a coupon is never deleted.

    Args:
        coupon_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCoupon | Error]
    """

    kwargs = _get_kwargs(
        coupon_id=coupon_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    coupon_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminCoupon | Error | None:
    """Stop a coupon being used.

     Staff (`billing.entitlement.manage`), audit-logged as `billing.coupon.deactivated`. Idempotent.
    Orders already placed keep their price; a coupon is never deleted.

    Args:
        coupon_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCoupon | Error
    """

    return sync_detailed(
        coupon_id=coupon_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    coupon_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminCoupon | Error]:
    """Stop a coupon being used.

     Staff (`billing.entitlement.manage`), audit-logged as `billing.coupon.deactivated`. Idempotent.
    Orders already placed keep their price; a coupon is never deleted.

    Args:
        coupon_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminCoupon | Error]
    """

    kwargs = _get_kwargs(
        coupon_id=coupon_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    coupon_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminCoupon | Error | None:
    """Stop a coupon being used.

     Staff (`billing.entitlement.manage`), audit-logged as `billing.coupon.deactivated`. Idempotent.
    Orders already placed keep their price; a coupon is never deleted.

    Args:
        coupon_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminCoupon | Error
    """

    return (
        await asyncio_detailed(
            coupon_id=coupon_id,
            client=client,
        )
    ).parsed
