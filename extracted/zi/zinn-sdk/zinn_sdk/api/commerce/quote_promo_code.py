from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.coupon_quote import CouponQuote
from ...models.coupon_quote_request import CouponQuoteRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: CouponQuoteRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/promo-codes/quote",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CouponQuote | Error | None:
    if response.status_code == 200:
        response_200 = CouponQuote.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CouponQuote | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CouponQuoteRequest,
) -> Response[CouponQuote | Error]:
    """Preview what a discount code takes off these items.

     A DISPLAY for the checkout form (docs/1311): the same rules and arithmetic as the cart, on the
    catalogue amounts given. Checkout re-prices the basket and charges from the cart, never from this
    answer. `once_per_customer` is judged against the caller's org (`org_id`, required only when the
    caller manages billing for several).

    Args:
        body (CouponQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CouponQuote | Error]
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
    body: CouponQuoteRequest,
) -> CouponQuote | Error | None:
    """Preview what a discount code takes off these items.

     A DISPLAY for the checkout form (docs/1311): the same rules and arithmetic as the cart, on the
    catalogue amounts given. Checkout re-prices the basket and charges from the cart, never from this
    answer. `once_per_customer` is judged against the caller's org (`org_id`, required only when the
    caller manages billing for several).

    Args:
        body (CouponQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CouponQuote | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CouponQuoteRequest,
) -> Response[CouponQuote | Error]:
    """Preview what a discount code takes off these items.

     A DISPLAY for the checkout form (docs/1311): the same rules and arithmetic as the cart, on the
    catalogue amounts given. Checkout re-prices the basket and charges from the cart, never from this
    answer. `once_per_customer` is judged against the caller's org (`org_id`, required only when the
    caller manages billing for several).

    Args:
        body (CouponQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CouponQuote | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CouponQuoteRequest,
) -> CouponQuote | Error | None:
    """Preview what a discount code takes off these items.

     A DISPLAY for the checkout form (docs/1311): the same rules and arithmetic as the cart, on the
    catalogue amounts given. Checkout re-prices the basket and charges from the cart, never from this
    answer. `once_per_customer` is judged against the caller's org (`org_id`, required only when the
    caller manages billing for several).

    Args:
        body (CouponQuoteRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CouponQuote | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
