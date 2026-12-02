from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_wallet import ClientWallet
from ...models.client_wallet_adjustment import ClientWalletAdjustment
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    wallet_id: UUID,
    *,
    body: ClientWalletAdjustment,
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
        "url": "/v1/reseller/client-wallets/{wallet_id}/adjustments".format(
            wallet_id=quote(str(wallet_id), safe=""),
        ),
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
    wallet_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletAdjustment,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWallet | Error]:
    """Correct a client's balance.

     Signed — positive credits, negative takes back. ⛔ A negative adjustment that would put the client
    below zero is refused with 422 naming what is available: you may correct your own mistake, you may
    not push a customer into debt. `reason` is required and the client sees it on their statement. A
    wallet belonging to another reseller answers 404, never 403, so this is not an existence oracle.
    Requires `reseller.manage`.

    Args:
        wallet_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
    """

    kwargs = _get_kwargs(
        wallet_id=wallet_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    wallet_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletAdjustment,
    org_id: UUID | Unset = UNSET,
) -> ClientWallet | Error | None:
    """Correct a client's balance.

     Signed — positive credits, negative takes back. ⛔ A negative adjustment that would put the client
    below zero is refused with 422 naming what is available: you may correct your own mistake, you may
    not push a customer into debt. `reason` is required and the client sees it on their statement. A
    wallet belonging to another reseller answers 404, never 403, so this is not an existence oracle.
    Requires `reseller.manage`.

    Args:
        wallet_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
    """

    return sync_detailed(
        wallet_id=wallet_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    wallet_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletAdjustment,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWallet | Error]:
    """Correct a client's balance.

     Signed — positive credits, negative takes back. ⛔ A negative adjustment that would put the client
    below zero is refused with 422 naming what is available: you may correct your own mistake, you may
    not push a customer into debt. `reason` is required and the client sees it on their statement. A
    wallet belonging to another reseller answers 404, never 403, so this is not an existence oracle.
    Requires `reseller.manage`.

    Args:
        wallet_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWallet | Error]
    """

    kwargs = _get_kwargs(
        wallet_id=wallet_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    wallet_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletAdjustment,
    org_id: UUID | Unset = UNSET,
) -> ClientWallet | Error | None:
    """Correct a client's balance.

     Signed — positive credits, negative takes back. ⛔ A negative adjustment that would put the client
    below zero is refused with 422 naming what is available: you may correct your own mistake, you may
    not push a customer into debt. `reason` is required and the client sees it on their statement. A
    wallet belonging to another reseller answers 404, never 403, so this is not an existence oracle.
    Requires `reseller.manage`.

    Args:
        wallet_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletAdjustment):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWallet | Error
    """

    return (
        await asyncio_detailed(
            wallet_id=wallet_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
