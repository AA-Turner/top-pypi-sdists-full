from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wallet_settings import WalletSettings
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    currency: str | Unset = UNSET,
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
        "url": "/v1/wallet/settings",
        "params": params,
    }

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
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletSettings]:
    """Your low-balance warning and automatic top-up.

     ⭐ Answers `200` with defaults for an account that has never saved any, rather than `404`: a settings
    screen that 404s before first save forces the client to treat "absent" and "off" as two states and
    then render them identically anyway.

    `low_balance_threshold_minor` of `0` means **our default** (`low_balance_threshold_default_minor`,
    USD 10.00 in the purse currency): the low-credit warning is on by default, always (owner ruling
    2026-11-25). Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletSettings]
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
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletSettings | None:
    """Your low-balance warning and automatic top-up.

     ⭐ Answers `200` with defaults for an account that has never saved any, rather than `404`: a settings
    screen that 404s before first save forces the client to treat "absent" and "off" as two states and
    then render them identically anyway.

    `low_balance_threshold_minor` of `0` means **our default** (`low_balance_threshold_default_minor`,
    USD 10.00 in the purse currency): the low-credit warning is on by default, always (owner ruling
    2026-11-25). Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletSettings
    """

    return sync_detailed(
        client=client,
        currency=currency,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | WalletSettings]:
    """Your low-balance warning and automatic top-up.

     ⭐ Answers `200` with defaults for an account that has never saved any, rather than `404`: a settings
    screen that 404s before first save forces the client to treat "absent" and "off" as two states and
    then render them identically anyway.

    `low_balance_threshold_minor` of `0` means **our default** (`low_balance_threshold_default_minor`,
    USD 10.00 in the purse currency): the low-credit warning is on by default, always (owner ruling
    2026-11-25). Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WalletSettings]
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
    currency: str | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | WalletSettings | None:
    """Your low-balance warning and automatic top-up.

     ⭐ Answers `200` with defaults for an account that has never saved any, rather than `404`: a settings
    screen that 404s before first save forces the client to treat "absent" and "off" as two states and
    then render them identically anyway.

    `low_balance_threshold_minor` of `0` means **our default** (`low_balance_threshold_default_minor`,
    USD 10.00 in the purse currency): the low-credit warning is on by default, always (owner ruling
    2026-11-25). Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WalletSettings
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
