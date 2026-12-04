from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.catalog_plan_list import CatalogPlanList
from ...models.error import Error
from ...models.list_catalog_plans_price_format import ListCatalogPlansPriceFormat
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    price_format: ListCatalogPlansPriceFormat | Unset = ListCatalogPlansPriceFormat.ROWS,
    locale: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["product_line"] = product_line

    params["currency"] = currency

    json_price_format: str | Unset = UNSET
    if not isinstance(price_format, Unset):
        json_price_format = price_format.value

    params["price_format"] = json_price_format

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/catalog/plans",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | CatalogPlanList | Error | None:
    if response.status_code == 200:
        response_200 = CatalogPlanList.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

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
) -> Response[Any | CatalogPlanList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    price_format: ListCatalogPlansPriceFormat | Unset = ListCatalogPlansPriceFormat.ROWS,
    locale: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | CatalogPlanList | Error]:
    """List the sellable plans with their prices.

     Returns every active plan with its current version's **resolved entitlements** (product-line
    defaults overlaid with the plan's own) and its list prices, in the stored currency and interval.
    Prices are integer minor units + an ISO currency code; USD is the base, and a derived, charm-rounded
    row is served for every enabled currency once the FX refresh has run. **Public** (#19).

    **`prices` is a multi-row array, one entry per (interval, currency)** — never a single pre-converted
    row. A client selects the entry matching the customer's chosen currency AND interval, and must
    render **nothing** rather than fall back to an amount in a different currency: a number in the wrong
    currency, or the right number under the wrong symbol, is worse than an absent price.

    **Each plan carries `plan_version_id`, the identifier that makes it purchasable.** A `hosting_plan`
    cart line pins a plan *version*, not a plan, so before this field existed a customer could browse
    the catalogue and had no way to buy anything in it. The full self-serve path is `POST /v1/carts` →
    `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan, plan_version_id, metadata: {interval}}` →
    `POST /v1/carts/{cartId}/checkout`. An **internal** plan is never listed here and the cart refuses
    it, so the unlimited staff plan cannot be self-served.

    Returned **whole, not cursor-paginated** — a deliberate, documented deviation matching
    `getTranslationBundle`: the catalogue is our own bounded content, and a pricing page or the pricing
    slider needs every tier at once, not 50 at a time. The response is bounded by a hard server-side
    cap; a catalogue that would exceed it is a `422` (it never silently truncates), which cannot happen
    with today's catalogue and exists only so unbounded future growth fails loudly.

    Cacheable exactly like `listProductLines` (strong `ETag` + `max-age=60`).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        price_format (ListCatalogPlansPriceFormat | Unset):  Default:
            ListCatalogPlansPriceFormat.ROWS.
        locale (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CatalogPlanList | Error]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
        price_format=price_format,
        locale=locale,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    price_format: ListCatalogPlansPriceFormat | Unset = ListCatalogPlansPriceFormat.ROWS,
    locale: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | CatalogPlanList | Error | None:
    """List the sellable plans with their prices.

     Returns every active plan with its current version's **resolved entitlements** (product-line
    defaults overlaid with the plan's own) and its list prices, in the stored currency and interval.
    Prices are integer minor units + an ISO currency code; USD is the base, and a derived, charm-rounded
    row is served for every enabled currency once the FX refresh has run. **Public** (#19).

    **`prices` is a multi-row array, one entry per (interval, currency)** — never a single pre-converted
    row. A client selects the entry matching the customer's chosen currency AND interval, and must
    render **nothing** rather than fall back to an amount in a different currency: a number in the wrong
    currency, or the right number under the wrong symbol, is worse than an absent price.

    **Each plan carries `plan_version_id`, the identifier that makes it purchasable.** A `hosting_plan`
    cart line pins a plan *version*, not a plan, so before this field existed a customer could browse
    the catalogue and had no way to buy anything in it. The full self-serve path is `POST /v1/carts` →
    `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan, plan_version_id, metadata: {interval}}` →
    `POST /v1/carts/{cartId}/checkout`. An **internal** plan is never listed here and the cart refuses
    it, so the unlimited staff plan cannot be self-served.

    Returned **whole, not cursor-paginated** — a deliberate, documented deviation matching
    `getTranslationBundle`: the catalogue is our own bounded content, and a pricing page or the pricing
    slider needs every tier at once, not 50 at a time. The response is bounded by a hard server-side
    cap; a catalogue that would exceed it is a `422` (it never silently truncates), which cannot happen
    with today's catalogue and exists only so unbounded future growth fails loudly.

    Cacheable exactly like `listProductLines` (strong `ETag` + `max-age=60`).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        price_format (ListCatalogPlansPriceFormat | Unset):  Default:
            ListCatalogPlansPriceFormat.ROWS.
        locale (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CatalogPlanList | Error
    """

    return sync_detailed(
        client=client,
        product_line=product_line,
        currency=currency,
        price_format=price_format,
        locale=locale,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    price_format: ListCatalogPlansPriceFormat | Unset = ListCatalogPlansPriceFormat.ROWS,
    locale: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | CatalogPlanList | Error]:
    """List the sellable plans with their prices.

     Returns every active plan with its current version's **resolved entitlements** (product-line
    defaults overlaid with the plan's own) and its list prices, in the stored currency and interval.
    Prices are integer minor units + an ISO currency code; USD is the base, and a derived, charm-rounded
    row is served for every enabled currency once the FX refresh has run. **Public** (#19).

    **`prices` is a multi-row array, one entry per (interval, currency)** — never a single pre-converted
    row. A client selects the entry matching the customer's chosen currency AND interval, and must
    render **nothing** rather than fall back to an amount in a different currency: a number in the wrong
    currency, or the right number under the wrong symbol, is worse than an absent price.

    **Each plan carries `plan_version_id`, the identifier that makes it purchasable.** A `hosting_plan`
    cart line pins a plan *version*, not a plan, so before this field existed a customer could browse
    the catalogue and had no way to buy anything in it. The full self-serve path is `POST /v1/carts` →
    `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan, plan_version_id, metadata: {interval}}` →
    `POST /v1/carts/{cartId}/checkout`. An **internal** plan is never listed here and the cart refuses
    it, so the unlimited staff plan cannot be self-served.

    Returned **whole, not cursor-paginated** — a deliberate, documented deviation matching
    `getTranslationBundle`: the catalogue is our own bounded content, and a pricing page or the pricing
    slider needs every tier at once, not 50 at a time. The response is bounded by a hard server-side
    cap; a catalogue that would exceed it is a `422` (it never silently truncates), which cannot happen
    with today's catalogue and exists only so unbounded future growth fails loudly.

    Cacheable exactly like `listProductLines` (strong `ETag` + `max-age=60`).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        price_format (ListCatalogPlansPriceFormat | Unset):  Default:
            ListCatalogPlansPriceFormat.ROWS.
        locale (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | CatalogPlanList | Error]
    """

    kwargs = _get_kwargs(
        product_line=product_line,
        currency=currency,
        price_format=price_format,
        locale=locale,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    product_line: str | Unset = UNSET,
    currency: str | Unset = UNSET,
    price_format: ListCatalogPlansPriceFormat | Unset = ListCatalogPlansPriceFormat.ROWS,
    locale: str | Unset = UNSET,
    if_none_match: str | Unset = UNSET,
) -> Any | CatalogPlanList | Error | None:
    """List the sellable plans with their prices.

     Returns every active plan with its current version's **resolved entitlements** (product-line
    defaults overlaid with the plan's own) and its list prices, in the stored currency and interval.
    Prices are integer minor units + an ISO currency code; USD is the base, and a derived, charm-rounded
    row is served for every enabled currency once the FX refresh has run. **Public** (#19).

    **`prices` is a multi-row array, one entry per (interval, currency)** — never a single pre-converted
    row. A client selects the entry matching the customer's chosen currency AND interval, and must
    render **nothing** rather than fall back to an amount in a different currency: a number in the wrong
    currency, or the right number under the wrong symbol, is worse than an absent price.

    **Each plan carries `plan_version_id`, the identifier that makes it purchasable.** A `hosting_plan`
    cart line pins a plan *version*, not a plan, so before this field existed a customer could browse
    the catalogue and had no way to buy anything in it. The full self-serve path is `POST /v1/carts` →
    `POST /v1/carts/{cartId}/lines` with `{kind: hosting_plan, plan_version_id, metadata: {interval}}` →
    `POST /v1/carts/{cartId}/checkout`. An **internal** plan is never listed here and the cart refuses
    it, so the unlimited staff plan cannot be self-served.

    Returned **whole, not cursor-paginated** — a deliberate, documented deviation matching
    `getTranslationBundle`: the catalogue is our own bounded content, and a pricing page or the pricing
    slider needs every tier at once, not 50 at a time. The response is bounded by a hard server-side
    cap; a catalogue that would exceed it is a `422` (it never silently truncates), which cannot happen
    with today's catalogue and exists only so unbounded future growth fails loudly.

    Cacheable exactly like `listProductLines` (strong `ETag` + `max-age=60`).
    **Cross-origin callers.** Besides zinndigital.com, this route answers the browsers of the hosting
    sites' on-page free trial — zinnhosting.com, zinnhosting.co.uk and the zinndigital country sites
    (`engine.api.trial_cors`, list generated from the product-sites registry into
    `engine/engine/api/trial_origins.json`). Exact origins only, never credentials; the route's own
    budgets, Turnstile and trial guard apply unchanged.

    Args:
        product_line (str | Unset):
        currency (str | Unset):
        price_format (ListCatalogPlansPriceFormat | Unset):  Default:
            ListCatalogPlansPriceFormat.ROWS.
        locale (str | Unset):
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | CatalogPlanList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            product_line=product_line,
            currency=currency,
            price_format=price_format,
            locale=locale,
            if_none_match=if_none_match,
        )
    ).parsed
