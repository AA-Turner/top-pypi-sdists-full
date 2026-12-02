from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_quote import TaxQuote
from ...models.tax_quote_request import TaxQuoteRequest
from ...types import Response


def _get_kwargs(
    *,
    body: TaxQuoteRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/pricing/tax-quote",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TaxQuote | None:
    if response.status_code == 200:
        response_200 = TaxQuote.from_dict(response.json())

        return response_200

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | TaxQuote]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
) -> Response[Error | TaxQuote]:
    """What these net prices look like to a signed-out visitor, after VAT.

     The anonymous half of `quoteTaxDisplay` (#1482). Same answer, one difference that matters: there is
    no organisation, so a visitor is treated as a consumer **unless the server itself confirms the VAT
    number they typed**.

    ⛔ **This route accepts no buyer-validation flag, deliberately.** Reverse charge turns on a VIES-
    validated number and the seller carries the liability for granting it wrongly (`docs/34` §2.3), so a
    client-supplied validation claim would be a request to zero-rate a sale on the buyer's own say-so.
    Treating everyone as a consumer is also the safe direction: it over-states rather than under-states
    the tax due.

    A visitor may send the `vat_number` they typed at checkout. The server asks the registry itself and
    prices on that answer, returned as `vat_check` with a signed `pin`. `POST /v1/public/checkout` takes
    the pin back as `billing.vat_pin` and prices the order on the same answer, so the quote and the
    order always agree. When the registry cannot be reached the quote is priced **with** VAT and says so
    (`vat_check.status: unavailable`); it never refuses the quote.

    Country comes from the request body or Cloudflare's `CF-IPCountry`. The answer is always `estimated:
    true` — a pricing page runs on a geo hint, and the charge is rated again at checkout against real
    place-of-supply evidence.
    A quote already answered for the same items, currency, country and `per_item` is served from a
    short-lived cache (5 minutes) and does not count against the caller's rate limit; a request carrying
    `vat_number` is never served from it. A `429` is only returned to a caller asking for many DISTINCT
    quotes.

    Args:
        body (TaxQuoteRequest): Net amounts the caller already holds, to be rated for display
            (#1482). ⛔ Nothing here re-prices: the amounts come from the catalogue and come back
            rated, so this cannot become a second source of prices. Send exactly one of `items`
            (display-only previews: bounded, never charged) or `cart_id` (signed-in route only: the
            server re-prices the caller's own cart exactly as `GET /v1/carts/{cartId}` does and builds
            the lines itself, so a checkout figure never rests on client amounts). Both together, or
            neither, is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxQuote]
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
    body: TaxQuoteRequest,
) -> Error | TaxQuote | None:
    """What these net prices look like to a signed-out visitor, after VAT.

     The anonymous half of `quoteTaxDisplay` (#1482). Same answer, one difference that matters: there is
    no organisation, so a visitor is treated as a consumer **unless the server itself confirms the VAT
    number they typed**.

    ⛔ **This route accepts no buyer-validation flag, deliberately.** Reverse charge turns on a VIES-
    validated number and the seller carries the liability for granting it wrongly (`docs/34` §2.3), so a
    client-supplied validation claim would be a request to zero-rate a sale on the buyer's own say-so.
    Treating everyone as a consumer is also the safe direction: it over-states rather than under-states
    the tax due.

    A visitor may send the `vat_number` they typed at checkout. The server asks the registry itself and
    prices on that answer, returned as `vat_check` with a signed `pin`. `POST /v1/public/checkout` takes
    the pin back as `billing.vat_pin` and prices the order on the same answer, so the quote and the
    order always agree. When the registry cannot be reached the quote is priced **with** VAT and says so
    (`vat_check.status: unavailable`); it never refuses the quote.

    Country comes from the request body or Cloudflare's `CF-IPCountry`. The answer is always `estimated:
    true` — a pricing page runs on a geo hint, and the charge is rated again at checkout against real
    place-of-supply evidence.
    A quote already answered for the same items, currency, country and `per_item` is served from a
    short-lived cache (5 minutes) and does not count against the caller's rate limit; a request carrying
    `vat_number` is never served from it. A `429` is only returned to a caller asking for many DISTINCT
    quotes.

    Args:
        body (TaxQuoteRequest): Net amounts the caller already holds, to be rated for display
            (#1482). ⛔ Nothing here re-prices: the amounts come from the catalogue and come back
            rated, so this cannot become a second source of prices. Send exactly one of `items`
            (display-only previews: bounded, never charged) or `cart_id` (signed-in route only: the
            server re-prices the caller's own cart exactly as `GET /v1/carts/{cartId}` does and builds
            the lines itself, so a checkout figure never rests on client amounts). Both together, or
            neither, is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxQuote
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
) -> Response[Error | TaxQuote]:
    """What these net prices look like to a signed-out visitor, after VAT.

     The anonymous half of `quoteTaxDisplay` (#1482). Same answer, one difference that matters: there is
    no organisation, so a visitor is treated as a consumer **unless the server itself confirms the VAT
    number they typed**.

    ⛔ **This route accepts no buyer-validation flag, deliberately.** Reverse charge turns on a VIES-
    validated number and the seller carries the liability for granting it wrongly (`docs/34` §2.3), so a
    client-supplied validation claim would be a request to zero-rate a sale on the buyer's own say-so.
    Treating everyone as a consumer is also the safe direction: it over-states rather than under-states
    the tax due.

    A visitor may send the `vat_number` they typed at checkout. The server asks the registry itself and
    prices on that answer, returned as `vat_check` with a signed `pin`. `POST /v1/public/checkout` takes
    the pin back as `billing.vat_pin` and prices the order on the same answer, so the quote and the
    order always agree. When the registry cannot be reached the quote is priced **with** VAT and says so
    (`vat_check.status: unavailable`); it never refuses the quote.

    Country comes from the request body or Cloudflare's `CF-IPCountry`. The answer is always `estimated:
    true` — a pricing page runs on a geo hint, and the charge is rated again at checkout against real
    place-of-supply evidence.
    A quote already answered for the same items, currency, country and `per_item` is served from a
    short-lived cache (5 minutes) and does not count against the caller's rate limit; a request carrying
    `vat_number` is never served from it. A `429` is only returned to a caller asking for many DISTINCT
    quotes.

    Args:
        body (TaxQuoteRequest): Net amounts the caller already holds, to be rated for display
            (#1482). ⛔ Nothing here re-prices: the amounts come from the catalogue and come back
            rated, so this cannot become a second source of prices. Send exactly one of `items`
            (display-only previews: bounded, never charged) or `cart_id` (signed-in route only: the
            server re-prices the caller's own cart exactly as `GET /v1/carts/{cartId}` does and builds
            the lines itself, so a checkout figure never rests on client amounts). Both together, or
            neither, is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TaxQuote]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
) -> Error | TaxQuote | None:
    """What these net prices look like to a signed-out visitor, after VAT.

     The anonymous half of `quoteTaxDisplay` (#1482). Same answer, one difference that matters: there is
    no organisation, so a visitor is treated as a consumer **unless the server itself confirms the VAT
    number they typed**.

    ⛔ **This route accepts no buyer-validation flag, deliberately.** Reverse charge turns on a VIES-
    validated number and the seller carries the liability for granting it wrongly (`docs/34` §2.3), so a
    client-supplied validation claim would be a request to zero-rate a sale on the buyer's own say-so.
    Treating everyone as a consumer is also the safe direction: it over-states rather than under-states
    the tax due.

    A visitor may send the `vat_number` they typed at checkout. The server asks the registry itself and
    prices on that answer, returned as `vat_check` with a signed `pin`. `POST /v1/public/checkout` takes
    the pin back as `billing.vat_pin` and prices the order on the same answer, so the quote and the
    order always agree. When the registry cannot be reached the quote is priced **with** VAT and says so
    (`vat_check.status: unavailable`); it never refuses the quote.

    Country comes from the request body or Cloudflare's `CF-IPCountry`. The answer is always `estimated:
    true` — a pricing page runs on a geo hint, and the charge is rated again at checkout against real
    place-of-supply evidence.
    A quote already answered for the same items, currency, country and `per_item` is served from a
    short-lived cache (5 minutes) and does not count against the caller's rate limit; a request carrying
    `vat_number` is never served from it. A `429` is only returned to a caller asking for many DISTINCT
    quotes.

    Args:
        body (TaxQuoteRequest): Net amounts the caller already holds, to be rated for display
            (#1482). ⛔ Nothing here re-prices: the amounts come from the catalogue and come back
            rated, so this cannot become a second source of prices. Send exactly one of `items`
            (display-only previews: bounded, never charged) or `cart_id` (signed-in route only: the
            server re-prices the caller's own cart exactly as `GET /v1/carts/{cartId}` does and builds
            the lines itself, so a checkout figure never rests on client amounts). Both together, or
            neither, is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TaxQuote
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
