from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_options import PaymentOptions
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/payment-options",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PaymentOptions | None:
    if response.status_code == 200:
        response_200 = PaymentOptions.from_dict(response.json())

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
) -> Response[Error | PaymentOptions]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PaymentOptions]:
    """The payment rails a purchase in this currency may be settled on.

     What the **checkout** screen offers before anything is bought, so a customer picks how to pay
    instead of discovering after the fact that only a card was tried.

    Filtered exactly as `getOrderPaymentOptions` is, by the same function: a rail the operator has
    switched off is absent; a rail that cannot present `currency` is absent (PayPal presents 24
    currencies and Indonesian rupiah is not among them); and a reseller's client receives exactly one
    entry — their reseller's connected gateway — because that is the only merchant account their money
    may land in.

    A customer who is suspended or overdue is deliberately **not** filtered: paying us is how an account
    stops being suspended.

    `checkoutCart` refuses any `gateway` that is not in this list, so the picker and the charge path
    read one source.

    Args:
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md
            §2.8). Example: USD.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentOptions]
    """

    kwargs = _get_kwargs(
        currency=currency,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentOptions | None:
    """The payment rails a purchase in this currency may be settled on.

     What the **checkout** screen offers before anything is bought, so a customer picks how to pay
    instead of discovering after the fact that only a card was tried.

    Filtered exactly as `getOrderPaymentOptions` is, by the same function: a rail the operator has
    switched off is absent; a rail that cannot present `currency` is absent (PayPal presents 24
    currencies and Indonesian rupiah is not among them); and a reseller's client receives exactly one
    entry — their reseller's connected gateway — because that is the only merchant account their money
    may land in.

    A customer who is suspended or overdue is deliberately **not** filtered: paying us is how an account
    stops being suspended.

    `checkoutCart` refuses any `gateway` that is not in this list, so the picker and the charge path
    read one source.

    Args:
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md
            §2.8). Example: USD.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentOptions
    """

    return sync_detailed(
        client=client,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PaymentOptions]:
    """The payment rails a purchase in this currency may be settled on.

     What the **checkout** screen offers before anything is bought, so a customer picks how to pay
    instead of discovering after the fact that only a card was tried.

    Filtered exactly as `getOrderPaymentOptions` is, by the same function: a rail the operator has
    switched off is absent; a rail that cannot present `currency` is absent (PayPal presents 24
    currencies and Indonesian rupiah is not among them); and a reseller's client receives exactly one
    entry — their reseller's connected gateway — because that is the only merchant account their money
    may land in.

    A customer who is suspended or overdue is deliberately **not** filtered: paying us is how an account
    stops being suspended.

    `checkoutCart` refuses any `gateway` that is not in this list, so the picker and the charge path
    read one source.

    Args:
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md
            §2.8). Example: USD.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentOptions]
    """

    kwargs = _get_kwargs(
        currency=currency,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentOptions | None:
    """The payment rails a purchase in this currency may be settled on.

     What the **checkout** screen offers before anything is bought, so a customer picks how to pay
    instead of discovering after the fact that only a card was tried.

    Filtered exactly as `getOrderPaymentOptions` is, by the same function: a rail the operator has
    switched off is absent; a rail that cannot present `currency` is absent (PayPal presents 24
    currencies and Indonesian rupiah is not among them); and a reseller's client receives exactly one
    entry — their reseller's connected gateway — because that is the only merchant account their money
    may land in.

    A customer who is suspended or overdue is deliberately **not** filtered: paying us is how an account
    stops being suspended.

    `checkoutCart` refuses any `gateway` that is not in this list, so the picker and the charge path
    read one source.

    Args:
        currency (str): ISO 4217 currency code (money is minor units + this code — CLAUDE.md
            §2.8). Example: USD.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentOptions
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
