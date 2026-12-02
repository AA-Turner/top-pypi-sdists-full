from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.held_invoice_resolve_request import HeldInvoiceResolveRequest
from ...models.held_invoice_resolve_result import HeldInvoiceResolveResult
from ...models.resolve_held_invoice_response_200 import ResolveHeldInvoiceResponse200
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: HeldInvoiceResolveRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/accounting/tax/held-invoices/{order_id}/resolve".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200 | None:
    if response.status_code == 200:
        response_200 = ResolveHeldInvoiceResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = HeldInvoiceResolveResult.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200]:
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
    body: HeldInvoiceResolveRequest,
) -> Response[Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200]:
    """Decide how a held order is invoiced (staff).

     Owner ruling 2026-10-21, "Invoice properly, absorb VAT". `absorb_vat` keeps the gross the customer
    paid and carves the VAT out of it at the buyer's country rate on the SUPPLY date (net = gross / (1 +
    rate)), on the return that rate belongs to (UK VAT or non-Union OSS); the customer is never re-
    billed. `zero_rate` issues at 0% with a reason and is refused when VAT is due. `exclude_internal`
    never invoices the order and is refused unless the organisation carries the accounting exclusion
    flag. `need_country` records the ticket that asks the customer (an existing `ticket_id`, or `ticket`
    to open one, which also needs `tickets.reply`); the order stays held. A final decision is recorded
    and the invoice sweep issues the document through the ordinary numbering, PDF and delivery.
    `dry_run` returns the figures only. Audit-logged.

    Args:
        order_id (UUID):
        body (HeldInvoiceResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200]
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
    body: HeldInvoiceResolveRequest,
) -> Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200 | None:
    """Decide how a held order is invoiced (staff).

     Owner ruling 2026-10-21, "Invoice properly, absorb VAT". `absorb_vat` keeps the gross the customer
    paid and carves the VAT out of it at the buyer's country rate on the SUPPLY date (net = gross / (1 +
    rate)), on the return that rate belongs to (UK VAT or non-Union OSS); the customer is never re-
    billed. `zero_rate` issues at 0% with a reason and is refused when VAT is due. `exclude_internal`
    never invoices the order and is refused unless the organisation carries the accounting exclusion
    flag. `need_country` records the ticket that asks the customer (an existing `ticket_id`, or `ticket`
    to open one, which also needs `tickets.reply`); the order stays held. A final decision is recorded
    and the invoice sweep issues the document through the ordinary numbering, PDF and delivery.
    `dry_run` returns the figures only. Audit-logged.

    Args:
        order_id (UUID):
        body (HeldInvoiceResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200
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
    body: HeldInvoiceResolveRequest,
) -> Response[Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200]:
    """Decide how a held order is invoiced (staff).

     Owner ruling 2026-10-21, "Invoice properly, absorb VAT". `absorb_vat` keeps the gross the customer
    paid and carves the VAT out of it at the buyer's country rate on the SUPPLY date (net = gross / (1 +
    rate)), on the return that rate belongs to (UK VAT or non-Union OSS); the customer is never re-
    billed. `zero_rate` issues at 0% with a reason and is refused when VAT is due. `exclude_internal`
    never invoices the order and is refused unless the organisation carries the accounting exclusion
    flag. `need_country` records the ticket that asks the customer (an existing `ticket_id`, or `ticket`
    to open one, which also needs `tickets.reply`); the order stays held. A final decision is recorded
    and the invoice sweep issues the document through the ordinary numbering, PDF and delivery.
    `dry_run` returns the figures only. Audit-logged.

    Args:
        order_id (UUID):
        body (HeldInvoiceResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200]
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
    body: HeldInvoiceResolveRequest,
) -> Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200 | None:
    """Decide how a held order is invoiced (staff).

     Owner ruling 2026-10-21, "Invoice properly, absorb VAT". `absorb_vat` keeps the gross the customer
    paid and carves the VAT out of it at the buyer's country rate on the SUPPLY date (net = gross / (1 +
    rate)), on the return that rate belongs to (UK VAT or non-Union OSS); the customer is never re-
    billed. `zero_rate` issues at 0% with a reason and is refused when VAT is due. `exclude_internal`
    never invoices the order and is refused unless the organisation carries the accounting exclusion
    flag. `need_country` records the ticket that asks the customer (an existing `ticket_id`, or `ticket`
    to open one, which also needs `tickets.reply`); the order stays held. A final decision is recorded
    and the invoice sweep issues the document through the ordinary numbering, PDF and delivery.
    `dry_run` returns the figures only. Audit-logged.

    Args:
        order_id (UUID):
        body (HeldInvoiceResolveRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HeldInvoiceResolveResult | ResolveHeldInvoiceResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
