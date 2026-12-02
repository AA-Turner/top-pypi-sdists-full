from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wallet_top_up_estimate import WalletTopUpEstimate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    amount_minor: int,
    currency: str | Unset = UNSET,
    gateway: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["amount_minor"] = amount_minor

    params["currency"] = currency

    params["gateway"] = gateway

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/wallet/top-ups/estimate",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WalletTopUpEstimate | None:
    if response.status_code == 200:
        response_200 = WalletTopUpEstimate.from_dict(response.json())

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
) -> Response[Error | WalletTopUpEstimate]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
    gateway: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletTopUpEstimate]:
    """What a top-up will actually credit, before you pay.

     The **pre-purchase disclosure**. Returns what we expect to put in your balance for a given amount
    and rail, and whether that figure can still move.

    ⚖️ Zinn® **absorbs the top-up fee** on every rail (owner ruling 2026-11-21, "top up 50, get 50";
    supersedes the 2026-08-22 "credit what settles, net of fees"). A top-up paid in full credits exactly
    the amount you asked for, by card, PayPal or crypto, so `is_estimate` is `false` on every rail
    today. A crypto invoice paid only in part credits the part that was sent.

    ⛔ A screen that renders `expected_credit_minor` without also reading `is_estimate` turns a
    disclosure into a promise. `refundable` and `expires` are both always `false` and are returned here,
    at the point of sale, because that is where a non-refundable purchase has to be disclosed. Requires
    `billing.view`.

    Args:
        amount_minor (int):
        currency (str | Unset):
        gateway (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletTopUpEstimate]
    """

    kwargs = _get_kwargs(
        amount_minor=amount_minor,
        currency=currency,
        gateway=gateway,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
    gateway: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletTopUpEstimate | None:
    """What a top-up will actually credit, before you pay.

     The **pre-purchase disclosure**. Returns what we expect to put in your balance for a given amount
    and rail, and whether that figure can still move.

    ⚖️ Zinn® **absorbs the top-up fee** on every rail (owner ruling 2026-11-21, "top up 50, get 50";
    supersedes the 2026-08-22 "credit what settles, net of fees"). A top-up paid in full credits exactly
    the amount you asked for, by card, PayPal or crypto, so `is_estimate` is `false` on every rail
    today. A crypto invoice paid only in part credits the part that was sent.

    ⛔ A screen that renders `expected_credit_minor` without also reading `is_estimate` turns a
    disclosure into a promise. `refundable` and `expires` are both always `false` and are returned here,
    at the point of sale, because that is where a non-refundable purchase has to be disclosed. Requires
    `billing.view`.

    Args:
        amount_minor (int):
        currency (str | Unset):
        gateway (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletTopUpEstimate
    """

    return sync_detailed(
        client=client,
        amount_minor=amount_minor,
        currency=currency,
        gateway=gateway,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
    gateway: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletTopUpEstimate]:
    """What a top-up will actually credit, before you pay.

     The **pre-purchase disclosure**. Returns what we expect to put in your balance for a given amount
    and rail, and whether that figure can still move.

    ⚖️ Zinn® **absorbs the top-up fee** on every rail (owner ruling 2026-11-21, "top up 50, get 50";
    supersedes the 2026-08-22 "credit what settles, net of fees"). A top-up paid in full credits exactly
    the amount you asked for, by card, PayPal or crypto, so `is_estimate` is `false` on every rail
    today. A crypto invoice paid only in part credits the part that was sent.

    ⛔ A screen that renders `expected_credit_minor` without also reading `is_estimate` turns a
    disclosure into a promise. `refundable` and `expires` are both always `false` and are returned here,
    at the point of sale, because that is where a non-refundable purchase has to be disclosed. Requires
    `billing.view`.

    Args:
        amount_minor (int):
        currency (str | Unset):
        gateway (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletTopUpEstimate]
    """

    kwargs = _get_kwargs(
        amount_minor=amount_minor,
        currency=currency,
        gateway=gateway,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    amount_minor: int,
    currency: str | Unset = UNSET,
    gateway: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletTopUpEstimate | None:
    """What a top-up will actually credit, before you pay.

     The **pre-purchase disclosure**. Returns what we expect to put in your balance for a given amount
    and rail, and whether that figure can still move.

    ⚖️ Zinn® **absorbs the top-up fee** on every rail (owner ruling 2026-11-21, "top up 50, get 50";
    supersedes the 2026-08-22 "credit what settles, net of fees"). A top-up paid in full credits exactly
    the amount you asked for, by card, PayPal or crypto, so `is_estimate` is `false` on every rail
    today. A crypto invoice paid only in part credits the part that was sent.

    ⛔ A screen that renders `expected_credit_minor` without also reading `is_estimate` turns a
    disclosure into a promise. `refundable` and `expires` are both always `false` and are returned here,
    at the point of sale, because that is where a non-refundable purchase has to be disclosed. Requires
    `billing.view`.

    Args:
        amount_minor (int):
        currency (str | Unset):
        gateway (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletTopUpEstimate
    """

    return (
        await asyncio_detailed(
            client=client,
            amount_minor=amount_minor,
            currency=currency,
            gateway=gateway,
            org_id=org_id,
        )
    ).parsed
