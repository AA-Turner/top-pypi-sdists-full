from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pbn_boost_choose import PbnBoostChoose
from ...models.pbn_boost_purchase import PbnBoostPurchase
from ...types import Response


def _get_kwargs(
    *,
    body: PbnBoostChoose,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pbn-boost",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PbnBoostPurchase | None:
    if response.status_code == 201:
        response_201 = PbnBoostPurchase.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PbnBoostPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PbnBoostChoose,
) -> Response[Error | PbnBoostPurchase]:
    """Choose or change the account's PBN Performance Boost level.

     Buys the level through the ordinary add-on purchase (charge, tax, invoice), priced `max(minimum, per
    site x sites)` on today's PBN site count. Choosing another level replaces the current one and
    credits its unused days to the account. Staff organizations are not charged. Refusals
    (`details[].code`): `pbn_boost_unknown_level`, `pbn_boost_no_pbn_line`, `pbn_boost_same_level`.
    `PAYMENT_METHOD_REQUIRED` means no payment method is on file and nothing was charged. **Paying in
    place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.
    Requires `billing.payment.manage`.

    Args:
        body (PbnBoostChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbnBoostPurchase]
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
    body: PbnBoostChoose,
) -> Error | PbnBoostPurchase | None:
    """Choose or change the account's PBN Performance Boost level.

     Buys the level through the ordinary add-on purchase (charge, tax, invoice), priced `max(minimum, per
    site x sites)` on today's PBN site count. Choosing another level replaces the current one and
    credits its unused days to the account. Staff organizations are not charged. Refusals
    (`details[].code`): `pbn_boost_unknown_level`, `pbn_boost_no_pbn_line`, `pbn_boost_same_level`.
    `PAYMENT_METHOD_REQUIRED` means no payment method is on file and nothing was charged. **Paying in
    place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.
    Requires `billing.payment.manage`.

    Args:
        body (PbnBoostChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbnBoostPurchase
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PbnBoostChoose,
) -> Response[Error | PbnBoostPurchase]:
    """Choose or change the account's PBN Performance Boost level.

     Buys the level through the ordinary add-on purchase (charge, tax, invoice), priced `max(minimum, per
    site x sites)` on today's PBN site count. Choosing another level replaces the current one and
    credits its unused days to the account. Staff organizations are not charged. Refusals
    (`details[].code`): `pbn_boost_unknown_level`, `pbn_boost_no_pbn_line`, `pbn_boost_same_level`.
    `PAYMENT_METHOD_REQUIRED` means no payment method is on file and nothing was charged. **Paying in
    place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.
    Requires `billing.payment.manage`.

    Args:
        body (PbnBoostChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PbnBoostPurchase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PbnBoostChoose,
) -> Error | PbnBoostPurchase | None:
    """Choose or change the account's PBN Performance Boost level.

     Buys the level through the ordinary add-on purchase (charge, tax, invoice), priced `max(minimum, per
    site x sites)` on today's PBN site count. Choosing another level replaces the current one and
    credits its unused days to the account. Staff organizations are not charged. Refusals
    (`details[].code`): `pbn_boost_unknown_level`, `pbn_boost_no_pbn_line`, `pbn_boost_same_level`.
    `PAYMENT_METHOD_REQUIRED` means no payment method is on file and nothing was charged. **Paying in
    place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.
    Requires `billing.payment.manage`.

    Args:
        body (PbnBoostChoose):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PbnBoostPurchase
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
