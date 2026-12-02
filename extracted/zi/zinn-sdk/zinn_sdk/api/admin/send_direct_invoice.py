from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.direct_invoice_detail import DirectInvoiceDetail
from ...models.error import Error
from ...models.send_direct_invoice_body import SendDirectInvoiceBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    invoice_id: UUID,
    *,
    body: SendDirectInvoiceBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/billing/direct-invoices/{invoice_id}/send".format(
            invoice_id=quote(str(invoice_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DirectInvoiceDetail | Error | None:
    if response.status_code == 200:
        response_200 = DirectInvoiceDetail.from_dict(response.json())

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
) -> Response[DirectInvoiceDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendDirectInvoiceBody | Unset = UNSET,
) -> Response[DirectInvoiceDetail | Error]:
    """Email the invoice and its pay link (staff).

     Sends the document, then marks it `sent` and opens its reminder ladder — **in that order**. A
    document marked sent that was never delivered is the one state nobody can debug from the console,
    because the screen agrees with the thing that is wrong. If the mail provider refuses the message the
    status does not move and the response is a 503.

    `to` re-addresses one send without changing the document — a client's accounts inbox.

    Args:
        invoice_id (UUID):
        body (SendDirectInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoiceDetail | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendDirectInvoiceBody | Unset = UNSET,
) -> DirectInvoiceDetail | Error | None:
    """Email the invoice and its pay link (staff).

     Sends the document, then marks it `sent` and opens its reminder ladder — **in that order**. A
    document marked sent that was never delivered is the one state nobody can debug from the console,
    because the screen agrees with the thing that is wrong. If the mail provider refuses the message the
    status does not move and the response is a 503.

    `to` re-addresses one send without changing the document — a client's accounts inbox.

    Args:
        invoice_id (UUID):
        body (SendDirectInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoiceDetail | Error
    """

    return sync_detailed(
        invoice_id=invoice_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendDirectInvoiceBody | Unset = UNSET,
) -> Response[DirectInvoiceDetail | Error]:
    """Email the invoice and its pay link (staff).

     Sends the document, then marks it `sent` and opens its reminder ladder — **in that order**. A
    document marked sent that was never delivered is the one state nobody can debug from the console,
    because the screen agrees with the thing that is wrong. If the mail provider refuses the message the
    status does not move and the response is a 503.

    `to` re-addresses one send without changing the document — a client's accounts inbox.

    Args:
        invoice_id (UUID):
        body (SendDirectInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoiceDetail | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendDirectInvoiceBody | Unset = UNSET,
) -> DirectInvoiceDetail | Error | None:
    """Email the invoice and its pay link (staff).

     Sends the document, then marks it `sent` and opens its reminder ladder — **in that order**. A
    document marked sent that was never delivered is the one state nobody can debug from the console,
    because the screen agrees with the thing that is wrong. If the mail provider refuses the message the
    status does not move and the response is a 503.

    `to` re-addresses one send without changing the document — a client's accounts inbox.

    Args:
        invoice_id (UUID):
        body (SendDirectInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoiceDetail | Error
    """

    return (
        await asyncio_detailed(
            invoice_id=invoice_id,
            client=client,
            body=body,
        )
    ).parsed
