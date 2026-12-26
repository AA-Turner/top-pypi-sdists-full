from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.aged_domain_page import AgedDomainPage
from ...models.error import Error
from ...models.list_aged_domains_per_page import ListAgedDomainsPerPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListAgedDomainsPerPage | Unset = ListAgedDomainsPerPage.VALUE_50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["tld"] = tld

    params["language"] = language

    params["category"] = category

    params["locale"] = locale

    params["min_dr"] = min_dr

    params["max_dr"] = max_dr

    params["min_price"] = min_price

    params["max_price"] = max_price

    params["sort"] = sort

    params["page"] = page

    json_per_page: int | Unset = UNSET
    if not isinstance(per_page, Unset):
        json_per_page = per_page.value

    params["per_page"] = json_per_page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/marketplace/aged-domains",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgedDomainPage | Error | None:
    if response.status_code == 200:
        response_200 = AgedDomainPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgedDomainPage | Error]:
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
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListAgedDomainsPerPage | Unset = ListAgedDomainsPerPage.VALUE_50,
) -> Response[AgedDomainPage | Error]:
    """Search the aged domains on sale (signed in).

     V1's aged-domain shop, mirrored HOURLY (a conditional read of V1's export; a sold domain leaves
    within the hour). Every filter V1 has: `q` (domain or description), `tld`, `language`, `category`,
    `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `added_year` and `price` (USD), flags
    `indexed`, `wiki`, `gnews` (`1`), `sort` (`dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `price`,
    `added_year`, `domain`; prefix `-` for descending; unmeasured values sort last), `page`, `per_page`
    (25, 50 or 100). Prices are the supplier list price with no markup. Requires authentication — any
    signed-in user.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        locale (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListAgedDomainsPerPage | Unset):  Default: ListAgedDomainsPerPage.VALUE_50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        tld=tld,
        language=language,
        category=category,
        locale=locale,
        min_dr=min_dr,
        max_dr=max_dr,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        per_page=per_page,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListAgedDomainsPerPage | Unset = ListAgedDomainsPerPage.VALUE_50,
) -> AgedDomainPage | Error | None:
    """Search the aged domains on sale (signed in).

     V1's aged-domain shop, mirrored HOURLY (a conditional read of V1's export; a sold domain leaves
    within the hour). Every filter V1 has: `q` (domain or description), `tld`, `language`, `category`,
    `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `added_year` and `price` (USD), flags
    `indexed`, `wiki`, `gnews` (`1`), `sort` (`dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `price`,
    `added_year`, `domain`; prefix `-` for descending; unmeasured values sort last), `page`, `per_page`
    (25, 50 or 100). Prices are the supplier list price with no markup. Requires authentication — any
    signed-in user.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        locale (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListAgedDomainsPerPage | Unset):  Default: ListAgedDomainsPerPage.VALUE_50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPage | Error
    """

    return sync_detailed(
        client=client,
        q=q,
        tld=tld,
        language=language,
        category=category,
        locale=locale,
        min_dr=min_dr,
        max_dr=max_dr,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        per_page=per_page,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListAgedDomainsPerPage | Unset = ListAgedDomainsPerPage.VALUE_50,
) -> Response[AgedDomainPage | Error]:
    """Search the aged domains on sale (signed in).

     V1's aged-domain shop, mirrored HOURLY (a conditional read of V1's export; a sold domain leaves
    within the hour). Every filter V1 has: `q` (domain or description), `tld`, `language`, `category`,
    `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `added_year` and `price` (USD), flags
    `indexed`, `wiki`, `gnews` (`1`), `sort` (`dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `price`,
    `added_year`, `domain`; prefix `-` for descending; unmeasured values sort last), `page`, `per_page`
    (25, 50 or 100). Prices are the supplier list price with no markup. Requires authentication — any
    signed-in user.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        locale (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListAgedDomainsPerPage | Unset):  Default: ListAgedDomainsPerPage.VALUE_50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPage | Error]
    """

    kwargs = _get_kwargs(
        q=q,
        tld=tld,
        language=language,
        category=category,
        locale=locale,
        min_dr=min_dr,
        max_dr=max_dr,
        min_price=min_price,
        max_price=max_price,
        sort=sort,
        page=page,
        per_page=per_page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    q: str | Unset = UNSET,
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    locale: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListAgedDomainsPerPage | Unset = ListAgedDomainsPerPage.VALUE_50,
) -> AgedDomainPage | Error | None:
    """Search the aged domains on sale (signed in).

     V1's aged-domain shop, mirrored HOURLY (a conditional read of V1's export; a sold domain leaves
    within the hour). Every filter V1 has: `q` (domain or description), `tld`, `language`, `category`,
    `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `added_year` and `price` (USD), flags
    `indexed`, `wiki`, `gnews` (`1`), `sort` (`dr`, `da`, `tf`, `cf`, `rd`, `uniques`, `price`,
    `added_year`, `domain`; prefix `-` for descending; unmeasured values sort last), `page`, `per_page`
    (25, 50 or 100). Prices are the supplier list price with no markup. Requires authentication — any
    signed-in user.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        locale (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListAgedDomainsPerPage | Unset):  Default: ListAgedDomainsPerPage.VALUE_50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            tld=tld,
            language=language,
            category=category,
            locale=locale,
            min_dr=min_dr,
            max_dr=max_dr,
            min_price=min_price,
            max_price=max_price,
            sort=sort,
            page=page,
            per_page=per_page,
        )
    ).parsed
