from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.tax_quote import TaxQuote
from ...models.tax_quote_request import TaxQuoteRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: TaxQuoteRequest,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pricing/tax-quote",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | TaxQuote | None:
    if response.status_code == 200:
        response_200 = TaxQuote.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | TaxQuote]:
    """What these net prices look like to this customer, after VAT.

     ⚖️ **Net-constant pricing** (owner ruling 2026-08-04, `docs/34` §2.1a ruling 3, #1482). The
    advertised figure is **net** and VAT is added on top at the destination rate, so our revenue per
    sale is identical everywhere: a €10 plan nets €10 whether the buyer is in Germany or Hungary, and
    their total differs (€11.90, €12.70) because their own rate does.

    **A consumer is shown the VAT-inclusive figure; a business with a VIES-validated VAT number is shown
    net.** `display_mode` says which — read it, never derive it. The discriminator is **validation
    state**, not "has typed a VAT number": an unvalidated number is charged VAT (§2.3), so treating it
    as a business would understate what the customer pays.

    ⛔ **This endpoint rates; it never prices.** The caller passes amounts it already holds from the
    catalogue, so this cannot become a second source of prices that drifts from the first.

    ⭐ **Both figures always come back**, whichever one leads, so a frontend picks a field rather than
    multiplying by a rate. A rate applied in TypeScript is a float applied to money (§2.8) *and* a
    second implementation of the tax rules — one rounding rule away from the invoice, for ever.

    ⛔ **`indeterminate: true` means the supply could not be rated** (usually a member state with no
    `TaxRate` row) and the net figure is being returned with `notice: vat_at_checkout`. It is not an
    error to surface: the charge path refuses in that situation, correctly, but a pricing page that
    refused would go **blank for a whole country**. In the fallback `gross_total_minor` equals net and
    is never `0`, so a caller rendering the gross field unconditionally shows the price rather than a
    free product.

    Args:
        org_id (UUID | Unset):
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
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | TaxQuote | None:
    """What these net prices look like to this customer, after VAT.

     ⚖️ **Net-constant pricing** (owner ruling 2026-08-04, `docs/34` §2.1a ruling 3, #1482). The
    advertised figure is **net** and VAT is added on top at the destination rate, so our revenue per
    sale is identical everywhere: a €10 plan nets €10 whether the buyer is in Germany or Hungary, and
    their total differs (€11.90, €12.70) because their own rate does.

    **A consumer is shown the VAT-inclusive figure; a business with a VIES-validated VAT number is shown
    net.** `display_mode` says which — read it, never derive it. The discriminator is **validation
    state**, not "has typed a VAT number": an unvalidated number is charged VAT (§2.3), so treating it
    as a business would understate what the customer pays.

    ⛔ **This endpoint rates; it never prices.** The caller passes amounts it already holds from the
    catalogue, so this cannot become a second source of prices that drifts from the first.

    ⭐ **Both figures always come back**, whichever one leads, so a frontend picks a field rather than
    multiplying by a rate. A rate applied in TypeScript is a float applied to money (§2.8) *and* a
    second implementation of the tax rules — one rounding rule away from the invoice, for ever.

    ⛔ **`indeterminate: true` means the supply could not be rated** (usually a member state with no
    `TaxRate` row) and the net figure is being returned with `notice: vat_at_checkout`. It is not an
    error to surface: the charge path refuses in that situation, correctly, but a pricing page that
    refused would go **blank for a whole country**. In the fallback `gross_total_minor` equals net and
    is never `0`, so a caller rendering the gross field unconditionally shows the price rather than a
    free product.

    Args:
        org_id (UUID | Unset):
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
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | TaxQuote]:
    """What these net prices look like to this customer, after VAT.

     ⚖️ **Net-constant pricing** (owner ruling 2026-08-04, `docs/34` §2.1a ruling 3, #1482). The
    advertised figure is **net** and VAT is added on top at the destination rate, so our revenue per
    sale is identical everywhere: a €10 plan nets €10 whether the buyer is in Germany or Hungary, and
    their total differs (€11.90, €12.70) because their own rate does.

    **A consumer is shown the VAT-inclusive figure; a business with a VIES-validated VAT number is shown
    net.** `display_mode` says which — read it, never derive it. The discriminator is **validation
    state**, not "has typed a VAT number": an unvalidated number is charged VAT (§2.3), so treating it
    as a business would understate what the customer pays.

    ⛔ **This endpoint rates; it never prices.** The caller passes amounts it already holds from the
    catalogue, so this cannot become a second source of prices that drifts from the first.

    ⭐ **Both figures always come back**, whichever one leads, so a frontend picks a field rather than
    multiplying by a rate. A rate applied in TypeScript is a float applied to money (§2.8) *and* a
    second implementation of the tax rules — one rounding rule away from the invoice, for ever.

    ⛔ **`indeterminate: true` means the supply could not be rated** (usually a member state with no
    `TaxRate` row) and the net figure is being returned with `notice: vat_at_checkout`. It is not an
    error to surface: the charge path refuses in that situation, correctly, but a pricing page that
    refused would go **blank for a whole country**. In the fallback `gross_total_minor` equals net and
    is never `0`, so a caller rendering the gross field unconditionally shows the price rather than a
    free product.

    Args:
        org_id (UUID | Unset):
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
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: TaxQuoteRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | TaxQuote | None:
    """What these net prices look like to this customer, after VAT.

     ⚖️ **Net-constant pricing** (owner ruling 2026-08-04, `docs/34` §2.1a ruling 3, #1482). The
    advertised figure is **net** and VAT is added on top at the destination rate, so our revenue per
    sale is identical everywhere: a €10 plan nets €10 whether the buyer is in Germany or Hungary, and
    their total differs (€11.90, €12.70) because their own rate does.

    **A consumer is shown the VAT-inclusive figure; a business with a VIES-validated VAT number is shown
    net.** `display_mode` says which — read it, never derive it. The discriminator is **validation
    state**, not "has typed a VAT number": an unvalidated number is charged VAT (§2.3), so treating it
    as a business would understate what the customer pays.

    ⛔ **This endpoint rates; it never prices.** The caller passes amounts it already holds from the
    catalogue, so this cannot become a second source of prices that drifts from the first.

    ⭐ **Both figures always come back**, whichever one leads, so a frontend picks a field rather than
    multiplying by a rate. A rate applied in TypeScript is a float applied to money (§2.8) *and* a
    second implementation of the tax rules — one rounding rule away from the invoice, for ever.

    ⛔ **`indeterminate: true` means the supply could not be rated** (usually a member state with no
    `TaxRate` row) and the net figure is being returned with `notice: vat_at_checkout`. It is not an
    error to surface: the charge path refuses in that situation, correctly, but a pricing page that
    refused would go **blank for a whole country**. In the fallback `gross_total_minor` equals net and
    is never `0`, so a caller rendering the gross field unconditionally shows the price rather than a
    free product.

    Args:
        org_id (UUID | Unset):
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
            org_id=org_id,
        )
    ).parsed
