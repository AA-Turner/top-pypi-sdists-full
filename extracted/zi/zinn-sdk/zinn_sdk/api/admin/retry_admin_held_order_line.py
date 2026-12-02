from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.retry_admin_held_order_line_body import RetryAdminHeldOrderLineBody
from ...models.retry_admin_held_order_line_response_202 import RetryAdminHeldOrderLineResponse202
from ...types import UNSET, Response, Unset


def _get_kwargs(
    order_id: UUID,
    line_id: UUID,
    *,
    body: RetryAdminHeldOrderLineBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orders/{order_id}/lines/{line_id}/retry".format(
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RetryAdminHeldOrderLineResponse202 | None:
    if response.status_code == 202:
        response_202 = RetryAdminHeldOrderLineResponse202.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | RetryAdminHeldOrderLineResponse202]:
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
    body: RetryAdminHeldOrderLineBody | Unset = UNSET,
) -> Response[Error | RetryAdminHeldOrderLineResponse202]:
    """Re-drive one held order line now (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): a line that could not be delivered is HELD, never auto-
    refunded; dev is alerted and the line retries itself on a backoff. Once the cause is fixed, staff
    press Retry: a ladder waiting on its next timer is stopped and the line's fulfilment runs at once;
    delivery settles the order and tells the customer. 404 when the line is not on this order, 409 when
    it is not held, 409 `refusal.commerce.heldLineRefunded` when the line or its order was refunded or
    cancelled (nothing is stopped or started), 503 when the workflow could not be started. Audit-logged
    (`commerce.held_line.retried`). Requires staff + `billing.refund`. FULFILHOLD1114: on a held
    `domain_transfer` line the body may carry `nameservers` (2 to 13 hostnames, read from the registry
    WHOIS, never guessed). They are written to the transferring domain first (audited
    `commerce.held_line.nameservers_set`), so the retried transfer sends them instead of reading the
    current delegation, which fails for a TLD with no RDAP whose zone does not answer NS. 422 for a bad
    list or for `nameservers` on any other line kind; 409 when no single domain record matches the line.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RetryAdminHeldOrderLineBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetryAdminHeldOrderLineResponse202]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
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
    body: RetryAdminHeldOrderLineBody | Unset = UNSET,
) -> Error | RetryAdminHeldOrderLineResponse202 | None:
    """Re-drive one held order line now (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): a line that could not be delivered is HELD, never auto-
    refunded; dev is alerted and the line retries itself on a backoff. Once the cause is fixed, staff
    press Retry: a ladder waiting on its next timer is stopped and the line's fulfilment runs at once;
    delivery settles the order and tells the customer. 404 when the line is not on this order, 409 when
    it is not held, 409 `refusal.commerce.heldLineRefunded` when the line or its order was refunded or
    cancelled (nothing is stopped or started), 503 when the workflow could not be started. Audit-logged
    (`commerce.held_line.retried`). Requires staff + `billing.refund`. FULFILHOLD1114: on a held
    `domain_transfer` line the body may carry `nameservers` (2 to 13 hostnames, read from the registry
    WHOIS, never guessed). They are written to the transferring domain first (audited
    `commerce.held_line.nameservers_set`), so the retried transfer sends them instead of reading the
    current delegation, which fails for a TLD with no RDAP whose zone does not answer NS. 422 for a bad
    list or for `nameservers` on any other line kind; 409 when no single domain record matches the line.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RetryAdminHeldOrderLineBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetryAdminHeldOrderLineResponse202
    """

    return sync_detailed(
        order_id=order_id,
        line_id=line_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RetryAdminHeldOrderLineBody | Unset = UNSET,
) -> Response[Error | RetryAdminHeldOrderLineResponse202]:
    """Re-drive one held order line now (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): a line that could not be delivered is HELD, never auto-
    refunded; dev is alerted and the line retries itself on a backoff. Once the cause is fixed, staff
    press Retry: a ladder waiting on its next timer is stopped and the line's fulfilment runs at once;
    delivery settles the order and tells the customer. 404 when the line is not on this order, 409 when
    it is not held, 409 `refusal.commerce.heldLineRefunded` when the line or its order was refunded or
    cancelled (nothing is stopped or started), 503 when the workflow could not be started. Audit-logged
    (`commerce.held_line.retried`). Requires staff + `billing.refund`. FULFILHOLD1114: on a held
    `domain_transfer` line the body may carry `nameservers` (2 to 13 hostnames, read from the registry
    WHOIS, never guessed). They are written to the transferring domain first (audited
    `commerce.held_line.nameservers_set`), so the retried transfer sends them instead of reading the
    current delegation, which fails for a TLD with no RDAP whose zone does not answer NS. 422 for a bad
    list or for `nameservers` on any other line kind; 409 when no single domain record matches the line.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RetryAdminHeldOrderLineBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RetryAdminHeldOrderLineResponse202]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RetryAdminHeldOrderLineBody | Unset = UNSET,
) -> Error | RetryAdminHeldOrderLineResponse202 | None:
    """Re-drive one held order line now (staff).

     Owner ruling 2026-11-10 (MASTER 1110#6): a line that could not be delivered is HELD, never auto-
    refunded; dev is alerted and the line retries itself on a backoff. Once the cause is fixed, staff
    press Retry: a ladder waiting on its next timer is stopped and the line's fulfilment runs at once;
    delivery settles the order and tells the customer. 404 when the line is not on this order, 409 when
    it is not held, 409 `refusal.commerce.heldLineRefunded` when the line or its order was refunded or
    cancelled (nothing is stopped or started), 503 when the workflow could not be started. Audit-logged
    (`commerce.held_line.retried`). Requires staff + `billing.refund`. FULFILHOLD1114: on a held
    `domain_transfer` line the body may carry `nameservers` (2 to 13 hostnames, read from the registry
    WHOIS, never guessed). They are written to the transferring domain first (audited
    `commerce.held_line.nameservers_set`), so the retried transfer sends them instead of reading the
    current delegation, which fails for a TLD with no RDAP whose zone does not answer NS. 422 for a bad
    list or for `nameservers` on any other line kind; 409 when no single domain record matches the line.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        line_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RetryAdminHeldOrderLineBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RetryAdminHeldOrderLineResponse202
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            line_id=line_id,
            client=client,
            body=body,
        )
    ).parsed
