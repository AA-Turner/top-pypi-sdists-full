from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crypto_auto_renew_request import CryptoAutoRenewRequest
from ...models.crypto_auto_renew_state import CryptoAutoRenewState
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    subscription_id: UUID,
    *,
    body: CryptoAutoRenewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/subscriptions/{subscription_id}/crypto-auto-renew".format(
            subscription_id=quote(str(subscription_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CryptoAutoRenewState | Error | None:
    if response.status_code == 200:
        response_200 = CryptoAutoRenewState.from_dict(response.json())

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
) -> Response[CryptoAutoRenewState | Error]:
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
    body: CryptoAutoRenewRequest,
) -> Response[CryptoAutoRenewState | Error]:
    """Turn crypto auto-renew on or off for this subscription.

     **On**: the subscription keeps renewing on the engine's own clock (the renewal invoice, its tax and
    the reminder ladder are unchanged), and at the first renewal that needs paying NOWPayments starts
    e-mailing a payment link for the renewal amount **including tax**. What the customer pays is
    credited to the account and settles the renewal invoice. ⛔ A subscription on crypto auto-renew is
    **never** charged on a stored card or PayPal — paying the link is the payment. Turning it on also
    turns renewal on.

    **Off**: NOWPayments is told to stop first; the next renewal is invoiced as usual. Turning renewal
    off, moving to PayPal billing or cancelling also turns this off.

    `email` defaults to the billing e-mail. Requires `billing.payment.manage`. `422` carries a `code`:
    `CRYPTO_AUTO_RENEW_UNAVAILABLE` (switch off or no login), `CRYPTO_AUTO_RENEW_NOT_OFFERED` (the
    account's market row withholds crypto renewals; refusal `refusal.billing.cryptoNotOffered`),
    `CRYPTO_AUTO_RENEW_OTHER_RAIL`, `CRYPTO_AUTO_RENEW_NOT_LIVE`, `CRYPTO_AUTO_RENEW_NOT_BILLABLE` or
    `CRYPTO_AUTO_RENEW_EMAIL`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CryptoAutoRenewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewState | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CryptoAutoRenewRequest,
) -> CryptoAutoRenewState | Error | None:
    """Turn crypto auto-renew on or off for this subscription.

     **On**: the subscription keeps renewing on the engine's own clock (the renewal invoice, its tax and
    the reminder ladder are unchanged), and at the first renewal that needs paying NOWPayments starts
    e-mailing a payment link for the renewal amount **including tax**. What the customer pays is
    credited to the account and settles the renewal invoice. ⛔ A subscription on crypto auto-renew is
    **never** charged on a stored card or PayPal — paying the link is the payment. Turning it on also
    turns renewal on.

    **Off**: NOWPayments is told to stop first; the next renewal is invoiced as usual. Turning renewal
    off, moving to PayPal billing or cancelling also turns this off.

    `email` defaults to the billing e-mail. Requires `billing.payment.manage`. `422` carries a `code`:
    `CRYPTO_AUTO_RENEW_UNAVAILABLE` (switch off or no login), `CRYPTO_AUTO_RENEW_NOT_OFFERED` (the
    account's market row withholds crypto renewals; refusal `refusal.billing.cryptoNotOffered`),
    `CRYPTO_AUTO_RENEW_OTHER_RAIL`, `CRYPTO_AUTO_RENEW_NOT_LIVE`, `CRYPTO_AUTO_RENEW_NOT_BILLABLE` or
    `CRYPTO_AUTO_RENEW_EMAIL`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CryptoAutoRenewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewState | Error
    """

    return sync_detailed(
        subscription_id=subscription_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CryptoAutoRenewRequest,
) -> Response[CryptoAutoRenewState | Error]:
    """Turn crypto auto-renew on or off for this subscription.

     **On**: the subscription keeps renewing on the engine's own clock (the renewal invoice, its tax and
    the reminder ladder are unchanged), and at the first renewal that needs paying NOWPayments starts
    e-mailing a payment link for the renewal amount **including tax**. What the customer pays is
    credited to the account and settles the renewal invoice. ⛔ A subscription on crypto auto-renew is
    **never** charged on a stored card or PayPal — paying the link is the payment. Turning it on also
    turns renewal on.

    **Off**: NOWPayments is told to stop first; the next renewal is invoiced as usual. Turning renewal
    off, moving to PayPal billing or cancelling also turns this off.

    `email` defaults to the billing e-mail. Requires `billing.payment.manage`. `422` carries a `code`:
    `CRYPTO_AUTO_RENEW_UNAVAILABLE` (switch off or no login), `CRYPTO_AUTO_RENEW_NOT_OFFERED` (the
    account's market row withholds crypto renewals; refusal `refusal.billing.cryptoNotOffered`),
    `CRYPTO_AUTO_RENEW_OTHER_RAIL`, `CRYPTO_AUTO_RENEW_NOT_LIVE`, `CRYPTO_AUTO_RENEW_NOT_BILLABLE` or
    `CRYPTO_AUTO_RENEW_EMAIL`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CryptoAutoRenewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CryptoAutoRenewState | Error]
    """

    kwargs = _get_kwargs(
        subscription_id=subscription_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    subscription_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CryptoAutoRenewRequest,
) -> CryptoAutoRenewState | Error | None:
    """Turn crypto auto-renew on or off for this subscription.

     **On**: the subscription keeps renewing on the engine's own clock (the renewal invoice, its tax and
    the reminder ladder are unchanged), and at the first renewal that needs paying NOWPayments starts
    e-mailing a payment link for the renewal amount **including tax**. What the customer pays is
    credited to the account and settles the renewal invoice. ⛔ A subscription on crypto auto-renew is
    **never** charged on a stored card or PayPal — paying the link is the payment. Turning it on also
    turns renewal on.

    **Off**: NOWPayments is told to stop first; the next renewal is invoiced as usual. Turning renewal
    off, moving to PayPal billing or cancelling also turns this off.

    `email` defaults to the billing e-mail. Requires `billing.payment.manage`. `422` carries a `code`:
    `CRYPTO_AUTO_RENEW_UNAVAILABLE` (switch off or no login), `CRYPTO_AUTO_RENEW_NOT_OFFERED` (the
    account's market row withholds crypto renewals; refusal `refusal.billing.cryptoNotOffered`),
    `CRYPTO_AUTO_RENEW_OTHER_RAIL`, `CRYPTO_AUTO_RENEW_NOT_LIVE`, `CRYPTO_AUTO_RENEW_NOT_BILLABLE` or
    `CRYPTO_AUTO_RENEW_EMAIL`.

    Args:
        subscription_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CryptoAutoRenewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CryptoAutoRenewState | Error
    """

    return (
        await asyncio_detailed(
            subscription_id=subscription_id,
            client=client,
            body=body,
        )
    ).parsed
