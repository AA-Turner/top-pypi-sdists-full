from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.direct_invoice_create import DirectInvoiceCreate
from ...models.direct_invoice_detail import DirectInvoiceDetail
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DirectInvoiceCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/billing/direct-invoices",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DirectInvoiceDetail | Error | None:
    if response.status_code == 201:
        response_201 = DirectInvoiceDetail.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DirectInvoiceDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DirectInvoiceCreate,
) -> Response[DirectInvoiceDetail | Error]:
    """Raise an invoice against any email or company (staff).

     Creates the document and, with `send: true`, emails its pay link. Requires staff +
    `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and every line amount is NET.** Destination VAT is
    added on top per the locked net-constant pricing ruling — GBP 50.00 net becomes GBP 50.00 + GBP 9.50
    for a German consumer, never GBP 50.00 with the tax carved out of it. The totals are computed here
    and **frozen**: a rate change after the document is sent never alters the figure the recipient is
    holding.

    `recipient_country` is required and is the most load-bearing field on the request: it decides the
    place of supply, the rate, the treatment and the return the money lands on. A `recipient_tax_id` is
    place-of-supply evidence and **never** wins a reverse charge on this path, because nothing here
    validates it.

    `taxable: false` on a line does not mean "skip tax". It means the supply is outside the scope of
    VAT, captured as that treatment, and it requires `tax_note` saying why.

    No tenant is created here. The recipient gets a lightweight account only if and when they actually
    pay, because an order and an invoice document are org-scoped and a document is not.

    The action is audit-logged with the total, the currency, the recipient and the reason, so "who
    billed this company GBP 2,400" is answerable from the log alone.

    Args:
        body (DirectInvoiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoiceDetail | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: DirectInvoiceCreate,
) -> DirectInvoiceDetail | Error | None:
    """Raise an invoice against any email or company (staff).

     Creates the document and, with `send: true`, emails its pay link. Requires staff +
    `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and every line amount is NET.** Destination VAT is
    added on top per the locked net-constant pricing ruling — GBP 50.00 net becomes GBP 50.00 + GBP 9.50
    for a German consumer, never GBP 50.00 with the tax carved out of it. The totals are computed here
    and **frozen**: a rate change after the document is sent never alters the figure the recipient is
    holding.

    `recipient_country` is required and is the most load-bearing field on the request: it decides the
    place of supply, the rate, the treatment and the return the money lands on. A `recipient_tax_id` is
    place-of-supply evidence and **never** wins a reverse charge on this path, because nothing here
    validates it.

    `taxable: false` on a line does not mean "skip tax". It means the supply is outside the scope of
    VAT, captured as that treatment, and it requires `tax_note` saying why.

    No tenant is created here. The recipient gets a lightweight account only if and when they actually
    pay, because an order and an invoice document are org-scoped and a document is not.

    The action is audit-logged with the total, the currency, the recipient and the reason, so "who
    billed this company GBP 2,400" is answerable from the log alone.

    Args:
        body (DirectInvoiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoiceDetail | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DirectInvoiceCreate,
) -> Response[DirectInvoiceDetail | Error]:
    """Raise an invoice against any email or company (staff).

     Creates the document and, with `send: true`, emails its pay link. Requires staff +
    `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and every line amount is NET.** Destination VAT is
    added on top per the locked net-constant pricing ruling — GBP 50.00 net becomes GBP 50.00 + GBP 9.50
    for a German consumer, never GBP 50.00 with the tax carved out of it. The totals are computed here
    and **frozen**: a rate change after the document is sent never alters the figure the recipient is
    holding.

    `recipient_country` is required and is the most load-bearing field on the request: it decides the
    place of supply, the rate, the treatment and the return the money lands on. A `recipient_tax_id` is
    place-of-supply evidence and **never** wins a reverse charge on this path, because nothing here
    validates it.

    `taxable: false` on a line does not mean "skip tax". It means the supply is outside the scope of
    VAT, captured as that treatment, and it requires `tax_note` saying why.

    No tenant is created here. The recipient gets a lightweight account only if and when they actually
    pay, because an order and an invoice document are org-scoped and a document is not.

    The action is audit-logged with the total, the currency, the recipient and the reason, so "who
    billed this company GBP 2,400" is answerable from the log alone.

    Args:
        body (DirectInvoiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoiceDetail | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DirectInvoiceCreate,
) -> DirectInvoiceDetail | Error | None:
    """Raise an invoice against any email or company (staff).

     Creates the document and, with `send: true`, emails its pay link. Requires staff +
    `billing.entitlement.manage`.

    **Money is integer minor units + an ISO currency, and every line amount is NET.** Destination VAT is
    added on top per the locked net-constant pricing ruling — GBP 50.00 net becomes GBP 50.00 + GBP 9.50
    for a German consumer, never GBP 50.00 with the tax carved out of it. The totals are computed here
    and **frozen**: a rate change after the document is sent never alters the figure the recipient is
    holding.

    `recipient_country` is required and is the most load-bearing field on the request: it decides the
    place of supply, the rate, the treatment and the return the money lands on. A `recipient_tax_id` is
    place-of-supply evidence and **never** wins a reverse charge on this path, because nothing here
    validates it.

    `taxable: false` on a line does not mean "skip tax". It means the supply is outside the scope of
    VAT, captured as that treatment, and it requires `tax_note` saying why.

    No tenant is created here. The recipient gets a lightweight account only if and when they actually
    pay, because an order and an invoice document are org-scoped and a document is not.

    The action is audit-logged with the total, the currency, the recipient and the reason, so "who
    billed this company GBP 2,400" is answerable from the log alone.

    Args:
        body (DirectInvoiceCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoiceDetail | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
