from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_wallet import ClientWallet
from ...models.error import Error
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
        "url": "/v1/wallet",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ClientWallet | Error | None:
    if response.status_code == 200:
        response_200 = ClientWallet.from_dict(response.json())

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
) -> Response[ClientWallet | Error]:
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
) -> Response[ClientWallet | Error]:
    """Your credit balance with your provider.

     The float your provider holds for you, and your statement of account. ⛔ This is **your provider's**
    money, not Zinn®'s: a top-up settles into their payment account and the balance is a debt they owe
    you. Two balances are returned and they can differ — `balance_minor` is what you are **owed**,
    `spendable_minor` is what you can spend today. They come apart when your provider's reseller
    programme is suspended: the deposit is still yours, but nothing is being delivered against it.

    ⭐ **Answers for both providers.** If your account is not managed by a reseller, this returns the
    credit you hold with **Zinn®** instead, and `provider` says which — a reseller float can be sent
    back to the card it came from, Zinn® credit never can. This used to be a 404, which the dashboard
    rendered as *"This account does not use credit"*; that was true only because there was no way to buy
    any. Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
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
) -> ClientWallet | Error | None:
    """Your credit balance with your provider.

     The float your provider holds for you, and your statement of account. ⛔ This is **your provider's**
    money, not Zinn®'s: a top-up settles into their payment account and the balance is a debt they owe
    you. Two balances are returned and they can differ — `balance_minor` is what you are **owed**,
    `spendable_minor` is what you can spend today. They come apart when your provider's reseller
    programme is suspended: the deposit is still yours, but nothing is being delivered against it.

    ⭐ **Answers for both providers.** If your account is not managed by a reseller, this returns the
    credit you hold with **Zinn®** instead, and `provider` says which — a reseller float can be sent
    back to the card it came from, Zinn® credit never can. This used to be a 404, which the dashboard
    rendered as *"This account does not use credit"*; that was true only because there was no way to buy
    any. Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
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
) -> Response[ClientWallet | Error]:
    """Your credit balance with your provider.

     The float your provider holds for you, and your statement of account. ⛔ This is **your provider's**
    money, not Zinn®'s: a top-up settles into their payment account and the balance is a debt they owe
    you. Two balances are returned and they can differ — `balance_minor` is what you are **owed**,
    `spendable_minor` is what you can spend today. They come apart when your provider's reseller
    programme is suspended: the deposit is still yours, but nothing is being delivered against it.

    ⭐ **Answers for both providers.** If your account is not managed by a reseller, this returns the
    credit you hold with **Zinn®** instead, and `provider` says which — a reseller float can be sent
    back to the card it came from, Zinn® credit never can. This used to be a 404, which the dashboard
    rendered as *"This account does not use credit"*; that was true only because there was no way to buy
    any. Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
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
) -> ClientWallet | Error | None:
    """Your credit balance with your provider.

     The float your provider holds for you, and your statement of account. ⛔ This is **your provider's**
    money, not Zinn®'s: a top-up settles into their payment account and the balance is a debt they owe
    you. Two balances are returned and they can differ — `balance_minor` is what you are **owed**,
    `spendable_minor` is what you can spend today. They come apart when your provider's reseller
    programme is suspended: the deposit is still yours, but nothing is being delivered against it.

    ⭐ **Answers for both providers.** If your account is not managed by a reseller, this returns the
    credit you hold with **Zinn®** instead, and `provider` says which — a reseller float can be sent
    back to the card it came from, Zinn® credit never can. This used to be a 404, which the dashboard
    rendered as *"This account does not use credit"*; that was true only because there was no way to buy
    any. Requires `billing.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
