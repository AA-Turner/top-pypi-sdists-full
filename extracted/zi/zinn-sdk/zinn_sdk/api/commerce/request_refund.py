from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.refund_request import RefundRequest
from ...models.refund_request_create import RefundRequestCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    *,
    body: RefundRequestCreate | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orders/{order_id}/refund-request".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | RefundRequest | None:
    if response.status_code == 201:
        response_201 = RefundRequest.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | RefundRequest]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RefundRequestCreate | Unset = UNSET,
) -> Response[Error | RefundRequest]:
    """Request a refund for an order.

     Opens a refund request per the policy: within the 30-day money-back window the refund is issued
    immediately (status `auto_approved`), once per customer per product family; otherwise a pro-rata
    request is recorded `pending` for staff approval (docs/05 §4.13). Domain registrations are final,
    cloud servers are excluded, and an order that is held or still being delivered is not refundable:
    those return 422 and nothing is recorded (owner ruling 2026-11-28). The amount and approval path
    come from the server, never the client. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RefundRequestCreate | Unset): Optional body for opening a refund request — the
            amount is server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundRequest]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RefundRequestCreate | Unset = UNSET,
) -> Error | RefundRequest | None:
    """Request a refund for an order.

     Opens a refund request per the policy: within the 30-day money-back window the refund is issued
    immediately (status `auto_approved`), once per customer per product family; otherwise a pro-rata
    request is recorded `pending` for staff approval (docs/05 §4.13). Domain registrations are final,
    cloud servers are excluded, and an order that is held or still being delivered is not refundable:
    those return 422 and nothing is recorded (owner ruling 2026-11-28). The amount and approval path
    come from the server, never the client. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RefundRequestCreate | Unset): Optional body for opening a refund request — the
            amount is server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundRequest
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RefundRequestCreate | Unset = UNSET,
) -> Response[Error | RefundRequest]:
    """Request a refund for an order.

     Opens a refund request per the policy: within the 30-day money-back window the refund is issued
    immediately (status `auto_approved`), once per customer per product family; otherwise a pro-rata
    request is recorded `pending` for staff approval (docs/05 §4.13). Domain registrations are final,
    cloud servers are excluded, and an order that is held or still being delivered is not refundable:
    those return 422 and nothing is recorded (owner ruling 2026-11-28). The amount and approval path
    come from the server, never the client. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RefundRequestCreate | Unset): Optional body for opening a refund request — the
            amount is server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundRequest]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RefundRequestCreate | Unset = UNSET,
) -> Error | RefundRequest | None:
    """Request a refund for an order.

     Opens a refund request per the policy: within the 30-day money-back window the refund is issued
    immediately (status `auto_approved`), once per customer per product family; otherwise a pro-rata
    request is recorded `pending` for staff approval (docs/05 §4.13). Domain registrations are final,
    cloud servers are excluded, and an order that is held or still being delivered is not refundable:
    those return 422 and nothing is recorded (owner ruling 2026-11-28). The amount and approval path
    come from the server, never the client. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RefundRequestCreate | Unset): Optional body for opening a refund request — the
            amount is server-decided.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundRequest
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
