from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.direct_invoice_detail import DirectInvoiceDetail
from ...models.draft_direct_invoice_from_quote_body import DraftDirectInvoiceFromQuoteBody
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DraftDirectInvoiceFromQuoteBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/billing/direct-invoices/from-quote",
    }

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
    body: DraftDirectInvoiceFromQuoteBody,
) -> Response[DirectInvoiceDetail | Error]:
    """Draft an invoice from a priced free-quote request (staff).

     The seam between the free-quote queue and invoicing (`docs/669` §10). Reads a priced `QuoteRequest`
    and writes a **draft** invoice addressed to the person who asked. Nothing is sent and nothing is
    charged: a stranger is billed only after a human has reviewed the draft and sent it with the
    existing send action.

    The quoted figure is taken as **net**, and tax is added on top from the recipient's country. A quote
    with no country, no figure, or no currency is refused with a sentence naming what to fix, rather
    than defaulted. No organisation is created or linked — the payer's account is made only when they
    press Pay.

    Idempotent per quote: pressing it again answers `200` with the same draft instead of `201` with a
    second one, and that holds when two operators press it at once. Withdrawing a draft frees the quote
    to be drafted again.

    Args:
        body (DraftDirectInvoiceFromQuoteBody):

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
    body: DraftDirectInvoiceFromQuoteBody,
) -> DirectInvoiceDetail | Error | None:
    """Draft an invoice from a priced free-quote request (staff).

     The seam between the free-quote queue and invoicing (`docs/669` §10). Reads a priced `QuoteRequest`
    and writes a **draft** invoice addressed to the person who asked. Nothing is sent and nothing is
    charged: a stranger is billed only after a human has reviewed the draft and sent it with the
    existing send action.

    The quoted figure is taken as **net**, and tax is added on top from the recipient's country. A quote
    with no country, no figure, or no currency is refused with a sentence naming what to fix, rather
    than defaulted. No organisation is created or linked — the payer's account is made only when they
    press Pay.

    Idempotent per quote: pressing it again answers `200` with the same draft instead of `201` with a
    second one, and that holds when two operators press it at once. Withdrawing a draft frees the quote
    to be drafted again.

    Args:
        body (DraftDirectInvoiceFromQuoteBody):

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
    body: DraftDirectInvoiceFromQuoteBody,
) -> Response[DirectInvoiceDetail | Error]:
    """Draft an invoice from a priced free-quote request (staff).

     The seam between the free-quote queue and invoicing (`docs/669` §10). Reads a priced `QuoteRequest`
    and writes a **draft** invoice addressed to the person who asked. Nothing is sent and nothing is
    charged: a stranger is billed only after a human has reviewed the draft and sent it with the
    existing send action.

    The quoted figure is taken as **net**, and tax is added on top from the recipient's country. A quote
    with no country, no figure, or no currency is refused with a sentence naming what to fix, rather
    than defaulted. No organisation is created or linked — the payer's account is made only when they
    press Pay.

    Idempotent per quote: pressing it again answers `200` with the same draft instead of `201` with a
    second one, and that holds when two operators press it at once. Withdrawing a draft frees the quote
    to be drafted again.

    Args:
        body (DraftDirectInvoiceFromQuoteBody):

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
    body: DraftDirectInvoiceFromQuoteBody,
) -> DirectInvoiceDetail | Error | None:
    """Draft an invoice from a priced free-quote request (staff).

     The seam between the free-quote queue and invoicing (`docs/669` §10). Reads a priced `QuoteRequest`
    and writes a **draft** invoice addressed to the person who asked. Nothing is sent and nothing is
    charged: a stranger is billed only after a human has reviewed the draft and sent it with the
    existing send action.

    The quoted figure is taken as **net**, and tax is added on top from the recipient's country. A quote
    with no country, no figure, or no currency is refused with a sentence naming what to fix, rather
    than defaulted. No organisation is created or linked — the payer's account is made only when they
    press Pay.

    Idempotent per quote: pressing it again answers `200` with the same draft instead of `201` with a
    second one, and that holds when two operators press it at once. Withdrawing a draft frees the quote
    to be drafted again.

    Args:
        body (DraftDirectInvoiceFromQuoteBody):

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
