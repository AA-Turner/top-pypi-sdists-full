from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.pay_pal_mandate_setup import PayPalMandateSetup
from ...models.payment_method_setup_request import PaymentMethodSetupRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/payment-methods/paypal",
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PayPalMandateSetup | None:
    if response.status_code == 201:
        response_201 = PayPalMandateSetup.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | PayPalMandateSetup]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Response[Error | PayPalMandateSetup]:
    """Begin saving a PayPal account as a payment method.

     Opens a PayPal vault setup token and returns the `approval_url` the buyer must visit to consent.
    **No payment method is created by this call** — a mandate is consent, and the row is written only
    once PayPal confirms it, either through `POST /v1/payment-methods/paypal/confirm` when the buyer
    returns or through PayPal's own `VAULT.PAYMENT-TOKEN.CREATED` webhook (ADR 0011 §3). Requires
    `billing.payment.manage` in the target organization.

    A saved PayPal mandate is chargeable off-session, so it may be nominated as the account's `primary`
    **or** its `backup` — including as the backup behind a card primary, which the platform charges on
    PayPal's rail when the card declines.

    **Currently closed to new saves (D4a, 2026-11-23).** This call answers `409` with code
    `PAYPAL_VAULT_SAVE_CLOSED` before PayPal is contacted, so no setup token is opened. To pay a plan
    with PayPal, approve that plan's PayPal subscription (`How this renews` on the billing page). PayPal
    mandates already saved keep working: `POST /v1/payment-methods/paypal/confirm`, the vault webhook
    and off-session charges are unchanged.

    **Withheld by the account's market (DAY-0039).** Where the account's market row sets
    `paypal_auto_renew_offer` to `not_offered`, this call answers `422` with detail code
    `PAYPAL_NOT_OFFERED` (refusal `refusal.billing.paypalNotOffered`), checked before the closure above
    and before PayPal is contacted: no new PayPal start of any kind is offered there.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PayPalMandateSetup]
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
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Error | PayPalMandateSetup | None:
    """Begin saving a PayPal account as a payment method.

     Opens a PayPal vault setup token and returns the `approval_url` the buyer must visit to consent.
    **No payment method is created by this call** — a mandate is consent, and the row is written only
    once PayPal confirms it, either through `POST /v1/payment-methods/paypal/confirm` when the buyer
    returns or through PayPal's own `VAULT.PAYMENT-TOKEN.CREATED` webhook (ADR 0011 §3). Requires
    `billing.payment.manage` in the target organization.

    A saved PayPal mandate is chargeable off-session, so it may be nominated as the account's `primary`
    **or** its `backup` — including as the backup behind a card primary, which the platform charges on
    PayPal's rail when the card declines.

    **Currently closed to new saves (D4a, 2026-11-23).** This call answers `409` with code
    `PAYPAL_VAULT_SAVE_CLOSED` before PayPal is contacted, so no setup token is opened. To pay a plan
    with PayPal, approve that plan's PayPal subscription (`How this renews` on the billing page). PayPal
    mandates already saved keep working: `POST /v1/payment-methods/paypal/confirm`, the vault webhook
    and off-session charges are unchanged.

    **Withheld by the account's market (DAY-0039).** Where the account's market row sets
    `paypal_auto_renew_offer` to `not_offered`, this call answers `422` with detail code
    `PAYPAL_NOT_OFFERED` (refusal `refusal.billing.paypalNotOffered`), checked before the closure above
    and before PayPal is contacted: no new PayPal start of any kind is offered there.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PayPalMandateSetup
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Response[Error | PayPalMandateSetup]:
    """Begin saving a PayPal account as a payment method.

     Opens a PayPal vault setup token and returns the `approval_url` the buyer must visit to consent.
    **No payment method is created by this call** — a mandate is consent, and the row is written only
    once PayPal confirms it, either through `POST /v1/payment-methods/paypal/confirm` when the buyer
    returns or through PayPal's own `VAULT.PAYMENT-TOKEN.CREATED` webhook (ADR 0011 §3). Requires
    `billing.payment.manage` in the target organization.

    A saved PayPal mandate is chargeable off-session, so it may be nominated as the account's `primary`
    **or** its `backup` — including as the backup behind a card primary, which the platform charges on
    PayPal's rail when the card declines.

    **Currently closed to new saves (D4a, 2026-11-23).** This call answers `409` with code
    `PAYPAL_VAULT_SAVE_CLOSED` before PayPal is contacted, so no setup token is opened. To pay a plan
    with PayPal, approve that plan's PayPal subscription (`How this renews` on the billing page). PayPal
    mandates already saved keep working: `POST /v1/payment-methods/paypal/confirm`, the vault webhook
    and off-session charges are unchanged.

    **Withheld by the account's market (DAY-0039).** Where the account's market row sets
    `paypal_auto_renew_offer` to `not_offered`, this call answers `422` with detail code
    `PAYPAL_NOT_OFFERED` (refusal `refusal.billing.paypalNotOffered`), checked before the closure above
    and before PayPal is contacted: no new PayPal start of any kind is offered there.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PayPalMandateSetup]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentMethodSetupRequest | Unset = UNSET,
) -> Error | PayPalMandateSetup | None:
    """Begin saving a PayPal account as a payment method.

     Opens a PayPal vault setup token and returns the `approval_url` the buyer must visit to consent.
    **No payment method is created by this call** — a mandate is consent, and the row is written only
    once PayPal confirms it, either through `POST /v1/payment-methods/paypal/confirm` when the buyer
    returns or through PayPal's own `VAULT.PAYMENT-TOKEN.CREATED` webhook (ADR 0011 §3). Requires
    `billing.payment.manage` in the target organization.

    A saved PayPal mandate is chargeable off-session, so it may be nominated as the account's `primary`
    **or** its `backup` — including as the backup behind a card primary, which the platform charges on
    PayPal's rail when the card declines.

    **Currently closed to new saves (D4a, 2026-11-23).** This call answers `409` with code
    `PAYPAL_VAULT_SAVE_CLOSED` before PayPal is contacted, so no setup token is opened. To pay a plan
    with PayPal, approve that plan's PayPal subscription (`How this renews` on the billing page). PayPal
    mandates already saved keep working: `POST /v1/payment-methods/paypal/confirm`, the vault webhook
    and off-session charges are unchanged.

    **Withheld by the account's market (DAY-0039).** Where the account's market row sets
    `paypal_auto_renew_offer` to `not_offered`, this call answers `422` with detail code
    `PAYPAL_NOT_OFFERED` (refusal `refusal.billing.paypalNotOffered`), checked before the closure above
    and before PayPal is contacted: no new PayPal start of any kind is offered there.

    Args:
        body (PaymentMethodSetupRequest | Unset): Optional target organization; defaults to the
            caller's own.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PayPalMandateSetup
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
