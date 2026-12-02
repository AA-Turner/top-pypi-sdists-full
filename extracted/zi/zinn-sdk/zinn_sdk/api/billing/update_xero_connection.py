from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.xero_connection import XeroConnection
from ...models.xero_connection_update import XeroConnectionUpdate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: XeroConnectionUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/accounting/xero",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | XeroConnection | None:
    if response.status_code == 200:
        response_200 = XeroConnection.from_dict(response.json())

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
) -> Response[Error | XeroConnection]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroConnectionUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroConnection]:
    """Change what a connection syncs.

     Today the one option is `includeSubclientInvoices`, which is meaningful only for a reseller: with it
    on, the invoices the reseller raised **to its own clients** are pushed into the reseller's Xero as
    well as the invoices Zinn® raised to them.

    ⛔ It never widens the scope to invoices Zinn® raised **directly** to those clients. Those are
    Zinn®'s own sales, on Zinn®'s legal entity, and are none of the reseller's business — the engine
    discriminates on the invoice's legal entity owner, not on the organization tree alone. Requires
    `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (XeroConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnection]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: XeroConnectionUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | XeroConnection | None:
    """Change what a connection syncs.

     Today the one option is `includeSubclientInvoices`, which is meaningful only for a reseller: with it
    on, the invoices the reseller raised **to its own clients** are pushed into the reseller's Xero as
    well as the invoices Zinn® raised to them.

    ⛔ It never widens the scope to invoices Zinn® raised **directly** to those clients. Those are
    Zinn®'s own sales, on Zinn®'s legal entity, and are none of the reseller's business — the engine
    discriminates on the invoice's legal entity owner, not on the organization tree alone. Requires
    `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (XeroConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnection
    """

    return sync_detailed(
        client=client,
        body=body,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: XeroConnectionUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | XeroConnection]:
    """Change what a connection syncs.

     Today the one option is `includeSubclientInvoices`, which is meaningful only for a reseller: with it
    on, the invoices the reseller raised **to its own clients** are pushed into the reseller's Xero as
    well as the invoices Zinn® raised to them.

    ⛔ It never widens the scope to invoices Zinn® raised **directly** to those clients. Those are
    Zinn®'s own sales, on Zinn®'s legal entity, and are none of the reseller's business — the engine
    discriminates on the invoice's legal entity owner, not on the organization tree alone. Requires
    `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (XeroConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | XeroConnection]
    """

    kwargs = _get_kwargs(
        body=body,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: XeroConnectionUpdate,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | XeroConnection | None:
    """Change what a connection syncs.

     Today the one option is `includeSubclientInvoices`, which is meaningful only for a reseller: with it
    on, the invoices the reseller raised **to its own clients** are pushed into the reseller's Xero as
    well as the invoices Zinn® raised to them.

    ⛔ It never widens the scope to invoices Zinn® raised **directly** to those clients. Those are
    Zinn®'s own sales, on Zinn®'s legal entity, and are none of the reseller's business — the engine
    discriminates on the invoice's legal entity owner, not on the organization tree alone. Requires
    `billing.invoice.manage`.

    Args:
        x_zinn_org (UUID | Unset):
        body (XeroConnectionUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | XeroConnection
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
