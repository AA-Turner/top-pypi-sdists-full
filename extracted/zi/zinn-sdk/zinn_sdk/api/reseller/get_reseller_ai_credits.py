from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_ai_credits import ResellerAiCredits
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
        "url": "/v1/reseller/ai/credits",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerAiCredits | None:
    if response.status_code == 200:
        response_200 = ResellerAiCredits.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerAiCredits]:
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
) -> Response[Error | ResellerAiCredits]:
    """Your AI credit pool, your prices, and what your clients hold.

     One request for the whole screen: the pool you buy from Zinn® and sell on, every pack priced three
    ways (Zinn®'s list, your wholesale cost, what your clients pay), and each client's own AI balance.

    Your pool is a balance on the same AI credit ledger your clients use — there is no separate pool
    store, so `balance_micros` here and a client's balance are the same kind of number and reconcile
    against one statement.

    `retail_source` says whether a price is yours (`price_list`) or Zinn®'s default (`default`).
    Requires `reseller.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerAiCredits]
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
) -> Error | ResellerAiCredits | None:
    """Your AI credit pool, your prices, and what your clients hold.

     One request for the whole screen: the pool you buy from Zinn® and sell on, every pack priced three
    ways (Zinn®'s list, your wholesale cost, what your clients pay), and each client's own AI balance.

    Your pool is a balance on the same AI credit ledger your clients use — there is no separate pool
    store, so `balance_micros` here and a client's balance are the same kind of number and reconcile
    against one statement.

    `retail_source` says whether a price is yours (`price_list`) or Zinn®'s default (`default`).
    Requires `reseller.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerAiCredits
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
) -> Response[Error | ResellerAiCredits]:
    """Your AI credit pool, your prices, and what your clients hold.

     One request for the whole screen: the pool you buy from Zinn® and sell on, every pack priced three
    ways (Zinn®'s list, your wholesale cost, what your clients pay), and each client's own AI balance.

    Your pool is a balance on the same AI credit ledger your clients use — there is no separate pool
    store, so `balance_micros` here and a client's balance are the same kind of number and reconcile
    against one statement.

    `retail_source` says whether a price is yours (`price_list`) or Zinn®'s default (`default`).
    Requires `reseller.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerAiCredits]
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
) -> Error | ResellerAiCredits | None:
    """Your AI credit pool, your prices, and what your clients hold.

     One request for the whole screen: the pool you buy from Zinn® and sell on, every pack priced three
    ways (Zinn®'s list, your wholesale cost, what your clients pay), and each client's own AI balance.

    Your pool is a balance on the same AI credit ledger your clients use — there is no separate pool
    store, so `balance_micros` here and a client's balance are the same kind of number and reconcile
    against one statement.

    `retail_source` says whether a price is yours (`price_list`) or Zinn®'s default (`default`).
    Requires `reseller.view`.

    Args:
        currency (str | Unset):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerAiCredits
    """

    return (
        await asyncio_detailed(
            client=client,
            currency=currency,
            org_id=org_id,
        )
    ).parsed
