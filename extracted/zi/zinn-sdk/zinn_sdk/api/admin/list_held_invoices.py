from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.held_invoice_list import HeldInvoiceList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/accounting/tax/held-invoices",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | HeldInvoiceList | None:
    if response.status_code == 200:
        response_200 = HeldInvoiceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | HeldInvoiceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | HeldInvoiceList]:
    """Paid orders the invoice sweep holds for a VAT decision, and decisions taken (staff).

     The invoice sweep holds a paid order that was rated `not_registered` at 0% while the issuing entity
    was VAT registered on its supply date (V1OPS4-r4): issuing it as rated would print "not registered"
    on a Zinn® invoice. `data` lists every held order with its decision state (`undecided`,
    `awaiting_customer` while a ticket asks for the billing country, `issuing` once decided and before
    the sweep issues it); `decided` lists every final decision with the invoice it produced. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HeldInvoiceList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | HeldInvoiceList | None:
    """Paid orders the invoice sweep holds for a VAT decision, and decisions taken (staff).

     The invoice sweep holds a paid order that was rated `not_registered` at 0% while the issuing entity
    was VAT registered on its supply date (V1OPS4-r4): issuing it as rated would print "not registered"
    on a Zinn® invoice. `data` lists every held order with its decision state (`undecided`,
    `awaiting_customer` while a ticket asks for the billing country, `issuing` once decided and before
    the sweep issues it); `decided` lists every final decision with the invoice it produced. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HeldInvoiceList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | HeldInvoiceList]:
    """Paid orders the invoice sweep holds for a VAT decision, and decisions taken (staff).

     The invoice sweep holds a paid order that was rated `not_registered` at 0% while the issuing entity
    was VAT registered on its supply date (V1OPS4-r4): issuing it as rated would print "not registered"
    on a Zinn® invoice. `data` lists every held order with its decision state (`undecided`,
    `awaiting_customer` while a ticket asks for the billing country, `issuing` once decided and before
    the sweep issues it); `decided` lists every final decision with the invoice it produced. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | HeldInvoiceList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | HeldInvoiceList | None:
    """Paid orders the invoice sweep holds for a VAT decision, and decisions taken (staff).

     The invoice sweep holds a paid order that was rated `not_registered` at 0% while the issuing entity
    was VAT registered on its supply date (V1OPS4-r4): issuing it as rated would print "not registered"
    on a Zinn® invoice. `data` lists every held order with its decision state (`undecided`,
    `awaiting_customer` while a ticket asks for the billing country, `issuing` once decided and before
    the sweep issues it); `decided` lists every final decision with the invoice it produced. Audit-
    logged.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | HeldInvoiceList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
