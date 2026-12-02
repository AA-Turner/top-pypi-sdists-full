from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.open_pay_pal_order_body import OpenPayPalOrderBody
from ...models.open_pay_pal_order_response_200 import OpenPayPalOrderResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    body: OpenPayPalOrderBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/paypal".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OpenPayPalOrderResponse200 | None:
    if response.status_code == 200:
        response_200 = OpenPayPalOrderResponse200.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OpenPayPalOrderResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenPayPalOrderBody | Unset = UNSET,
) -> Response[Error | OpenPayPalOrderResponse200]:
    """Open a PayPal order for the browser to complete.

     Returns the PayPal order id the JS SDK attaches to, for the rail named in the body: the PayPal
    wallet via Buttons (the default) or a card entered into PayPal's hosted Advanced card fields (`rail:
    card`). A card-rail order asks PayPal for 3-D Secure whenever the issuer or regulation requires it
    (`SCA_WHEN_REQUIRED`), and its capture is refused, with nothing charged, when PayPal's
    authentication result says not to continue (`liability_shift` `NO` on an enrolled card, or
    `UNKNOWN`). Idempotent per Zinn® order and rail: reloading the checkout page returns the same PayPal
    order rather than opening a second one.

    When the order lets account credit pay first (`use_credit`, row 1106#49) the PayPal order is opened
    for the total **less** that credit; the credit is debited just before capture and given back if the
    capture is declined or the approval abandoned.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenPayPalOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenPayPalOrderBody | Unset = UNSET,
) -> Error | OpenPayPalOrderResponse200 | None:
    """Open a PayPal order for the browser to complete.

     Returns the PayPal order id the JS SDK attaches to, for the rail named in the body: the PayPal
    wallet via Buttons (the default) or a card entered into PayPal's hosted Advanced card fields (`rail:
    card`). A card-rail order asks PayPal for 3-D Secure whenever the issuer or regulation requires it
    (`SCA_WHEN_REQUIRED`), and its capture is refused, with nothing charged, when PayPal's
    authentication result says not to continue (`liability_shift` `NO` on an enrolled card, or
    `UNKNOWN`). Idempotent per Zinn® order and rail: reloading the checkout page returns the same PayPal
    order rather than opening a second one.

    When the order lets account credit pay first (`use_credit`, row 1106#49) the PayPal order is opened
    for the total **less** that credit; the credit is debited just before capture and given back if the
    capture is declined or the approval abandoned.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenPayPalOrderResponse200
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenPayPalOrderBody | Unset = UNSET,
) -> Response[Error | OpenPayPalOrderResponse200]:
    """Open a PayPal order for the browser to complete.

     Returns the PayPal order id the JS SDK attaches to, for the rail named in the body: the PayPal
    wallet via Buttons (the default) or a card entered into PayPal's hosted Advanced card fields (`rail:
    card`). A card-rail order asks PayPal for 3-D Secure whenever the issuer or regulation requires it
    (`SCA_WHEN_REQUIRED`), and its capture is refused, with nothing charged, when PayPal's
    authentication result says not to continue (`liability_shift` `NO` on an enrolled card, or
    `UNKNOWN`). Idempotent per Zinn® order and rail: reloading the checkout page returns the same PayPal
    order rather than opening a second one.

    When the order lets account credit pay first (`use_credit`, row 1106#49) the PayPal order is opened
    for the total **less** that credit; the credit is debited just before capture and given back if the
    capture is declined or the approval abandoned.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OpenPayPalOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenPayPalOrderBody | Unset = UNSET,
) -> Error | OpenPayPalOrderResponse200 | None:
    """Open a PayPal order for the browser to complete.

     Returns the PayPal order id the JS SDK attaches to, for the rail named in the body: the PayPal
    wallet via Buttons (the default) or a card entered into PayPal's hosted Advanced card fields (`rail:
    card`). A card-rail order asks PayPal for 3-D Secure whenever the issuer or regulation requires it
    (`SCA_WHEN_REQUIRED`), and its capture is refused, with nothing charged, when PayPal's
    authentication result says not to continue (`liability_shift` `NO` on an enrolled card, or
    `UNKNOWN`). Idempotent per Zinn® order and rail: reloading the checkout page returns the same PayPal
    order rather than opening a second one.

    When the order lets account credit pay first (`use_credit`, row 1106#49) the PayPal order is opened
    for the total **less** that credit; the credit is debited just before capture and given back if the
    capture is declined or the approval abandoned.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenPayPalOrderBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OpenPayPalOrderResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
