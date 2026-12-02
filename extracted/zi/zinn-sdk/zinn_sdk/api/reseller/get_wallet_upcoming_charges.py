from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wallet_upcoming_charges import WalletUpcomingCharges
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
    horizon_days: int | Unset = 35,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params["horizon_days"] = horizon_days

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wallet/upcoming-charges",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WalletUpcomingCharges | None:
    if response.status_code == 200:
        response_200 = WalletUpcomingCharges.from_dict(response.json())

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
) -> Response[Error | WalletUpcomingCharges]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    horizon_days: int | Unset = 35,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletUpcomingCharges]:
    """Charges already committed against your Zinn® credit and Credit balance.

     ⚖️ Owner, 2026-11-13: *"show the TOTAL currently committed or recurring against the wallet (upcoming
    charges, with due dates)"*. Lists every recurring charge due within `horizon_days`: US SMS
    registration months and Zinn® Ads tracking-number months (paid from **Zinn® credit**, no card
    fallback: when short at the due date they are held and then stop), and engine-billed subscription
    renewals (paid from the **Credit balance** first, the saved card for the rest; their amount is the
    list price before tax and coupons, so `estimate` is true). The two balances are totalled separately
    and never added together; `shortfall_minor` is what each balance lacks to cover what is due. Read-
    only, no vendor call. Requires `billing.view`.

    Args:
        currency (str | Unset):
        horizon_days (int | Unset):  Default: 35.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletUpcomingCharges]
    """

    kwargs = _get_kwargs(
        currency=currency,
        horizon_days=horizon_days,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    horizon_days: int | Unset = 35,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletUpcomingCharges | None:
    """Charges already committed against your Zinn® credit and Credit balance.

     ⚖️ Owner, 2026-11-13: *"show the TOTAL currently committed or recurring against the wallet (upcoming
    charges, with due dates)"*. Lists every recurring charge due within `horizon_days`: US SMS
    registration months and Zinn® Ads tracking-number months (paid from **Zinn® credit**, no card
    fallback: when short at the due date they are held and then stop), and engine-billed subscription
    renewals (paid from the **Credit balance** first, the saved card for the rest; their amount is the
    list price before tax and coupons, so `estimate` is true). The two balances are totalled separately
    and never added together; `shortfall_minor` is what each balance lacks to cover what is due. Read-
    only, no vendor call. Requires `billing.view`.

    Args:
        currency (str | Unset):
        horizon_days (int | Unset):  Default: 35.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletUpcomingCharges
    """

    return sync_detailed(
        client=client,
        currency=currency,
        horizon_days=horizon_days,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    horizon_days: int | Unset = 35,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletUpcomingCharges]:
    """Charges already committed against your Zinn® credit and Credit balance.

     ⚖️ Owner, 2026-11-13: *"show the TOTAL currently committed or recurring against the wallet (upcoming
    charges, with due dates)"*. Lists every recurring charge due within `horizon_days`: US SMS
    registration months and Zinn® Ads tracking-number months (paid from **Zinn® credit**, no card
    fallback: when short at the due date they are held and then stop), and engine-billed subscription
    renewals (paid from the **Credit balance** first, the saved card for the rest; their amount is the
    list price before tax and coupons, so `estimate` is true). The two balances are totalled separately
    and never added together; `shortfall_minor` is what each balance lacks to cover what is due. Read-
    only, no vendor call. Requires `billing.view`.

    Args:
        currency (str | Unset):
        horizon_days (int | Unset):  Default: 35.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletUpcomingCharges]
    """

    kwargs = _get_kwargs(
        currency=currency,
        horizon_days=horizon_days,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    horizon_days: int | Unset = 35,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletUpcomingCharges | None:
    """Charges already committed against your Zinn® credit and Credit balance.

     ⚖️ Owner, 2026-11-13: *"show the TOTAL currently committed or recurring against the wallet (upcoming
    charges, with due dates)"*. Lists every recurring charge due within `horizon_days`: US SMS
    registration months and Zinn® Ads tracking-number months (paid from **Zinn® credit**, no card
    fallback: when short at the due date they are held and then stop), and engine-billed subscription
    renewals (paid from the **Credit balance** first, the saved card for the rest; their amount is the
    list price before tax and coupons, so `estimate` is true). The two balances are totalled separately
    and never added together; `shortfall_minor` is what each balance lacks to cover what is due. Read-
    only, no vendor call. Requires `billing.view`.

    Args:
        currency (str | Unset):
        horizon_days (int | Unset):  Default: 35.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletUpcomingCharges
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            horizon_days=horizon_days,
            org_id=org_id,
        )
    ).parsed
