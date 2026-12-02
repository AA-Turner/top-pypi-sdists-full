from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_traffic_pack_order import ComputeTrafficPackOrder
from ...models.compute_traffic_pack_order_request import ComputeTrafficPackOrderRequest
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeTrafficPackOrderRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/traffic-packs".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeTrafficPackOrder | Error | None:
    if response.status_code == 201:
        response_201 = ComputeTrafficPackOrder.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeTrafficPackOrder | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeTrafficPackOrderRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ComputeTrafficPackOrder | Error]:
    """Order a prepaid traffic pack for a server.

     ⛔ **Chargeable, once paid.** Writes a pending pack and a taxed order for `tb` whole TB (unit price x
    TB, in the machine's billing currency). Nothing is charged here: pay the returned order with
    `payOrder` (wallet first, then any payment method). Paying activates the pack, which raises this
    month's cap at once and restarts a machine the cap stopped. Unused traffic expires when the
    allowance resets next month. A repeated `idempotency_key` (body or `Idempotency-Key` header) returns
    the same order. Refused (422) when the location sells no packs or the account is not in good
    standing. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ComputeTrafficPackOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTrafficPackOrder | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeTrafficPackOrderRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> ComputeTrafficPackOrder | Error | None:
    """Order a prepaid traffic pack for a server.

     ⛔ **Chargeable, once paid.** Writes a pending pack and a taxed order for `tb` whole TB (unit price x
    TB, in the machine's billing currency). Nothing is charged here: pay the returned order with
    `payOrder` (wallet first, then any payment method). Paying activates the pack, which raises this
    month's cap at once and restarts a machine the cap stopped. Unused traffic expires when the
    allowance resets next month. A repeated `idempotency_key` (body or `Idempotency-Key` header) returns
    the same order. Refused (422) when the location sells no packs or the account is not in good
    standing. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ComputeTrafficPackOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTrafficPackOrder | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeTrafficPackOrderRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[ComputeTrafficPackOrder | Error]:
    """Order a prepaid traffic pack for a server.

     ⛔ **Chargeable, once paid.** Writes a pending pack and a taxed order for `tb` whole TB (unit price x
    TB, in the machine's billing currency). Nothing is charged here: pay the returned order with
    `payOrder` (wallet first, then any payment method). Paying activates the pack, which raises this
    month's cap at once and restarts a machine the cap stopped. Unused traffic expires when the
    allowance resets next month. A repeated `idempotency_key` (body or `Idempotency-Key` header) returns
    the same order. Refused (422) when the location sells no packs or the account is not in good
    standing. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ComputeTrafficPackOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTrafficPackOrder | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeTrafficPackOrderRequest,
    idempotency_key: UUID | Unset = UNSET,
) -> ComputeTrafficPackOrder | Error | None:
    """Order a prepaid traffic pack for a server.

     ⛔ **Chargeable, once paid.** Writes a pending pack and a taxed order for `tb` whole TB (unit price x
    TB, in the machine's billing currency). Nothing is charged here: pay the returned order with
    `payOrder` (wallet first, then any payment method). Paying activates the pack, which raises this
    month's cap at once and restarts a machine the cap stopped. Unused traffic expires when the
    allowance resets next month. A repeated `idempotency_key` (body or `Idempotency-Key` header) returns
    the same order. Refused (422) when the location sells no packs or the account is not in good
    standing. Requires `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (ComputeTrafficPackOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTrafficPackOrder | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
