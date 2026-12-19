from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_tld_pricing_table_order import ListTldPricingTableOrder
from ...models.tld_pricing_table import TldPricingTable
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
    order: ListTldPricingTableOrder | Unset = ListTldPricingTableOrder.POPULARITY,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["q"] = q

    json_order: str | Unset = UNSET
    if not isinstance(order, Unset):
        json_order = order.value

    params["order"] = json_order

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/domains/tld-pricing",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | TldPricingTable | None:
    if response.status_code == 200:
        response_200 = TldPricingTable.from_dict(response.json())

        return response_200

    if response.status_code == 304:
        response_304 = cast(Any, None)
        return response_304

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Any | Error | TldPricingTable]:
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
    q: str | Unset = UNSET,
    order: ListTldPricingTableOrder | Unset = ListTldPricingTableOrder.POPULARITY,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | TldPricingTable]:
    """The TLD price table, flat, in the caller's currency.

     The **canonical** TLD price table and the one the dashboard's "Register a domain" reference table
    consumes. Flat integer minor units converted into the caller's display currency (`X-Zinn-Currency`,
    falling back to USD). `GET /v1/public/domains/tld-pricing` serves the same rows anonymously in a
    nullable `MoneyAmount` shape, cursor-paged; `GET /v1/domains/pricing` served them publicly and
    uncursored and was **retired in wave 8**.

    A reseller org (selected with `X-Zinn-Org`) is quoted its own price: `register_minor` and
    `renew_minor` carry the reseller domain discount ([A243], up to 15%, never under the owner's domain
    floor), the same figure the basket and the renewal charge use. Any other org sees retail.

    Authenticated, because it prices in the caller's currency. Cacheable per caller — strong `ETag` +
    `Cache-Control: private, max-age=60` + `Vary: X-Zinn-Currency, X-Zinn-Org`, so a shared cache can
    never hand one customer's currency to another.

    A TLD whose register, renew and transfer are not all priced is **omitted** rather than zero-filled:
    the flat shape has no null, and `$0.00` on a pricing screen is a false quote, not a missing value.

    **Cursor-paged and server-searched.** This was the last unbounded projection of the catalogue — the
    public reader has been paged and `/v1/domains/pricing` was retired for exactly this, which left the
    authenticated table returning every row in one body. `q` is a substring match on the label and
    tolerates a leading dot (`.shop` and `shop` find the same row).

    Ordered **most popular first** by default, matching the public table: the two show the same
    catalogue to the same person before and after they sign up, and opening one with `.com` and the
    other with `.ai` is the split warns about. `order=tld` gives the alphabetical reference view.

    ⚠️ **A page can be short.** The omit-if-unpriced rule above is applied *after* the window, so a page
    of 50 offers may carry 48 rows. Pagination is still correct — the cursor is taken from the last
    **offer** in the window, not the last row emitted — so follow `page.next_cursor` until
    `page.has_more` is false rather than stopping when a page looks short.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):
        order (ListTldPricingTableOrder | Unset):  Default: ListTldPricingTableOrder.POPULARITY.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | TldPricingTable]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        q=q,
        order=order,
        if_none_match=if_none_match,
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
    q: str | Unset = UNSET,
    order: ListTldPricingTableOrder | Unset = ListTldPricingTableOrder.POPULARITY,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | TldPricingTable | None:
    """The TLD price table, flat, in the caller's currency.

     The **canonical** TLD price table and the one the dashboard's "Register a domain" reference table
    consumes. Flat integer minor units converted into the caller's display currency (`X-Zinn-Currency`,
    falling back to USD). `GET /v1/public/domains/tld-pricing` serves the same rows anonymously in a
    nullable `MoneyAmount` shape, cursor-paged; `GET /v1/domains/pricing` served them publicly and
    uncursored and was **retired in wave 8**.

    A reseller org (selected with `X-Zinn-Org`) is quoted its own price: `register_minor` and
    `renew_minor` carry the reseller domain discount ([A243], up to 15%, never under the owner's domain
    floor), the same figure the basket and the renewal charge use. Any other org sees retail.

    Authenticated, because it prices in the caller's currency. Cacheable per caller — strong `ETag` +
    `Cache-Control: private, max-age=60` + `Vary: X-Zinn-Currency, X-Zinn-Org`, so a shared cache can
    never hand one customer's currency to another.

    A TLD whose register, renew and transfer are not all priced is **omitted** rather than zero-filled:
    the flat shape has no null, and `$0.00` on a pricing screen is a false quote, not a missing value.

    **Cursor-paged and server-searched.** This was the last unbounded projection of the catalogue — the
    public reader has been paged and `/v1/domains/pricing` was retired for exactly this, which left the
    authenticated table returning every row in one body. `q` is a substring match on the label and
    tolerates a leading dot (`.shop` and `shop` find the same row).

    Ordered **most popular first** by default, matching the public table: the two show the same
    catalogue to the same person before and after they sign up, and opening one with `.com` and the
    other with `.ai` is the split warns about. `order=tld` gives the alphabetical reference view.

    ⚠️ **A page can be short.** The omit-if-unpriced rule above is applied *after* the window, so a page
    of 50 offers may carry 48 rows. Pagination is still correct — the cursor is taken from the last
    **offer** in the window, not the last row emitted — so follow `page.next_cursor` until
    `page.has_more` is false rather than stopping when a page looks short.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):
        order (ListTldPricingTableOrder | Unset):  Default: ListTldPricingTableOrder.POPULARITY.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | TldPricingTable
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        q=q,
        order=order,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
    order: ListTldPricingTableOrder | Unset = ListTldPricingTableOrder.POPULARITY,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | TldPricingTable]:
    """The TLD price table, flat, in the caller's currency.

     The **canonical** TLD price table and the one the dashboard's "Register a domain" reference table
    consumes. Flat integer minor units converted into the caller's display currency (`X-Zinn-Currency`,
    falling back to USD). `GET /v1/public/domains/tld-pricing` serves the same rows anonymously in a
    nullable `MoneyAmount` shape, cursor-paged; `GET /v1/domains/pricing` served them publicly and
    uncursored and was **retired in wave 8**.

    A reseller org (selected with `X-Zinn-Org`) is quoted its own price: `register_minor` and
    `renew_minor` carry the reseller domain discount ([A243], up to 15%, never under the owner's domain
    floor), the same figure the basket and the renewal charge use. Any other org sees retail.

    Authenticated, because it prices in the caller's currency. Cacheable per caller — strong `ETag` +
    `Cache-Control: private, max-age=60` + `Vary: X-Zinn-Currency, X-Zinn-Org`, so a shared cache can
    never hand one customer's currency to another.

    A TLD whose register, renew and transfer are not all priced is **omitted** rather than zero-filled:
    the flat shape has no null, and `$0.00` on a pricing screen is a false quote, not a missing value.

    **Cursor-paged and server-searched.** This was the last unbounded projection of the catalogue — the
    public reader has been paged and `/v1/domains/pricing` was retired for exactly this, which left the
    authenticated table returning every row in one body. `q` is a substring match on the label and
    tolerates a leading dot (`.shop` and `shop` find the same row).

    Ordered **most popular first** by default, matching the public table: the two show the same
    catalogue to the same person before and after they sign up, and opening one with `.com` and the
    other with `.ai` is the split warns about. `order=tld` gives the alphabetical reference view.

    ⚠️ **A page can be short.** The omit-if-unpriced rule above is applied *after* the window, so a page
    of 50 offers may carry 48 rows. Pagination is still correct — the cursor is taken from the last
    **offer** in the window, not the last row emitted — so follow `page.next_cursor` until
    `page.has_more` is false rather than stopping when a page looks short.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):
        order (ListTldPricingTableOrder | Unset):  Default: ListTldPricingTableOrder.POPULARITY.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | TldPricingTable]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        q=q,
        order=order,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    q: str | Unset = UNSET,
    order: ListTldPricingTableOrder | Unset = ListTldPricingTableOrder.POPULARITY,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | TldPricingTable | None:
    """The TLD price table, flat, in the caller's currency.

     The **canonical** TLD price table and the one the dashboard's "Register a domain" reference table
    consumes. Flat integer minor units converted into the caller's display currency (`X-Zinn-Currency`,
    falling back to USD). `GET /v1/public/domains/tld-pricing` serves the same rows anonymously in a
    nullable `MoneyAmount` shape, cursor-paged; `GET /v1/domains/pricing` served them publicly and
    uncursored and was **retired in wave 8**.

    A reseller org (selected with `X-Zinn-Org`) is quoted its own price: `register_minor` and
    `renew_minor` carry the reseller domain discount ([A243], up to 15%, never under the owner's domain
    floor), the same figure the basket and the renewal charge use. Any other org sees retail.

    Authenticated, because it prices in the caller's currency. Cacheable per caller — strong `ETag` +
    `Cache-Control: private, max-age=60` + `Vary: X-Zinn-Currency, X-Zinn-Org`, so a shared cache can
    never hand one customer's currency to another.

    A TLD whose register, renew and transfer are not all priced is **omitted** rather than zero-filled:
    the flat shape has no null, and `$0.00` on a pricing screen is a false quote, not a missing value.

    **Cursor-paged and server-searched.** This was the last unbounded projection of the catalogue — the
    public reader has been paged and `/v1/domains/pricing` was retired for exactly this, which left the
    authenticated table returning every row in one body. `q` is a substring match on the label and
    tolerates a leading dot (`.shop` and `shop` find the same row).

    Ordered **most popular first** by default, matching the public table: the two show the same
    catalogue to the same person before and after they sign up, and opening one with `.com` and the
    other with `.ai` is the split warns about. `order=tld` gives the alphabetical reference view.

    ⚠️ **A page can be short.** The omit-if-unpriced rule above is applied *after* the window, so a page
    of 50 offers may carry 48 rows. Pagination is still correct — the cursor is taken from the last
    **offer** in the window, not the last row emitted — so follow `page.next_cursor` until
    `page.has_more` is false rather than stopping when a page looks short.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        q (str | Unset):
        order (ListTldPricingTableOrder | Unset):  Default: ListTldPricingTableOrder.POPULARITY.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | TldPricingTable
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            q=q,
            order=order,
            if_none_match=if_none_match,
        )
    ).parsed
