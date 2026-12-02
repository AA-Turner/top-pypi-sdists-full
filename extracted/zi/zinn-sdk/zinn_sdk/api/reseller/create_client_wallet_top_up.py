from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_wallet_top_up import ClientWalletTopUp
from ...models.client_wallet_top_up_create import ClientWalletTopUpCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ClientWalletTopUpCreate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wallet/top-ups",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientWalletTopUp | Error | None:
    if response.status_code == 201:
        response_201 = ClientWalletTopUp.from_dict(response.json())

        return response_201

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
) -> Response[ClientWalletTopUp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletTopUpCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Add credit to your balance.

     Charged on **your provider's own** payment account when you are a reseller's client, and on Zinn®'s
    when you buy directly. The credit is written when the payment **captures**: a crypto invoice
    awaiting confirmation (`pending`), a card awaiting 3-D Secure or a PayPal payment awaiting your
    approval at `action_url` (`requires_action`) returns 201 with that status and **no** balance change,
    because the money has not arrived. An approved PayPal top-up is captured and credited when the buyer
    returns (`POST /v1/wallet/top-ups/{topUpId}/paypal/capture`) or when PayPal reports the approval,
    whichever comes first, and only once. 422 when your provider has not finished connecting a payment
    account — the charge is refused rather than settled somewhere else. 422 `PAYMENT_METHOD_REQUIRED`
    (refusal `refusal.wallet.topUpPaymentStep`) when a card top-up is bought from Zinn® with no saved
    card: nothing is written and no gateway is asked. Show the customer a choice of card, PayPal or
    crypto for the same amount, then repeat the request on the chosen `gateway` (1108#13).

    ⚖️ **Credit bought from Zinn® is never refundable, including on account closure, and never expires**
    (owner ruling 2026-08-22). Call `GET /v1/wallet/top-ups/estimate` first and show the customer what
    they will receive. ⚖️ We absorb the top-up fee on every rail (owner ruling 2026-11-21, "top up 50,
    get 50"): a top-up paid in full credits the full amount; a crypto invoice paid only in part credits
    what was sent. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletTopUpCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletTopUpCreate,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Add credit to your balance.

     Charged on **your provider's own** payment account when you are a reseller's client, and on Zinn®'s
    when you buy directly. The credit is written when the payment **captures**: a crypto invoice
    awaiting confirmation (`pending`), a card awaiting 3-D Secure or a PayPal payment awaiting your
    approval at `action_url` (`requires_action`) returns 201 with that status and **no** balance change,
    because the money has not arrived. An approved PayPal top-up is captured and credited when the buyer
    returns (`POST /v1/wallet/top-ups/{topUpId}/paypal/capture`) or when PayPal reports the approval,
    whichever comes first, and only once. 422 when your provider has not finished connecting a payment
    account — the charge is refused rather than settled somewhere else. 422 `PAYMENT_METHOD_REQUIRED`
    (refusal `refusal.wallet.topUpPaymentStep`) when a card top-up is bought from Zinn® with no saved
    card: nothing is written and no gateway is asked. Show the customer a choice of card, PayPal or
    crypto for the same amount, then repeat the request on the chosen `gateway` (1108#13).

    ⚖️ **Credit bought from Zinn® is never refundable, including on account closure, and never expires**
    (owner ruling 2026-08-22). Call `GET /v1/wallet/top-ups/estimate` first and show the customer what
    they will receive. ⚖️ We absorb the top-up fee on every rail (owner ruling 2026-11-21, "top up 50,
    get 50"): a top-up paid in full credits the full amount; a crypto invoice paid only in part credits
    what was sent. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletTopUpCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletTopUpCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Add credit to your balance.

     Charged on **your provider's own** payment account when you are a reseller's client, and on Zinn®'s
    when you buy directly. The credit is written when the payment **captures**: a crypto invoice
    awaiting confirmation (`pending`), a card awaiting 3-D Secure or a PayPal payment awaiting your
    approval at `action_url` (`requires_action`) returns 201 with that status and **no** balance change,
    because the money has not arrived. An approved PayPal top-up is captured and credited when the buyer
    returns (`POST /v1/wallet/top-ups/{topUpId}/paypal/capture`) or when PayPal reports the approval,
    whichever comes first, and only once. 422 when your provider has not finished connecting a payment
    account — the charge is refused rather than settled somewhere else. 422 `PAYMENT_METHOD_REQUIRED`
    (refusal `refusal.wallet.topUpPaymentStep`) when a card top-up is bought from Zinn® with no saved
    card: nothing is written and no gateway is asked. Show the customer a choice of card, PayPal or
    crypto for the same amount, then repeat the request on the chosen `gateway` (1108#13).

    ⚖️ **Credit bought from Zinn® is never refundable, including on account closure, and never expires**
    (owner ruling 2026-08-22). Call `GET /v1/wallet/top-ups/estimate` first and show the customer what
    they will receive. ⚖️ We absorb the top-up fee on every rail (owner ruling 2026-11-21, "top up 50,
    get 50"): a top-up paid in full credits the full amount; a crypto invoice paid only in part credits
    what was sent. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletTopUpCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletTopUpCreate,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Add credit to your balance.

     Charged on **your provider's own** payment account when you are a reseller's client, and on Zinn®'s
    when you buy directly. The credit is written when the payment **captures**: a crypto invoice
    awaiting confirmation (`pending`), a card awaiting 3-D Secure or a PayPal payment awaiting your
    approval at `action_url` (`requires_action`) returns 201 with that status and **no** balance change,
    because the money has not arrived. An approved PayPal top-up is captured and credited when the buyer
    returns (`POST /v1/wallet/top-ups/{topUpId}/paypal/capture`) or when PayPal reports the approval,
    whichever comes first, and only once. 422 when your provider has not finished connecting a payment
    account — the charge is refused rather than settled somewhere else. 422 `PAYMENT_METHOD_REQUIRED`
    (refusal `refusal.wallet.topUpPaymentStep`) when a card top-up is bought from Zinn® with no saved
    card: nothing is written and no gateway is asked. Show the customer a choice of card, PayPal or
    crypto for the same amount, then repeat the request on the chosen `gateway` (1108#13).

    ⚖️ **Credit bought from Zinn® is never refundable, including on account closure, and never expires**
    (owner ruling 2026-08-22). Call `GET /v1/wallet/top-ups/estimate` first and show the customer what
    they will receive. ⚖️ We absorb the top-up fee on every rail (owner ruling 2026-11-21, "top up 50,
    get 50"): a top-up paid in full credits the full amount; a crypto invoice paid only in part credits
    what was sent. Requires `billing.payment.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletTopUpCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
