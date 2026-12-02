from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_public_tld_pricing_category import ListPublicTldPricingCategory
from ...models.list_public_tld_pricing_order import ListPublicTldPricingOrder
from ...models.public_tld_pricing_page import PublicTldPricingPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    category: ListPublicTldPricingCategory | Unset = UNSET,
    order: ListPublicTldPricingOrder | Unset = ListPublicTldPricingOrder.POPULARITY,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    if_none_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_none_match, Unset):
        headers["If-None-Match"] = str(if_none_match)

    params: dict[str, Any] = {}

    params["q"] = q

    json_category: str | Unset = UNSET
    if not isinstance(category, Unset):
        json_category = category.value

    params["category"] = json_category

    json_order: str | Unset = UNSET
    if not isinstance(order, Unset):
        json_order = order.value

    params["order"] = json_order

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/domains/tld-pricing",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PublicTldPricingPage | None:
    if response.status_code == 200:
        response_200 = PublicTldPricingPage.from_dict(response.json())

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
) -> Response[Any | Error | PublicTldPricingPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: ListPublicTldPricingCategory | Unset = UNSET,
    order: ListPublicTldPricingOrder | Unset = ListPublicTldPricingOrder.POPULARITY,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicTldPricingPage]:
    """The public, searchable TLD price table.

     The crawlable price surface `docs/31` §5.1 specifies and nothing served: what every extension we
    sell costs to **register, renew and transfer**, plus the registry policy a buyer needs (min/max
    years, WHOIS privacy, IDN, restore, whether a transfer grants a year, and any residency
    restriction). No account, no cart, no registrar call — a cached read of platform-global reference
    data.

    **Cursor-paged and searched server-side**, which is now the only public shape: the older
    `listTldPricing` (`GET /v1/domains/pricing`) returned the whole catalogue in one uncursored body and
    was **retired in wave 8** (issue #845). That was fine at fifteen TLDs and was issue #466 all over
    again at the ~1,500 the registrar sync imports — on an unauthenticated endpoint, which is the worst
    place to have one. `q` is a substring match on the label and tolerates a leading dot (`.shop` and
    `shop` find the same row). Ordered **most popular first** by default, because a visitor who has
    decided nothing wants `.com` before `.zuerich`; `order=tld` gives the alphabetical reference view.
    Inactive offers are never returned.

    `summary` appears on the **first page only** and carries `active` — how many extensions we sell,
    *counted*. Any surface stating "search across N extensions" must read it: a hardcoded number is a
    public claim that goes stale the first time the sync deactivates a registry. `matched` is the same
    count under the current filter, so a page can say both without either being wrong.

    `related` appears when `q` names an extension we actually sell, and carries the neighbours worth
    offering beside it — `.shop` returns `.store` and `.online` with their real prices — each row
    stamped with `related_kind` so the surface can make the *argument* rather than list names. Ranked by
    the same code as the domain-search upsell grid, and unlike that grid it costs **no registrar call**:
    a price table is a browse, not an availability check.

    Prices are USD, the catalogue's authored currency (`docs/29`); a public surface converts for
    display. Cacheable — strong `ETag` + `Cache-Control: public, max-age=60`.

    Args:
        q (str | Unset):
        category (ListPublicTldPricingCategory | Unset):
        order (ListPublicTldPricingOrder | Unset):  Default: ListPublicTldPricingOrder.POPULARITY.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicTldPricingPage]
    """

    kwargs = _get_kwargs(
        q=q,
        category=category,
        order=order,
        cursor=cursor,
        limit=limit,
        if_none_match=if_none_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: ListPublicTldPricingCategory | Unset = UNSET,
    order: ListPublicTldPricingOrder | Unset = ListPublicTldPricingOrder.POPULARITY,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicTldPricingPage | None:
    """The public, searchable TLD price table.

     The crawlable price surface `docs/31` §5.1 specifies and nothing served: what every extension we
    sell costs to **register, renew and transfer**, plus the registry policy a buyer needs (min/max
    years, WHOIS privacy, IDN, restore, whether a transfer grants a year, and any residency
    restriction). No account, no cart, no registrar call — a cached read of platform-global reference
    data.

    **Cursor-paged and searched server-side**, which is now the only public shape: the older
    `listTldPricing` (`GET /v1/domains/pricing`) returned the whole catalogue in one uncursored body and
    was **retired in wave 8** (issue #845). That was fine at fifteen TLDs and was issue #466 all over
    again at the ~1,500 the registrar sync imports — on an unauthenticated endpoint, which is the worst
    place to have one. `q` is a substring match on the label and tolerates a leading dot (`.shop` and
    `shop` find the same row). Ordered **most popular first** by default, because a visitor who has
    decided nothing wants `.com` before `.zuerich`; `order=tld` gives the alphabetical reference view.
    Inactive offers are never returned.

    `summary` appears on the **first page only** and carries `active` — how many extensions we sell,
    *counted*. Any surface stating "search across N extensions" must read it: a hardcoded number is a
    public claim that goes stale the first time the sync deactivates a registry. `matched` is the same
    count under the current filter, so a page can say both without either being wrong.

    `related` appears when `q` names an extension we actually sell, and carries the neighbours worth
    offering beside it — `.shop` returns `.store` and `.online` with their real prices — each row
    stamped with `related_kind` so the surface can make the *argument* rather than list names. Ranked by
    the same code as the domain-search upsell grid, and unlike that grid it costs **no registrar call**:
    a price table is a browse, not an availability check.

    Prices are USD, the catalogue's authored currency (`docs/29`); a public surface converts for
    display. Cacheable — strong `ETag` + `Cache-Control: public, max-age=60`.

    Args:
        q (str | Unset):
        category (ListPublicTldPricingCategory | Unset):
        order (ListPublicTldPricingOrder | Unset):  Default: ListPublicTldPricingOrder.POPULARITY.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicTldPricingPage
    """

    return sync_detailed(
        client=client,
        q=q,
        category=category,
        order=order,
        cursor=cursor,
        limit=limit,
        if_none_match=if_none_match,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: ListPublicTldPricingCategory | Unset = UNSET,
    order: ListPublicTldPricingOrder | Unset = ListPublicTldPricingOrder.POPULARITY,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    if_none_match: str | Unset = UNSET,
) -> Response[Any | Error | PublicTldPricingPage]:
    """The public, searchable TLD price table.

     The crawlable price surface `docs/31` §5.1 specifies and nothing served: what every extension we
    sell costs to **register, renew and transfer**, plus the registry policy a buyer needs (min/max
    years, WHOIS privacy, IDN, restore, whether a transfer grants a year, and any residency
    restriction). No account, no cart, no registrar call — a cached read of platform-global reference
    data.

    **Cursor-paged and searched server-side**, which is now the only public shape: the older
    `listTldPricing` (`GET /v1/domains/pricing`) returned the whole catalogue in one uncursored body and
    was **retired in wave 8** (issue #845). That was fine at fifteen TLDs and was issue #466 all over
    again at the ~1,500 the registrar sync imports — on an unauthenticated endpoint, which is the worst
    place to have one. `q` is a substring match on the label and tolerates a leading dot (`.shop` and
    `shop` find the same row). Ordered **most popular first** by default, because a visitor who has
    decided nothing wants `.com` before `.zuerich`; `order=tld` gives the alphabetical reference view.
    Inactive offers are never returned.

    `summary` appears on the **first page only** and carries `active` — how many extensions we sell,
    *counted*. Any surface stating "search across N extensions" must read it: a hardcoded number is a
    public claim that goes stale the first time the sync deactivates a registry. `matched` is the same
    count under the current filter, so a page can say both without either being wrong.

    `related` appears when `q` names an extension we actually sell, and carries the neighbours worth
    offering beside it — `.shop` returns `.store` and `.online` with their real prices — each row
    stamped with `related_kind` so the surface can make the *argument* rather than list names. Ranked by
    the same code as the domain-search upsell grid, and unlike that grid it costs **no registrar call**:
    a price table is a browse, not an availability check.

    Prices are USD, the catalogue's authored currency (`docs/29`); a public surface converts for
    display. Cacheable — strong `ETag` + `Cache-Control: public, max-age=60`.

    Args:
        q (str | Unset):
        category (ListPublicTldPricingCategory | Unset):
        order (ListPublicTldPricingOrder | Unset):  Default: ListPublicTldPricingOrder.POPULARITY.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PublicTldPricingPage]
    """

    kwargs = _get_kwargs(
        q=q,
        category=category,
        order=order,
        cursor=cursor,
        limit=limit,
        if_none_match=if_none_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    category: ListPublicTldPricingCategory | Unset = UNSET,
    order: ListPublicTldPricingOrder | Unset = ListPublicTldPricingOrder.POPULARITY,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    if_none_match: str | Unset = UNSET,
) -> Any | Error | PublicTldPricingPage | None:
    """The public, searchable TLD price table.

     The crawlable price surface `docs/31` §5.1 specifies and nothing served: what every extension we
    sell costs to **register, renew and transfer**, plus the registry policy a buyer needs (min/max
    years, WHOIS privacy, IDN, restore, whether a transfer grants a year, and any residency
    restriction). No account, no cart, no registrar call — a cached read of platform-global reference
    data.

    **Cursor-paged and searched server-side**, which is now the only public shape: the older
    `listTldPricing` (`GET /v1/domains/pricing`) returned the whole catalogue in one uncursored body and
    was **retired in wave 8** (issue #845). That was fine at fifteen TLDs and was issue #466 all over
    again at the ~1,500 the registrar sync imports — on an unauthenticated endpoint, which is the worst
    place to have one. `q` is a substring match on the label and tolerates a leading dot (`.shop` and
    `shop` find the same row). Ordered **most popular first** by default, because a visitor who has
    decided nothing wants `.com` before `.zuerich`; `order=tld` gives the alphabetical reference view.
    Inactive offers are never returned.

    `summary` appears on the **first page only** and carries `active` — how many extensions we sell,
    *counted*. Any surface stating "search across N extensions" must read it: a hardcoded number is a
    public claim that goes stale the first time the sync deactivates a registry. `matched` is the same
    count under the current filter, so a page can say both without either being wrong.

    `related` appears when `q` names an extension we actually sell, and carries the neighbours worth
    offering beside it — `.shop` returns `.store` and `.online` with their real prices — each row
    stamped with `related_kind` so the surface can make the *argument* rather than list names. Ranked by
    the same code as the domain-search upsell grid, and unlike that grid it costs **no registrar call**:
    a price table is a browse, not an availability check.

    Prices are USD, the catalogue's authored currency (`docs/29`); a public surface converts for
    display. Cacheable — strong `ETag` + `Cache-Control: public, max-age=60`.

    Args:
        q (str | Unset):
        category (ListPublicTldPricingCategory | Unset):
        order (ListPublicTldPricingOrder | Unset):  Default: ListPublicTldPricingOrder.POPULARITY.
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        if_none_match (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PublicTldPricingPage
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            category=category,
            order=order,
            cursor=cursor,
            limit=limit,
            if_none_match=if_none_match,
        )
    ).parsed
