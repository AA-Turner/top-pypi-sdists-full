from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.client_wallet_refund import ClientWalletRefund
from ...models.client_wallet_top_up import ClientWalletTopUp
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    top_up_id: UUID,
    *,
    body: ClientWalletRefund,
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
        "url": "/v1/reseller/client-wallets/top-ups/{top_up_id}/refunds".format(
            top_up_id=quote(str(top_up_id), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ClientWalletTopUp | Error | None:
    if response.status_code == 200:
        response_200 = ClientWalletTopUp.from_dict(response.json())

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
) -> Response[ClientWalletTopUp | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletRefund,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Send a deposit back to the card it came from.

     ⛔ **Back the way it came.** There is deliberately no "refund to wallet" option: a top-up already
    *is* wallet credit, so crediting it again would be a no-op wearing the name of a remedy, and wallet
    credit is an opt-in under consumer law rather than something silence can agree to. The balance is
    debited first and the gateway refund taken second; if the client has already spent the deposit the
    refund is refused with 422, and if the gateway declines it the balance is put back. Requires
    `reseller.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletRefund): ⛔ No `to_wallet` flag, deliberately — see the endpoint
            description.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        top_up_id=top_up_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletRefund,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Send a deposit back to the card it came from.

     ⛔ **Back the way it came.** There is deliberately no "refund to wallet" option: a top-up already
    *is* wallet credit, so crediting it again would be a no-op wearing the name of a remedy, and wallet
    credit is an opt-in under consumer law rather than something silence can agree to. The balance is
    debited first and the gateway refund taken second; if the client has already spent the deposit the
    refund is refused with 422, and if the gateway declines it the balance is put back. Requires
    `reseller.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletRefund): ⛔ No `to_wallet` flag, deliberately — see the endpoint
            description.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return sync_detailed(
        top_up_id=top_up_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletRefund,
    org_id: UUID | Unset = UNSET,
) -> Response[ClientWalletTopUp | Error]:
    """Send a deposit back to the card it came from.

     ⛔ **Back the way it came.** There is deliberately no "refund to wallet" option: a top-up already
    *is* wallet credit, so crediting it again would be a no-op wearing the name of a remedy, and wallet
    credit is an opt-in under consumer law rather than something silence can agree to. The balance is
    debited first and the gateway refund taken second; if the client has already spent the deposit the
    refund is refused with 422, and if the gateway declines it the balance is put back. Requires
    `reseller.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletRefund): ⛔ No `to_wallet` flag, deliberately — see the endpoint
            description.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ClientWalletTopUp | Error]
    """

    kwargs = _get_kwargs(
        top_up_id=top_up_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    top_up_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ClientWalletRefund,
    org_id: UUID | Unset = UNSET,
) -> ClientWalletTopUp | Error | None:
    """Send a deposit back to the card it came from.

     ⛔ **Back the way it came.** There is deliberately no "refund to wallet" option: a top-up already
    *is* wallet credit, so crediting it again would be a no-op wearing the name of a remedy, and wallet
    credit is an opt-in under consumer law rather than something silence can agree to. The balance is
    debited first and the gateway refund taken second; if the client has already spent the deposit the
    refund is refused with 422, and if the gateway declines it the balance is put back. Requires
    `reseller.manage`.

    Args:
        top_up_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ClientWalletRefund): ⛔ No `to_wallet` flag, deliberately — see the endpoint
            description.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ClientWalletTopUp | Error
    """

    return (
        await asyncio_detailed(
            top_up_id=top_up_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
