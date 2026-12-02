from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.platform_transfer import PlatformTransfer
from ...models.platform_transfer_pay import PlatformTransferPay
from ...types import UNSET, Response, Unset


def _get_kwargs(
    transfer_id: UUID,
    *,
    body: PlatformTransferPay | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/platform-transfers/{transfer_id}/pay".format(
            transfer_id=quote(str(transfer_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PlatformTransfer | None:
    if response.status_code == 200:
        response_200 = PlatformTransfer.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PlatformTransfer]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferPay | Unset = UNSET,
) -> Response[Error | PlatformTransfer]:
    """Pay for a transfer and queue it for a specialist.

     Charges the quoted price through the extras rails — wallet first, then the gateway — and sets the
    SLA. The transfer moves to `queued` when every intake detail is in, otherwise to `awaiting_customer`
    with `intake_missing` naming what is needed (nothing is placed with a specialist until it is
    complete). Requires `billing.payment.manage`, because it moves money; creating the draft needs only
    `billing.view`.

    A decline returns `422` and leaves the transfer in `payment_failed`; nothing is charged and the same
    transfer can be paid again with another method. An organization with **no** chargeable payment
    method gets `422` `PAYMENT_METHOD_REQUIRED` instead — nothing was presented to a gateway, so it is
    not a decline: the remedy is to choose a payment method (`getPaymentOptions` lists the rails this
    account can use) rather than to fix a card (`docs/491` §7). The transfer then stays `draft`, linked
    to the waiting purchase, and is queued the moment that order is paid.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    Args:
        transfer_id (UUID):
        body (PlatformTransferPay | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferPay | Unset = UNSET,
) -> Error | PlatformTransfer | None:
    """Pay for a transfer and queue it for a specialist.

     Charges the quoted price through the extras rails — wallet first, then the gateway — and sets the
    SLA. The transfer moves to `queued` when every intake detail is in, otherwise to `awaiting_customer`
    with `intake_missing` naming what is needed (nothing is placed with a specialist until it is
    complete). Requires `billing.payment.manage`, because it moves money; creating the draft needs only
    `billing.view`.

    A decline returns `422` and leaves the transfer in `payment_failed`; nothing is charged and the same
    transfer can be paid again with another method. An organization with **no** chargeable payment
    method gets `422` `PAYMENT_METHOD_REQUIRED` instead — nothing was presented to a gateway, so it is
    not a decline: the remedy is to choose a payment method (`getPaymentOptions` lists the rails this
    account can use) rather than to fix a card (`docs/491` §7). The transfer then stays `draft`, linked
    to the waiting purchase, and is queued the moment that order is paid.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    Args:
        transfer_id (UUID):
        body (PlatformTransferPay | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return sync_detailed(
        transfer_id=transfer_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferPay | Unset = UNSET,
) -> Response[Error | PlatformTransfer]:
    """Pay for a transfer and queue it for a specialist.

     Charges the quoted price through the extras rails — wallet first, then the gateway — and sets the
    SLA. The transfer moves to `queued` when every intake detail is in, otherwise to `awaiting_customer`
    with `intake_missing` naming what is needed (nothing is placed with a specialist until it is
    complete). Requires `billing.payment.manage`, because it moves money; creating the draft needs only
    `billing.view`.

    A decline returns `422` and leaves the transfer in `payment_failed`; nothing is charged and the same
    transfer can be paid again with another method. An organization with **no** chargeable payment
    method gets `422` `PAYMENT_METHOD_REQUIRED` instead — nothing was presented to a gateway, so it is
    not a decline: the remedy is to choose a payment method (`getPaymentOptions` lists the rails this
    account can use) rather than to fix a card (`docs/491` §7). The transfer then stays `draft`, linked
    to the waiting purchase, and is queued the moment that order is paid.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    Args:
        transfer_id (UUID):
        body (PlatformTransferPay | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PlatformTransfer]
    """

    kwargs = _get_kwargs(
        transfer_id=transfer_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    transfer_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PlatformTransferPay | Unset = UNSET,
) -> Error | PlatformTransfer | None:
    """Pay for a transfer and queue it for a specialist.

     Charges the quoted price through the extras rails — wallet first, then the gateway — and sets the
    SLA. The transfer moves to `queued` when every intake detail is in, otherwise to `awaiting_customer`
    with `intake_missing` naming what is needed (nothing is placed with a specialist until it is
    complete). Requires `billing.payment.manage`, because it moves money; creating the draft needs only
    `billing.view`.

    A decline returns `422` and leaves the transfer in `payment_failed`; nothing is charged and the same
    transfer can be paid again with another method. An organization with **no** chargeable payment
    method gets `422` `PAYMENT_METHOD_REQUIRED` instead — nothing was presented to a gateway, so it is
    not a decline: the remedy is to choose a payment method (`getPaymentOptions` lists the rails this
    account can use) rather than to fix a card (`docs/491` §7). The transfer then stays `draft`, linked
    to the waiting purchase, and is queued the moment that order is paid.

    **Paying in place (Q225).** When nothing on file can settle it, the purchase is **placed** (order
    `pending_payment`, purchase `awaiting_payment`) and NOT charged: the `422 PAYMENT_METHOD_REQUIRED`
    envelope carries `error.payment` — the order to settle on-session with `payOrder` /
    `openPayPalOrder` / `openOrderCustomerAction`, exactly as the basket checkout does. Paying it
    completes the purchase and starts fulfilment as a stored-card buy would; no order is ever recorded
    as failed for money nobody was asked for. Repeating the request within 24 hours resumes the SAME
    order (and charges it, if a payment method has been added since) rather than placing another.

    Args:
        transfer_id (UUID):
        body (PlatformTransferPay | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PlatformTransfer
    """

    return (
        await asyncio_detailed(
            transfer_id=transfer_id,
            client=client,
            body=body,
        )
    ).parsed
