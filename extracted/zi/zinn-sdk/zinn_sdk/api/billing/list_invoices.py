from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.invoice_page import InvoicePage
from ...models.invoice_status import InvoiceStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: InvoiceStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/invoices",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | InvoicePage | None:
    if response.status_code == 200:
        response_200 = InvoicePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | InvoicePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: InvoiceStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | InvoicePage]:
    """List the organization's billing documents.

     The organization's billing history — every **invoice and credit note** issued to it, newest first,
    with its lines, its payment summaries and the captured amounts. Cursor-paginated, filterable by
    `status`; RLS-scoped; requires `billing.view`.

    **These are the real legal documents.** Each is an immutable snapshot with a gapless, per-entity
    `ZD-INV-YYYY-NNNNNN` number, a captured tax treatment and its own frozen FX rates. `document_type`
    separates an invoice from a credit note; `credits_invoice_id` says which invoice a credit note un-
    bills. Every refund to Zinn® credit, including unused usage given back as credit, has its own credit
    note against the original invoice, reversing that invoice's VAT proportionally in its currency.

    ⚠️ **The document is issued by a sweep, a couple of minutes after payment, not synchronously at
    checkout**. Render a pending state for a just-placed order rather than assuming the document is
    there the moment checkout returns. `pdf_url` stays `null` until PDF rendering lands.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (InvoiceStatus | Unset): A billing document's payment state, read off the document
            itself. `paid` — money captured; `due` — issued and still owed; `overdue` — past its due
            date unpaid; `refunded` — the money went back; `credited` — the whole of it has been un-
            billed by credit notes, and a credit note itself always reads `credited`.

            ⛔ `canceled` was removed. It was reachable only while this endpoint projected `Order`
            rows: a canceled order is never invoiced, so no legal document can carry that state.
            `overdue` and `credited` are the two members that arrived with the real `Invoice` model.
            Of the five, `due`/`paid`/`credited` are produced today; `overdue` and `refunded` are
            declared because the column can hold them and this endpoint serves that column — dunning
            does not yet write either.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvoicePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        locale=locale,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: InvoiceStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | InvoicePage | None:
    """List the organization's billing documents.

     The organization's billing history — every **invoice and credit note** issued to it, newest first,
    with its lines, its payment summaries and the captured amounts. Cursor-paginated, filterable by
    `status`; RLS-scoped; requires `billing.view`.

    **These are the real legal documents.** Each is an immutable snapshot with a gapless, per-entity
    `ZD-INV-YYYY-NNNNNN` number, a captured tax treatment and its own frozen FX rates. `document_type`
    separates an invoice from a credit note; `credits_invoice_id` says which invoice a credit note un-
    bills. Every refund to Zinn® credit, including unused usage given back as credit, has its own credit
    note against the original invoice, reversing that invoice's VAT proportionally in its currency.

    ⚠️ **The document is issued by a sweep, a couple of minutes after payment, not synchronously at
    checkout**. Render a pending state for a just-placed order rather than assuming the document is
    there the moment checkout returns. `pdf_url` stays `null` until PDF rendering lands.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (InvoiceStatus | Unset): A billing document's payment state, read off the document
            itself. `paid` — money captured; `due` — issued and still owed; `overdue` — past its due
            date unpaid; `refunded` — the money went back; `credited` — the whole of it has been un-
            billed by credit notes, and a credit note itself always reads `credited`.

            ⛔ `canceled` was removed. It was reachable only while this endpoint projected `Order`
            rows: a canceled order is never invoiced, so no legal document can carry that state.
            `overdue` and `credited` are the two members that arrived with the real `Invoice` model.
            Of the five, `due`/`paid`/`credited` are produced today; `overdue` and `refunded` are
            declared because the column can hold them and this endpoint serves that column — dunning
            does not yet write either.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvoicePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        locale=locale,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: InvoiceStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | InvoicePage]:
    """List the organization's billing documents.

     The organization's billing history — every **invoice and credit note** issued to it, newest first,
    with its lines, its payment summaries and the captured amounts. Cursor-paginated, filterable by
    `status`; RLS-scoped; requires `billing.view`.

    **These are the real legal documents.** Each is an immutable snapshot with a gapless, per-entity
    `ZD-INV-YYYY-NNNNNN` number, a captured tax treatment and its own frozen FX rates. `document_type`
    separates an invoice from a credit note; `credits_invoice_id` says which invoice a credit note un-
    bills. Every refund to Zinn® credit, including unused usage given back as credit, has its own credit
    note against the original invoice, reversing that invoice's VAT proportionally in its currency.

    ⚠️ **The document is issued by a sweep, a couple of minutes after payment, not synchronously at
    checkout**. Render a pending state for a just-placed order rather than assuming the document is
    there the moment checkout returns. `pdf_url` stays `null` until PDF rendering lands.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (InvoiceStatus | Unset): A billing document's payment state, read off the document
            itself. `paid` — money captured; `due` — issued and still owed; `overdue` — past its due
            date unpaid; `refunded` — the money went back; `credited` — the whole of it has been un-
            billed by credit notes, and a credit note itself always reads `credited`.

            ⛔ `canceled` was removed. It was reachable only while this endpoint projected `Order`
            rows: a canceled order is never invoiced, so no legal document can carry that state.
            `overdue` and `credited` are the two members that arrived with the real `Invoice` model.
            Of the five, `due`/`paid`/`credited` are produced today; `overdue` and `refunded` are
            declared because the column can hold them and this endpoint serves that column — dunning
            does not yet write either.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InvoicePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        org_id=org_id,
        locale=locale,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: InvoiceStatus | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | InvoicePage | None:
    """List the organization's billing documents.

     The organization's billing history — every **invoice and credit note** issued to it, newest first,
    with its lines, its payment summaries and the captured amounts. Cursor-paginated, filterable by
    `status`; RLS-scoped; requires `billing.view`.

    **These are the real legal documents.** Each is an immutable snapshot with a gapless, per-entity
    `ZD-INV-YYYY-NNNNNN` number, a captured tax treatment and its own frozen FX rates. `document_type`
    separates an invoice from a credit note; `credits_invoice_id` says which invoice a credit note un-
    bills. Every refund to Zinn® credit, including unused usage given back as credit, has its own credit
    note against the original invoice, reversing that invoice's VAT proportionally in its currency.

    ⚠️ **The document is issued by a sweep, a couple of minutes after payment, not synchronously at
    checkout**. Render a pending state for a just-placed order rather than assuming the document is
    there the moment checkout returns. `pdf_url` stays `null` until PDF rendering lands.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (InvoiceStatus | Unset): A billing document's payment state, read off the document
            itself. `paid` — money captured; `due` — issued and still owed; `overdue` — past its due
            date unpaid; `refunded` — the money went back; `credited` — the whole of it has been un-
            billed by credit notes, and a credit note itself always reads `credited`.

            ⛔ `canceled` was removed. It was reachable only while this endpoint projected `Order`
            rows: a canceled order is never invoiced, so no legal document can carry that state.
            `overdue` and `credited` are the two members that arrived with the real `Invoice` model.
            Of the five, `due`/`paid`/`credited` are produced today; `overdue` and `refunded` are
            declared because the column can hold them and this endpoint serves that column — dunning
            does not yet write either.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InvoicePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            org_id=org_id,
            locale=locale,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
