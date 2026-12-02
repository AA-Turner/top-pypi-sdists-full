from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.direct_invoice_portal import DirectInvoicePortal
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/pay/invoices/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DirectInvoicePortal | Error | None:
    if response.status_code == 200:
        response_200 = DirectInvoicePortal.from_dict(response.json())

        return response_200

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DirectInvoicePortal | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DirectInvoicePortal | Error]:
    """An invoice, for the person paying it. Unauthenticated.

     **No authentication and no session.** The payer may have no account here at all; the capability
    token in the path is the whole authorisation and it reaches exactly one invoice.

    Every string in the response is already translated into the recipient's locale — the one stored on
    the document, not the one of whoever's browser opened the link. The page that renders this holds no
    copy of its own.

    Every refusal answers with the same sentence whatever the cause — a wrong token, a draft, a
    withdrawn or an unknown one. Distinguishing them would confirm to a stranger that a token is real,
    which is the oracle that makes a capability URL worth sweeping.

    This is also where PayPal returns the payer: a load captures an APPROVED PayPal order for this
    invoice (once, behind the double-charge fence) before the status is read.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePortal | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> DirectInvoicePortal | Error | None:
    """An invoice, for the person paying it. Unauthenticated.

     **No authentication and no session.** The payer may have no account here at all; the capability
    token in the path is the whole authorisation and it reaches exactly one invoice.

    Every string in the response is already translated into the recipient's locale — the one stored on
    the document, not the one of whoever's browser opened the link. The page that renders this holds no
    copy of its own.

    Every refusal answers with the same sentence whatever the cause — a wrong token, a draft, a
    withdrawn or an unknown one. Distinguishing them would confirm to a stranger that a token is real,
    which is the oracle that makes a capability URL worth sweeping.

    This is also where PayPal returns the payer: a load captures an APPROVED PayPal order for this
    invoice (once, behind the double-charge fence) before the status is read.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoicePortal | Error
    """

    return sync_detailed(
        token=token,
        client=client,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[DirectInvoicePortal | Error]:
    """An invoice, for the person paying it. Unauthenticated.

     **No authentication and no session.** The payer may have no account here at all; the capability
    token in the path is the whole authorisation and it reaches exactly one invoice.

    Every string in the response is already translated into the recipient's locale — the one stored on
    the document, not the one of whoever's browser opened the link. The page that renders this holds no
    copy of its own.

    Every refusal answers with the same sentence whatever the cause — a wrong token, a draft, a
    withdrawn or an unknown one. Distinguishing them would confirm to a stranger that a token is real,
    which is the oracle that makes a capability URL worth sweeping.

    This is also where PayPal returns the payer: a load captures an APPROVED PayPal order for this
    invoice (once, behind the double-charge fence) before the status is read.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DirectInvoicePortal | Error]
    """

    kwargs = _get_kwargs(
        token=token,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
) -> DirectInvoicePortal | Error | None:
    """An invoice, for the person paying it. Unauthenticated.

     **No authentication and no session.** The payer may have no account here at all; the capability
    token in the path is the whole authorisation and it reaches exactly one invoice.

    Every string in the response is already translated into the recipient's locale — the one stored on
    the document, not the one of whoever's browser opened the link. The page that renders this holds no
    copy of its own.

    Every refusal answers with the same sentence whatever the cause — a wrong token, a draft, a
    withdrawn or an unknown one. Distinguishing them would confirm to a stranger that a token is real,
    which is the oracle that makes a capability URL worth sweeping.

    This is also where PayPal returns the payer: a load captures an APPROVED PayPal order for this
    invoice (once, behind the double-charge fence) before the status is read.

    Args:
        token (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DirectInvoicePortal | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
        )
    ).parsed
