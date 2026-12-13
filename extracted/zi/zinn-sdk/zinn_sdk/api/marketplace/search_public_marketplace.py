from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.marketplace_search_result import MarketplaceSearchResult
from ...models.search_public_marketplace_sort import SearchPublicMarketplaceSort
from ...types import UNSET, Response, Unset


def _get_kwargs(
    vertical: str,
    *,
    locale: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
    facet: list[str] | Unset = UNSET,
    price_min: int | Unset = UNSET,
    price_max: int | Unset = UNSET,
    currency: str | Unset = UNSET,
    sort: SearchPublicMarketplaceSort | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["locale"] = locale

    params["type"] = type_

    params["category"] = category

    params["q"] = q

    json_facet: list[str] | Unset = UNSET
    if not isinstance(facet, Unset):
        json_facet = facet

    params["facet"] = json_facet

    params["price_min"] = price_min

    params["price_max"] = price_max

    params["currency"] = currency

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/{vertical}/search".format(
            vertical=quote(str(vertical), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MarketplaceSearchResult | None:
    if response.status_code == 200:
        response_200 = MarketplaceSearchResult.from_dict(response.json())

        return response_200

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MarketplaceSearchResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
    facet: list[str] | Unset = UNSET,
    price_min: int | Unset = UNSET,
    price_max: int | Unset = UNSET,
    currency: str | Unset = UNSET,
    sort: SearchPublicMarketplaceSort | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | MarketplaceSearchResult]:
    """Filter, sort and page one vertical's live Zinn®s.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. step 4. Anonymous, single-variant, and
    answered entirely from the derived publication projection — never from the org-scoped authoring
    tables.

    ⛔ **The facet parameters are generic on purpose.** Fields are defined by staff in admin, so a typed
    parameter per filter would mean a spec change, an SDK regeneration and a deploy every time somebody
    added one — which is the exact property this milestone exists to remove. A filter is
    `facet=key:op:value`, repeated; values of the same key are OR-ed, different keys are AND-ed.

    ⛔ **A numeric filter requires `type`.** The promoted slot behind `da` holds a different field for
    every listing type, so asking `da:gte:50` across a whole vertical would compare a domain authority
    against whatever the next kind of listing stores in the same column — wrong, plausible, and
    impossible to notice. It is refused with 422.

    ⛔ **`declared`/`of` on every facet are not decoration.** A field added in schema v2 does not exist
    on v1 listings, so filtering on it silently excludes them and "DA ≥ 50" quietly becomes "and
    authored after the day DA was added". The two numbers are what let the page say "482 of 1,930 Zinn®s
    declare DA" instead of implying the other 1,448 failed the filter.

    ⛔ `total` is probed to 10,000 and `total_is_capped` says so. An exact count of a large filtered set
    costs as much as returning it.

    Args:
        vertical (str):
        locale (str | Unset):
        type_ (str | Unset):
        category (str | Unset):
        q (str | Unset):
        facet (list[str] | Unset):
        price_min (int | Unset):
        price_max (int | Unset):
        currency (str | Unset):  Example: USD.
        sort (SearchPublicMarketplaceSort | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSearchResult]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        locale=locale,
        type_=type_,
        category=category,
        q=q,
        facet=facet,
        price_min=price_min,
        price_max=price_max,
        currency=currency,
        sort=sort,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
    facet: list[str] | Unset = UNSET,
    price_min: int | Unset = UNSET,
    price_max: int | Unset = UNSET,
    currency: str | Unset = UNSET,
    sort: SearchPublicMarketplaceSort | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | MarketplaceSearchResult | None:
    """Filter, sort and page one vertical's live Zinn®s.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. step 4. Anonymous, single-variant, and
    answered entirely from the derived publication projection — never from the org-scoped authoring
    tables.

    ⛔ **The facet parameters are generic on purpose.** Fields are defined by staff in admin, so a typed
    parameter per filter would mean a spec change, an SDK regeneration and a deploy every time somebody
    added one — which is the exact property this milestone exists to remove. A filter is
    `facet=key:op:value`, repeated; values of the same key are OR-ed, different keys are AND-ed.

    ⛔ **A numeric filter requires `type`.** The promoted slot behind `da` holds a different field for
    every listing type, so asking `da:gte:50` across a whole vertical would compare a domain authority
    against whatever the next kind of listing stores in the same column — wrong, plausible, and
    impossible to notice. It is refused with 422.

    ⛔ **`declared`/`of` on every facet are not decoration.** A field added in schema v2 does not exist
    on v1 listings, so filtering on it silently excludes them and "DA ≥ 50" quietly becomes "and
    authored after the day DA was added". The two numbers are what let the page say "482 of 1,930 Zinn®s
    declare DA" instead of implying the other 1,448 failed the filter.

    ⛔ `total` is probed to 10,000 and `total_is_capped` says so. An exact count of a large filtered set
    costs as much as returning it.

    Args:
        vertical (str):
        locale (str | Unset):
        type_ (str | Unset):
        category (str | Unset):
        q (str | Unset):
        facet (list[str] | Unset):
        price_min (int | Unset):
        price_max (int | Unset):
        currency (str | Unset):  Example: USD.
        sort (SearchPublicMarketplaceSort | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSearchResult
    """

    return sync_detailed(
        vertical=vertical,
        client=client,
        locale=locale,
        type_=type_,
        category=category,
        q=q,
        facet=facet,
        price_min=price_min,
        price_max=price_max,
        currency=currency,
        sort=sort,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
    facet: list[str] | Unset = UNSET,
    price_min: int | Unset = UNSET,
    price_max: int | Unset = UNSET,
    currency: str | Unset = UNSET,
    sort: SearchPublicMarketplaceSort | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Response[Error | MarketplaceSearchResult]:
    """Filter, sort and page one vertical's live Zinn®s.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. step 4. Anonymous, single-variant, and
    answered entirely from the derived publication projection — never from the org-scoped authoring
    tables.

    ⛔ **The facet parameters are generic on purpose.** Fields are defined by staff in admin, so a typed
    parameter per filter would mean a spec change, an SDK regeneration and a deploy every time somebody
    added one — which is the exact property this milestone exists to remove. A filter is
    `facet=key:op:value`, repeated; values of the same key are OR-ed, different keys are AND-ed.

    ⛔ **A numeric filter requires `type`.** The promoted slot behind `da` holds a different field for
    every listing type, so asking `da:gte:50` across a whole vertical would compare a domain authority
    against whatever the next kind of listing stores in the same column — wrong, plausible, and
    impossible to notice. It is refused with 422.

    ⛔ **`declared`/`of` on every facet are not decoration.** A field added in schema v2 does not exist
    on v1 listings, so filtering on it silently excludes them and "DA ≥ 50" quietly becomes "and
    authored after the day DA was added". The two numbers are what let the page say "482 of 1,930 Zinn®s
    declare DA" instead of implying the other 1,448 failed the filter.

    ⛔ `total` is probed to 10,000 and `total_is_capped` says so. An exact count of a large filtered set
    costs as much as returning it.

    Args:
        vertical (str):
        locale (str | Unset):
        type_ (str | Unset):
        category (str | Unset):
        q (str | Unset):
        facet (list[str] | Unset):
        price_min (int | Unset):
        price_max (int | Unset):
        currency (str | Unset):  Example: USD.
        sort (SearchPublicMarketplaceSort | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MarketplaceSearchResult]
    """

    kwargs = _get_kwargs(
        vertical=vertical,
        locale=locale,
        type_=type_,
        category=category,
        q=q,
        facet=facet,
        price_min=price_min,
        price_max=price_max,
        currency=currency,
        sort=sort,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vertical: str,
    *,
    client: AuthenticatedClient | Client,
    locale: str | Unset = UNSET,
    type_: str | Unset = UNSET,
    category: str | Unset = UNSET,
    q: str | Unset = UNSET,
    facet: list[str] | Unset = UNSET,
    price_min: int | Unset = UNSET,
    price_max: int | Unset = UNSET,
    currency: str | Unset = UNSET,
    sort: SearchPublicMarketplaceSort | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = UNSET,
) -> Error | MarketplaceSearchResult | None:
    """Filter, sort and page one vertical's live Zinn®s.

     Members-only sections (adult) are absent for an anonymous caller and listed for a signed-in one
    (bearer token); such a response is Cache-Control private. step 4. Anonymous, single-variant, and
    answered entirely from the derived publication projection — never from the org-scoped authoring
    tables.

    ⛔ **The facet parameters are generic on purpose.** Fields are defined by staff in admin, so a typed
    parameter per filter would mean a spec change, an SDK regeneration and a deploy every time somebody
    added one — which is the exact property this milestone exists to remove. A filter is
    `facet=key:op:value`, repeated; values of the same key are OR-ed, different keys are AND-ed.

    ⛔ **A numeric filter requires `type`.** The promoted slot behind `da` holds a different field for
    every listing type, so asking `da:gte:50` across a whole vertical would compare a domain authority
    against whatever the next kind of listing stores in the same column — wrong, plausible, and
    impossible to notice. It is refused with 422.

    ⛔ **`declared`/`of` on every facet are not decoration.** A field added in schema v2 does not exist
    on v1 listings, so filtering on it silently excludes them and "DA ≥ 50" quietly becomes "and
    authored after the day DA was added". The two numbers are what let the page say "482 of 1,930 Zinn®s
    declare DA" instead of implying the other 1,448 failed the filter.

    ⛔ `total` is probed to 10,000 and `total_is_capped` says so. An exact count of a large filtered set
    costs as much as returning it.

    Args:
        vertical (str):
        locale (str | Unset):
        type_ (str | Unset):
        category (str | Unset):
        q (str | Unset):
        facet (list[str] | Unset):
        price_min (int | Unset):
        price_max (int | Unset):
        currency (str | Unset):  Example: USD.
        sort (SearchPublicMarketplaceSort | Unset):
        cursor (str | Unset):
        limit (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MarketplaceSearchResult
    """

    return (
        await asyncio_detailed(
            vertical=vertical,
            client=client,
            locale=locale,
            type_=type_,
            category=category,
            q=q,
            facet=facet,
            price_min=price_min,
            price_max=price_max,
            currency=currency,
            sort=sort,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
