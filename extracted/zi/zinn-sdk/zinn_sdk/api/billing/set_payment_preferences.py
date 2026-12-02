from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.payment_preferences import PaymentPreferences
from ...models.payment_preferences_update import PaymentPreferencesUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PaymentPreferencesUpdate,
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
        "method": "put",
        "url": "/v1/billing/payment-preferences",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PaymentPreferences | None:
    if response.status_code == 200:
        response_200 = PaymentPreferences.from_dict(response.json())

        return response_200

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PaymentPreferences]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentPreferencesUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PaymentPreferences]:
    """Elect (or stop) paying by crypto, or store the card-reuse preference.

     Either field may be sent alone (ONEPAY-A): `card_reuse_default` stores the account's preference
    between paying once and saving the card. Stored only: no card payment reads it yet, so it changes
    nothing about what is charged or kept. Requires `billing.payment.manage` — the same key that gates
    adding and removing a payment method, because this **is** a payment-method decision. ⛔ Not
    `billing.invoice.manage`: it changes what we can charge, not what prints on an invoice.

    Turning crypto **off** answers `409` when it is currently the only way the account can be charged
    and something is still going to charge it. The floor is on the resulting **state**, not on one of
    the two actions that can breach it — otherwise a customer could satisfy it with crypto, delete their
    last card, then switch crypto off.

    Turning crypto **on** answers `422` (refusal `refusal.billing.cryptoNotOffered`) when
    `crypto_offered` is false for the account (NOWPayments off, or the account's market row withholds
    crypto): the screen hides the Crypto tab, and the engine refuses a direct request too. An account
    already electing crypto may re-send `true`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PaymentPreferencesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentPreferences]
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
    body: PaymentPreferencesUpdate,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentPreferences | None:
    """Elect (or stop) paying by crypto, or store the card-reuse preference.

     Either field may be sent alone (ONEPAY-A): `card_reuse_default` stores the account's preference
    between paying once and saving the card. Stored only: no card payment reads it yet, so it changes
    nothing about what is charged or kept. Requires `billing.payment.manage` — the same key that gates
    adding and removing a payment method, because this **is** a payment-method decision. ⛔ Not
    `billing.invoice.manage`: it changes what we can charge, not what prints on an invoice.

    Turning crypto **off** answers `409` when it is currently the only way the account can be charged
    and something is still going to charge it. The floor is on the resulting **state**, not on one of
    the two actions that can breach it — otherwise a customer could satisfy it with crypto, delete their
    last card, then switch crypto off.

    Turning crypto **on** answers `422` (refusal `refusal.billing.cryptoNotOffered`) when
    `crypto_offered` is false for the account (NOWPayments off, or the account's market row withholds
    crypto): the screen hides the Crypto tab, and the engine refuses a direct request too. An account
    already electing crypto may re-send `true`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PaymentPreferencesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentPreferences
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PaymentPreferencesUpdate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PaymentPreferences]:
    """Elect (or stop) paying by crypto, or store the card-reuse preference.

     Either field may be sent alone (ONEPAY-A): `card_reuse_default` stores the account's preference
    between paying once and saving the card. Stored only: no card payment reads it yet, so it changes
    nothing about what is charged or kept. Requires `billing.payment.manage` — the same key that gates
    adding and removing a payment method, because this **is** a payment-method decision. ⛔ Not
    `billing.invoice.manage`: it changes what we can charge, not what prints on an invoice.

    Turning crypto **off** answers `409` when it is currently the only way the account can be charged
    and something is still going to charge it. The floor is on the resulting **state**, not on one of
    the two actions that can breach it — otherwise a customer could satisfy it with crypto, delete their
    last card, then switch crypto off.

    Turning crypto **on** answers `422` (refusal `refusal.billing.cryptoNotOffered`) when
    `crypto_offered` is false for the account (NOWPayments off, or the account's market row withholds
    crypto): the screen hides the Crypto tab, and the engine refuses a direct request too. An account
    already electing crypto may re-send `true`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PaymentPreferencesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PaymentPreferences]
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
    body: PaymentPreferencesUpdate,
    org_id: UUID | Unset = UNSET,
) -> Error | PaymentPreferences | None:
    """Elect (or stop) paying by crypto, or store the card-reuse preference.

     Either field may be sent alone (ONEPAY-A): `card_reuse_default` stores the account's preference
    between paying once and saving the card. Stored only: no card payment reads it yet, so it changes
    nothing about what is charged or kept. Requires `billing.payment.manage` — the same key that gates
    adding and removing a payment method, because this **is** a payment-method decision. ⛔ Not
    `billing.invoice.manage`: it changes what we can charge, not what prints on an invoice.

    Turning crypto **off** answers `409` when it is currently the only way the account can be charged
    and something is still going to charge it. The floor is on the resulting **state**, not on one of
    the two actions that can breach it — otherwise a customer could satisfy it with crypto, delete their
    last card, then switch crypto off.

    Turning crypto **on** answers `422` (refusal `refusal.billing.cryptoNotOffered`) when
    `crypto_offered` is false for the account (NOWPayments off, or the account's market row withholds
    crypto): the screen hides the Crypto tab, and the engine refuses a direct request too. An account
    already electing crypto may re-send `true`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PaymentPreferencesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PaymentPreferences
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
