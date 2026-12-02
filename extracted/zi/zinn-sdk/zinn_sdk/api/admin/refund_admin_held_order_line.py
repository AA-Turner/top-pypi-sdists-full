from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.refund_admin_held_order_line_response_200 import RefundAdminHeldOrderLineResponse200
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    line_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orders/{order_id}/lines/{line_id}/refund".format(
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RefundAdminHeldOrderLineResponse200 | None:
    if response.status_code == 200:
        response_200 = RefundAdminHeldOrderLineResponse200.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | RefundAdminHeldOrderLineResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RefundAdminHeldOrderLineResponse200]:
    """Refund one held order line to Zinn® credit (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): nothing refunds a held line automatically. When staff
    decide a held line cannot be delivered they refund it here, to the customer's Zinn® credit only
    (never the card). The line's retry ladder is stopped first, the line is credited once (idempotent
    per line), the hold is released and the customer is told by the `order.refunded` mail. Any held kind
    can be refunded; a held server or database line's held bill is cancelled with it. 404 when the line
    is not on this order, 409 when it is not held, its product is live or still being built, or the
    refund itself cannot be made (it stays held, its row and alert stop promising a retry, and the stop
    is audit-logged as `commerce.held_line.retry_stopped`), 503 when the retry ladder could not be
    reached. Audit-logged (`commerce.held_line.refunded`). Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundAdminHeldOrderLineResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RefundAdminHeldOrderLineResponse200 | None:
    """Refund one held order line to Zinn® credit (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): nothing refunds a held line automatically. When staff
    decide a held line cannot be delivered they refund it here, to the customer's Zinn® credit only
    (never the card). The line's retry ladder is stopped first, the line is credited once (idempotent
    per line), the hold is released and the customer is told by the `order.refunded` mail. Any held kind
    can be refunded; a held server or database line's held bill is cancelled with it. 404 when the line
    is not on this order, 409 when it is not held, its product is live or still being built, or the
    refund itself cannot be made (it stays held, its row and alert stop promising a retry, and the stop
    is audit-logged as `commerce.held_line.retry_stopped`), 503 when the retry ladder could not be
    reached. Audit-logged (`commerce.held_line.refunded`). Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundAdminHeldOrderLineResponse200
    """

    return sync_detailed(
        order_id=order_id,
        line_id=line_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | RefundAdminHeldOrderLineResponse200]:
    """Refund one held order line to Zinn® credit (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): nothing refunds a held line automatically. When staff
    decide a held line cannot be delivered they refund it here, to the customer's Zinn® credit only
    (never the card). The line's retry ladder is stopped first, the line is credited once (idempotent
    per line), the hold is released and the customer is told by the `order.refunded` mail. Any held kind
    can be refunded; a held server or database line's held bill is cancelled with it. 404 when the line
    is not on this order, 409 when it is not held, its product is live or still being built, or the
    refund itself cannot be made (it stays held, its row and alert stop promising a retry, and the stop
    is audit-logged as `commerce.held_line.retry_stopped`), 503 when the retry ladder could not be
    reached. Audit-logged (`commerce.held_line.refunded`). Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundAdminHeldOrderLineResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | RefundAdminHeldOrderLineResponse200 | None:
    """Refund one held order line to Zinn® credit (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): nothing refunds a held line automatically. When staff
    decide a held line cannot be delivered they refund it here, to the customer's Zinn® credit only
    (never the card). The line's retry ladder is stopped first, the line is credited once (idempotent
    per line), the hold is released and the customer is told by the `order.refunded` mail. Any held kind
    can be refunded; a held server or database line's held bill is cancelled with it. 404 when the line
    is not on this order, 409 when it is not held, its product is live or still being built, or the
    refund itself cannot be made (it stays held, its row and alert stop promising a retry, and the stop
    is audit-logged as `commerce.held_line.retry_stopped`), 503 when the retry ladder could not be
    reached. Audit-logged (`commerce.held_line.refunded`). Requires staff + `billing.refund`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundAdminHeldOrderLineResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            line_id=line_id,
            client=client,
        )
    ).parsed
