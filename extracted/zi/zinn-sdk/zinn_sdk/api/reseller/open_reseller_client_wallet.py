from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_wallet import ClientWallet
from ...models.error import Error
from ...models.reseller_client_wallet_open import ResellerClientWalletOpen
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerClientWalletOpen,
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
        "url": "/v1/reseller/client-wallets",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ClientWallet | Error | None:
    if response.status_code == 201:
        response_201 = ClientWallet.from_dict(response.json())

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
    body: ResellerClientWalletOpen,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWallet | Error]:
    """Open a client's float, or add credit to it.

     Records a deposit you took **outside** our gateway — a bank transfer, cash, an invoice settled
    directly — or a goodwill credit, or a balance migrated in from whatever you used before. It lands as
    an adjustment on the client's ledger with your reason on the line they read. Requires
    `reseller.manage`.

    ⛔ This is the only way to bring a client's float into existence. Every other write on this surface
    needs a `wallet_id`, and until this endpoint a wallet only appeared once the client had paid by card
    — so a reseller could see an empty liability register with no control on it, which is what was
    measured on production on 2026-08-16 (`ClientWallet` held zero rows estate-wide).

    ⛔ It is deliberately **not** a card charge. `POST /v1/wallet/top-ups` is that, it is the client's
    own action, and it settles into your gateway. Money that never moved through a gateway must not be
    recorded as though it had.

    A client that does not bill back to you is a **404**, never a 403 — this endpoint must not become a
    way to discover who else resells to whom.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientWalletOpen): A reseller opening (or adding to) a client's float.
            `currency` decides which float — a EUR float is not a USD one and there is no rate at
            which merging them is safe.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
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
    body: ResellerClientWalletOpen,
    org_id: UUID | Unset = UNSET,
) -> ClientWallet | Error | None:
    """Open a client's float, or add credit to it.

     Records a deposit you took **outside** our gateway — a bank transfer, cash, an invoice settled
    directly — or a goodwill credit, or a balance migrated in from whatever you used before. It lands as
    an adjustment on the client's ledger with your reason on the line they read. Requires
    `reseller.manage`.

    ⛔ This is the only way to bring a client's float into existence. Every other write on this surface
    needs a `wallet_id`, and until this endpoint a wallet only appeared once the client had paid by card
    — so a reseller could see an empty liability register with no control on it, which is what was
    measured on production on 2026-08-16 (`ClientWallet` held zero rows estate-wide).

    ⛔ It is deliberately **not** a card charge. `POST /v1/wallet/top-ups` is that, it is the client's
    own action, and it settles into your gateway. Money that never moved through a gateway must not be
    recorded as though it had.

    A client that does not bill back to you is a **404**, never a 403 — this endpoint must not become a
    way to discover who else resells to whom.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientWalletOpen): A reseller opening (or adding to) a client's float.
            `currency` decides which float — a EUR float is not a USD one and there is no rate at
            which merging them is safe.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientWalletOpen,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWallet | Error]:
    """Open a client's float, or add credit to it.

     Records a deposit you took **outside** our gateway — a bank transfer, cash, an invoice settled
    directly — or a goodwill credit, or a balance migrated in from whatever you used before. It lands as
    an adjustment on the client's ledger with your reason on the line they read. Requires
    `reseller.manage`.

    ⛔ This is the only way to bring a client's float into existence. Every other write on this surface
    needs a `wallet_id`, and until this endpoint a wallet only appeared once the client had paid by card
    — so a reseller could see an empty liability register with no control on it, which is what was
    measured on production on 2026-08-16 (`ClientWallet` held zero rows estate-wide).

    ⛔ It is deliberately **not** a card charge. `POST /v1/wallet/top-ups` is that, it is the client's
    own action, and it settles into your gateway. Money that never moved through a gateway must not be
    recorded as though it had.

    A client that does not bill back to you is a **404**, never a 403 — this endpoint must not become a
    way to discover who else resells to whom.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientWalletOpen): A reseller opening (or adding to) a client's float.
            `currency` decides which float — a EUR float is not a USD one and there is no rate at
            which merging them is safe.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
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
    body: ResellerClientWalletOpen,
    org_id: UUID | Unset = UNSET,
) -> ClientWallet | Error | None:
    """Open a client's float, or add credit to it.

     Records a deposit you took **outside** our gateway — a bank transfer, cash, an invoice settled
    directly — or a goodwill credit, or a balance migrated in from whatever you used before. It lands as
    an adjustment on the client's ledger with your reason on the line they read. Requires
    `reseller.manage`.

    ⛔ This is the only way to bring a client's float into existence. Every other write on this surface
    needs a `wallet_id`, and until this endpoint a wallet only appeared once the client had paid by card
    — so a reseller could see an empty liability register with no control on it, which is what was
    measured on production on 2026-08-16 (`ClientWallet` held zero rows estate-wide).

    ⛔ It is deliberately **not** a card charge. `POST /v1/wallet/top-ups` is that, it is the client's
    own action, and it settles into your gateway. Money that never moved through a gateway must not be
    recorded as though it had.

    A client that does not bill back to you is a **404**, never a 403 — this endpoint must not become a
    way to discover who else resells to whom.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientWalletOpen): A reseller opening (or adding to) a client's float.
            `currency` decides which float — a EUR float is not a USD one and there is no rate at
            which merging them is safe.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
