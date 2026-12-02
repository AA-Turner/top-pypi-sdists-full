from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prepay_quote import PrepayQuote
from ...types import UNSET, Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    periods: int,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["periods"] = periods

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/subscriptions/{subscription_id}/prepay-quote".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PrepayQuote | None:
    if response.status_code == 200:
        response_200 = PrepayQuote.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | PrepayQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    periods: int,
) -> Response[Error | PrepayQuote]:
    """Price paying for several billing periods at once.

     What N more whole billing periods would cost, and the date the subscription would then run to.
    **Takes no money and creates no row**, so a slider can be moved without minting an order per
    keystroke.

    The price is the **captured** per-period price multiplied — never re-derived from the catalogue. A
    live subscriber keeps the price they were sold (docs/05 §1), so a customer on a legacy or discounted
    rate is not silently re-priced for choosing to pay early.

    ⛔ It makes **no claim about the customer's balance**. Funds are read once, at charge time. A quote
    that asserted "you have enough" would be quoting a number that can change before the customer
    presses the button — including by a downgrade crediting their account.

    Requires `billing.payment.manage`. `404` for a subscription in another tenant as well as for one
    that does not exist. `422` when the subscription cannot be prepaid — it has ended, it is comped, it
    is free, or it is on the PayPal rail — with a `code` in the error details naming which.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        periods (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrepayQuote]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        periods=periods,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    periods: int,
) -> Error | PrepayQuote | None:
    """Price paying for several billing periods at once.

     What N more whole billing periods would cost, and the date the subscription would then run to.
    **Takes no money and creates no row**, so a slider can be moved without minting an order per
    keystroke.

    The price is the **captured** per-period price multiplied — never re-derived from the catalogue. A
    live subscriber keeps the price they were sold (docs/05 §1), so a customer on a legacy or discounted
    rate is not silently re-priced for choosing to pay early.

    ⛔ It makes **no claim about the customer's balance**. Funds are read once, at charge time. A quote
    that asserted "you have enough" would be quoting a number that can change before the customer
    presses the button — including by a downgrade crediting their account.

    Requires `billing.payment.manage`. `404` for a subscription in another tenant as well as for one
    that does not exist. `422` when the subscription cannot be prepaid — it has ended, it is comped, it
    is free, or it is on the PayPal rail — with a `code` in the error details naming which.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        periods (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrepayQuote
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
        periods=periods,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    periods: int,
) -> Response[Error | PrepayQuote]:
    """Price paying for several billing periods at once.

     What N more whole billing periods would cost, and the date the subscription would then run to.
    **Takes no money and creates no row**, so a slider can be moved without minting an order per
    keystroke.

    The price is the **captured** per-period price multiplied — never re-derived from the catalogue. A
    live subscriber keeps the price they were sold (docs/05 §1), so a customer on a legacy or discounted
    rate is not silently re-priced for choosing to pay early.

    ⛔ It makes **no claim about the customer's balance**. Funds are read once, at charge time. A quote
    that asserted "you have enough" would be quoting a number that can change before the customer
    presses the button — including by a downgrade crediting their account.

    Requires `billing.payment.manage`. `404` for a subscription in another tenant as well as for one
    that does not exist. `422` when the subscription cannot be prepaid — it has ended, it is comped, it
    is free, or it is on the PayPal rail — with a `code` in the error details naming which.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        periods (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PrepayQuote]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        periods=periods,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    periods: int,
) -> Error | PrepayQuote | None:
    """Price paying for several billing periods at once.

     What N more whole billing periods would cost, and the date the subscription would then run to.
    **Takes no money and creates no row**, so a slider can be moved without minting an order per
    keystroke.

    The price is the **captured** per-period price multiplied — never re-derived from the catalogue. A
    live subscriber keeps the price they were sold (docs/05 §1), so a customer on a legacy or discounted
    rate is not silently re-priced for choosing to pay early.

    ⛔ It makes **no claim about the customer's balance**. Funds are read once, at charge time. A quote
    that asserted "you have enough" would be quoting a number that can change before the customer
    presses the button — including by a downgrade crediting their account.

    Requires `billing.payment.manage`. `404` for a subscription in another tenant as well as for one
    that does not exist. `422` when the subscription cannot be prepaid — it has ended, it is comped, it
    is free, or it is on the PayPal rail — with a `code` in the error details naming which.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        periods (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PrepayQuote
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            periods=periods,
        )
    ).parsed
