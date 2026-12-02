from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wallet_settings import WalletSettings
from ...models.wallet_settings_update import WalletSettingsUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: WalletSettingsUpdate,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    params["currency"] = currency

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/wallet/settings",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WalletSettings | None:
    if response.status_code == 200:
        response_200 = WalletSettings.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | WalletSettings]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WalletSettingsUpdate,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletSettings]:
    """Set your low-balance warning and automatic top-up.

     ⚖️ Both settings are the customer's to choose — *"notificaitons when low they can set"* and *"can
    they set the wallet to auto topup before payments are due so they can be taken from the waller
    (fallback to card/paypal or whateer they have setup)"* (owner, 2026-08-22).

    The fallback in that sentence is already how checkout works: credit is spent first and the remainder
    goes to the card, so an automatic top-up that has not fired yet never blocks a payment. Switching
    automatic top-up on without an amount is a 422.

    ⭐ Saving **clears the disarm counter**. A standing instruction switches itself off after three
    consecutive failures, and a customer arriving at this screen after being told so has just fixed
    something — leaving them disarmed would mean their fix silently did nothing. Requires
    `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletSettingsUpdate): Changes to the customer's own settings. ⛔ Switching
            `auto_topup_enabled` on without an `auto_topup_amount_minor` is a 422: an armed rule with
            no amount would fire on every sweep, charge nothing and never clear its own trigger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletSettings]
    """

    kwargs = _get_kwargs(
        body=body,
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
    body: WalletSettingsUpdate,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletSettings | None:
    """Set your low-balance warning and automatic top-up.

     ⚖️ Both settings are the customer's to choose — *"notificaitons when low they can set"* and *"can
    they set the wallet to auto topup before payments are due so they can be taken from the waller
    (fallback to card/paypal or whateer they have setup)"* (owner, 2026-08-22).

    The fallback in that sentence is already how checkout works: credit is spent first and the remainder
    goes to the card, so an automatic top-up that has not fired yet never blocks a payment. Switching
    automatic top-up on without an amount is a 422.

    ⭐ Saving **clears the disarm counter**. A standing instruction switches itself off after three
    consecutive failures, and a customer arriving at this screen after being told so has just fixed
    something — leaving them disarmed would mean their fix silently did nothing. Requires
    `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletSettingsUpdate): Changes to the customer's own settings. ⛔ Switching
            `auto_topup_enabled` on without an `auto_topup_amount_minor` is a 422: an armed rule with
            no amount would fire on every sweep, charge nothing and never clear its own trigger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletSettings
    """

    return sync_detailed(
        client=client,
        body=body,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: WalletSettingsUpdate,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletSettings]:
    """Set your low-balance warning and automatic top-up.

     ⚖️ Both settings are the customer's to choose — *"notificaitons when low they can set"* and *"can
    they set the wallet to auto topup before payments are due so they can be taken from the waller
    (fallback to card/paypal or whateer they have setup)"* (owner, 2026-08-22).

    The fallback in that sentence is already how checkout works: credit is spent first and the remainder
    goes to the card, so an automatic top-up that has not fired yet never blocks a payment. Switching
    automatic top-up on without an amount is a 422.

    ⭐ Saving **clears the disarm counter**. A standing instruction switches itself off after three
    consecutive failures, and a customer arriving at this screen after being told so has just fixed
    something — leaving them disarmed would mean their fix silently did nothing. Requires
    `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletSettingsUpdate): Changes to the customer's own settings. ⛔ Switching
            `auto_topup_enabled` on without an `auto_topup_amount_minor` is a 422: an armed rule with
            no amount would fire on every sweep, charge nothing and never clear its own trigger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletSettings]
    """

    kwargs = _get_kwargs(
        body=body,
        currency=currency,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: WalletSettingsUpdate,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletSettings | None:
    """Set your low-balance warning and automatic top-up.

     ⚖️ Both settings are the customer's to choose — *"notificaitons when low they can set"* and *"can
    they set the wallet to auto topup before payments are due so they can be taken from the waller
    (fallback to card/paypal or whateer they have setup)"* (owner, 2026-08-22).

    The fallback in that sentence is already how checkout works: credit is spent first and the remainder
    goes to the card, so an automatic top-up that has not fired yet never blocks a payment. Switching
    automatic top-up on without an amount is a 422.

    ⭐ Saving **clears the disarm counter**. A standing instruction switches itself off after three
    consecutive failures, and a customer arriving at this screen after being told so has just fixed
    something — leaving them disarmed would mean their fix silently did nothing. Requires
    `billing.payment.manage`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WalletSettingsUpdate): Changes to the customer's own settings. ⛔ Switching
            `auto_topup_enabled` on without an `auto_topup_amount_minor` is a 422: an armed rule with
            no amount would fire on every sweep, charge nothing and never clear its own trigger.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletSettings
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
