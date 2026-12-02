from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_card_payment_start import OrderCardPaymentStart
from ...models.start_order_card_payment_body import StartOrderCardPaymentBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    body: StartOrderCardPaymentBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/card-payment".format(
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
) -> Error | OrderCardPaymentStart | None:
    if response.status_code == 200:
        response_200 = OrderCardPaymentStart.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | OrderCardPaymentStart]:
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
    body: StartOrderCardPaymentBody | Unset = UNSET,
) -> Response[Error | OrderCardPaymentStart]:
    """Open a card payment the customer's browser confirms.

     CARDAUTH (DAY-0434). Opens ONE card payment per order at the processor, for the browser to confirm
    with the processor's library, so a 3-D Secure challenge opens in the page. Calling it again while
    that payment is open returns the same one. The amount is computed here from the order, never from
    the request.

    Account credit pays first, exactly as on `payOrder`: the card is asked only for the remainder, and
    the credit is drawn only when the card part is confirmed captured, so an abandoned or failed
    challenge costs no credit. When credit pays the whole order no card payment is opened and `status`
    is `covered_by_credit`: settle with `payOrder`.

    The card is kept for renewals only when `save_card` is true AND the account's market lets a card
    renew unattended (`CardReuseOffer.shown`); otherwise it pays once. The pay step starts with "Renew
    automatically" ticked (owner, 2026-11-21). After a `payment_failed` with `recurring_refused`,
    opening again with `save_card` false cancels the declined card-keeping payment and opens a one-time
    one.

    Opens are limited per organisation and per order (each one reads the processor); over the limit the
    answer is `429` with `Retry-After`. A repeated call for the same order within the limit returns the
    same open payment.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartOrderCardPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCardPaymentStart]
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
    body: StartOrderCardPaymentBody | Unset = UNSET,
) -> Error | OrderCardPaymentStart | None:
    """Open a card payment the customer's browser confirms.

     CARDAUTH (DAY-0434). Opens ONE card payment per order at the processor, for the browser to confirm
    with the processor's library, so a 3-D Secure challenge opens in the page. Calling it again while
    that payment is open returns the same one. The amount is computed here from the order, never from
    the request.

    Account credit pays first, exactly as on `payOrder`: the card is asked only for the remainder, and
    the credit is drawn only when the card part is confirmed captured, so an abandoned or failed
    challenge costs no credit. When credit pays the whole order no card payment is opened and `status`
    is `covered_by_credit`: settle with `payOrder`.

    The card is kept for renewals only when `save_card` is true AND the account's market lets a card
    renew unattended (`CardReuseOffer.shown`); otherwise it pays once. The pay step starts with "Renew
    automatically" ticked (owner, 2026-11-21). After a `payment_failed` with `recurring_refused`,
    opening again with `save_card` false cancels the declined card-keeping payment and opens a one-time
    one.

    Opens are limited per organisation and per order (each one reads the processor); over the limit the
    answer is `429` with `Retry-After`. A repeated call for the same order within the limit returns the
    same open payment.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartOrderCardPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCardPaymentStart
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
    body: StartOrderCardPaymentBody | Unset = UNSET,
) -> Response[Error | OrderCardPaymentStart]:
    """Open a card payment the customer's browser confirms.

     CARDAUTH (DAY-0434). Opens ONE card payment per order at the processor, for the browser to confirm
    with the processor's library, so a 3-D Secure challenge opens in the page. Calling it again while
    that payment is open returns the same one. The amount is computed here from the order, never from
    the request.

    Account credit pays first, exactly as on `payOrder`: the card is asked only for the remainder, and
    the credit is drawn only when the card part is confirmed captured, so an abandoned or failed
    challenge costs no credit. When credit pays the whole order no card payment is opened and `status`
    is `covered_by_credit`: settle with `payOrder`.

    The card is kept for renewals only when `save_card` is true AND the account's market lets a card
    renew unattended (`CardReuseOffer.shown`); otherwise it pays once. The pay step starts with "Renew
    automatically" ticked (owner, 2026-11-21). After a `payment_failed` with `recurring_refused`,
    opening again with `save_card` false cancels the declined card-keeping payment and opens a one-time
    one.

    Opens are limited per organisation and per order (each one reads the processor); over the limit the
    answer is `429` with `Retry-After`. A repeated call for the same order within the limit returns the
    same open payment.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartOrderCardPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderCardPaymentStart]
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
    body: StartOrderCardPaymentBody | Unset = UNSET,
) -> Error | OrderCardPaymentStart | None:
    """Open a card payment the customer's browser confirms.

     CARDAUTH (DAY-0434). Opens ONE card payment per order at the processor, for the browser to confirm
    with the processor's library, so a 3-D Secure challenge opens in the page. Calling it again while
    that payment is open returns the same one. The amount is computed here from the order, never from
    the request.

    Account credit pays first, exactly as on `payOrder`: the card is asked only for the remainder, and
    the credit is drawn only when the card part is confirmed captured, so an abandoned or failed
    challenge costs no credit. When credit pays the whole order no card payment is opened and `status`
    is `covered_by_credit`: settle with `payOrder`.

    The card is kept for renewals only when `save_card` is true AND the account's market lets a card
    renew unattended (`CardReuseOffer.shown`); otherwise it pays once. The pay step starts with "Renew
    automatically" ticked (owner, 2026-11-21). After a `payment_failed` with `recurring_refused`,
    opening again with `save_card` false cancels the declined card-keeping payment and opens a one-time
    one.

    Opens are limited per organisation and per order (each one reads the processor); over the limit the
    answer is `429` with `Retry-After`. A repeated call for the same order within the limit returns the
    same open payment.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (StartOrderCardPaymentBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderCardPaymentStart
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
