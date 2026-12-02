from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.aged_domain_public_page import AgedDomainPublicPage
from ...models.list_public_aged_domains_indexed import ListPublicAgedDomainsIndexed
from ...models.list_public_aged_domains_per_page import ListPublicAgedDomainsPerPage
from ...models.list_public_aged_domains_wiki import ListPublicAgedDomainsWiki
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    q: str | Unset = UNSET,
    tld: str | Unset = UNSET,
    language: str | Unset = UNSET,
    category: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_rd: int | Unset = UNSET,
    max_added_year: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    indexed: ListPublicAgedDomainsIndexed | Unset = UNSET,
    wiki: ListPublicAgedDomainsWiki | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListPublicAgedDomainsPerPage | Unset = ListPublicAgedDomainsPerPage.VALUE_24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["q"] = q

    params["tld"] = tld

    params["language"] = language

    params["category"] = category

    params["min_dr"] = min_dr

    params["max_dr"] = max_dr

    params["min_tf"] = min_tf

    params["min_rd"] = min_rd

    params["max_added_year"] = max_added_year

    params["min_price"] = min_price

    params["max_price"] = max_price

    json_indexed: str | Unset = UNSET
    if not isinstance(indexed, Unset):
        json_indexed = indexed.value

    params["indexed"] = json_indexed

    json_wiki: str | Unset = UNSET
    if not isinstance(wiki, Unset):
        json_wiki = wiki.value

    params["wiki"] = json_wiki

    params["sort"] = sort

    params["page"] = page

    json_per_page: int | Unset = UNSET
    if not isinstance(per_page, Unset):
        json_per_page = per_page.value

    params["per_page"] = json_per_page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/aged-domains",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgedDomainPublicPage | None:
    if response.status_code == 200:
        response_200 = AgedDomainPublicPage.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgedDomainPublicPage]:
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
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_rd: int | Unset = UNSET,
    max_added_year: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    indexed: ListPublicAgedDomainsIndexed | Unset = UNSET,
    wiki: ListPublicAgedDomainsWiki | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListPublicAgedDomainsPerPage | Unset = ListPublicAgedDomainsPerPage.VALUE_24,
) -> Response[AgedDomainPublicPage]:
    """The aged domains on sale, filtered, sorted and paged, every row masked (public).

     MKTDOMAINS (owner 2026-11-02) — what zinndigital.com/marketplace/domains renders: the same stock,
    filters and sort as `listAgedDomains`, for a visitor who is not signed in. ⛔ No domain is NAMED —
    each row carries `masked_domain` and the `id` the app's detail page (`getAgedDomain`, signed in)
    opens; that page runs the live check and the checkout (docs/1107 §3, §5). `q` matches the
    description only and `sort=domain` falls back to `-dr`, so the name cannot be recovered a letter at
    a time. Filters: `q`, `tld`, `language`, `category`, `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`,
    `uniques`, `added_year` and `price` (USD), flags `indexed`, `wiki`, `gnews` (`1`); `sort` as
    `listAgedDomains` except `domain`; `per_page` 24, 48 or 96. Prices are the supplier list price with
    no markup (owner D55), integer USD minor units. Cached 5 minutes per query, facets 15 minutes; no
    authentication.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_tf (int | Unset):
        min_rd (int | Unset):
        max_added_year (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        indexed (ListPublicAgedDomainsIndexed | Unset):
        wiki (ListPublicAgedDomainsWiki | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListPublicAgedDomainsPerPage | Unset):  Default:
            ListPublicAgedDomainsPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPublicPage]
    """

    kwargs = _get_kwargs(
        q=q,
        tld=tld,
        language=language,
        category=category,
        min_dr=min_dr,
        max_dr=max_dr,
        min_tf=min_tf,
        min_rd=min_rd,
        max_added_year=max_added_year,
        min_price=min_price,
        max_price=max_price,
        indexed=indexed,
        wiki=wiki,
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
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_rd: int | Unset = UNSET,
    max_added_year: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    indexed: ListPublicAgedDomainsIndexed | Unset = UNSET,
    wiki: ListPublicAgedDomainsWiki | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListPublicAgedDomainsPerPage | Unset = ListPublicAgedDomainsPerPage.VALUE_24,
) -> AgedDomainPublicPage | None:
    """The aged domains on sale, filtered, sorted and paged, every row masked (public).

     MKTDOMAINS (owner 2026-11-02) — what zinndigital.com/marketplace/domains renders: the same stock,
    filters and sort as `listAgedDomains`, for a visitor who is not signed in. ⛔ No domain is NAMED —
    each row carries `masked_domain` and the `id` the app's detail page (`getAgedDomain`, signed in)
    opens; that page runs the live check and the checkout (docs/1107 §3, §5). `q` matches the
    description only and `sort=domain` falls back to `-dr`, so the name cannot be recovered a letter at
    a time. Filters: `q`, `tld`, `language`, `category`, `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`,
    `uniques`, `added_year` and `price` (USD), flags `indexed`, `wiki`, `gnews` (`1`); `sort` as
    `listAgedDomains` except `domain`; `per_page` 24, 48 or 96. Prices are the supplier list price with
    no markup (owner D55), integer USD minor units. Cached 5 minutes per query, facets 15 minutes; no
    authentication.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_tf (int | Unset):
        min_rd (int | Unset):
        max_added_year (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        indexed (ListPublicAgedDomainsIndexed | Unset):
        wiki (ListPublicAgedDomainsWiki | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListPublicAgedDomainsPerPage | Unset):  Default:
            ListPublicAgedDomainsPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPublicPage
    """

    return sync_detailed(
        client=client,
        q=q,
        tld=tld,
        language=language,
        category=category,
        min_dr=min_dr,
        max_dr=max_dr,
        min_tf=min_tf,
        min_rd=min_rd,
        max_added_year=max_added_year,
        min_price=min_price,
        max_price=max_price,
        indexed=indexed,
        wiki=wiki,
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
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_rd: int | Unset = UNSET,
    max_added_year: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    indexed: ListPublicAgedDomainsIndexed | Unset = UNSET,
    wiki: ListPublicAgedDomainsWiki | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListPublicAgedDomainsPerPage | Unset = ListPublicAgedDomainsPerPage.VALUE_24,
) -> Response[AgedDomainPublicPage]:
    """The aged domains on sale, filtered, sorted and paged, every row masked (public).

     MKTDOMAINS (owner 2026-11-02) — what zinndigital.com/marketplace/domains renders: the same stock,
    filters and sort as `listAgedDomains`, for a visitor who is not signed in. ⛔ No domain is NAMED —
    each row carries `masked_domain` and the `id` the app's detail page (`getAgedDomain`, signed in)
    opens; that page runs the live check and the checkout (docs/1107 §3, §5). `q` matches the
    description only and `sort=domain` falls back to `-dr`, so the name cannot be recovered a letter at
    a time. Filters: `q`, `tld`, `language`, `category`, `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`,
    `uniques`, `added_year` and `price` (USD), flags `indexed`, `wiki`, `gnews` (`1`); `sort` as
    `listAgedDomains` except `domain`; `per_page` 24, 48 or 96. Prices are the supplier list price with
    no markup (owner D55), integer USD minor units. Cached 5 minutes per query, facets 15 minutes; no
    authentication.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_tf (int | Unset):
        min_rd (int | Unset):
        max_added_year (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        indexed (ListPublicAgedDomainsIndexed | Unset):
        wiki (ListPublicAgedDomainsWiki | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListPublicAgedDomainsPerPage | Unset):  Default:
            ListPublicAgedDomainsPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgedDomainPublicPage]
    """

    kwargs = _get_kwargs(
        q=q,
        tld=tld,
        language=language,
        category=category,
        min_dr=min_dr,
        max_dr=max_dr,
        min_tf=min_tf,
        min_rd=min_rd,
        max_added_year=max_added_year,
        min_price=min_price,
        max_price=max_price,
        indexed=indexed,
        wiki=wiki,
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
    min_dr: int | Unset = UNSET,
    max_dr: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_rd: int | Unset = UNSET,
    max_added_year: int | Unset = UNSET,
    min_price: str | Unset = UNSET,
    max_price: str | Unset = UNSET,
    indexed: ListPublicAgedDomainsIndexed | Unset = UNSET,
    wiki: ListPublicAgedDomainsWiki | Unset = UNSET,
    sort: str | Unset = "-dr",
    page: int | Unset = 1,
    per_page: ListPublicAgedDomainsPerPage | Unset = ListPublicAgedDomainsPerPage.VALUE_24,
) -> AgedDomainPublicPage | None:
    """The aged domains on sale, filtered, sorted and paged, every row masked (public).

     MKTDOMAINS (owner 2026-11-02) — what zinndigital.com/marketplace/domains renders: the same stock,
    filters and sort as `listAgedDomains`, for a visitor who is not signed in. ⛔ No domain is NAMED —
    each row carries `masked_domain` and the `id` the app's detail page (`getAgedDomain`, signed in)
    opens; that page runs the live check and the checkout (docs/1107 §3, §5). `q` matches the
    description only and `sort=domain` falls back to `-dr`, so the name cannot be recovered a letter at
    a time. Filters: `q`, `tld`, `language`, `category`, `min_`/`max_` for `dr`, `da`, `tf`, `cf`, `rd`,
    `uniques`, `added_year` and `price` (USD), flags `indexed`, `wiki`, `gnews` (`1`); `sort` as
    `listAgedDomains` except `domain`; `per_page` 24, 48 or 96. Prices are the supplier list price with
    no markup (owner D55), integer USD minor units. Cached 5 minutes per query, facets 15 minutes; no
    authentication.

    Args:
        q (str | Unset):
        tld (str | Unset):
        language (str | Unset):
        category (str | Unset):
        min_dr (int | Unset):
        max_dr (int | Unset):
        min_tf (int | Unset):
        min_rd (int | Unset):
        max_added_year (int | Unset):
        min_price (str | Unset):
        max_price (str | Unset):
        indexed (ListPublicAgedDomainsIndexed | Unset):
        wiki (ListPublicAgedDomainsWiki | Unset):
        sort (str | Unset):  Default: '-dr'.
        page (int | Unset):  Default: 1.
        per_page (ListPublicAgedDomainsPerPage | Unset):  Default:
            ListPublicAgedDomainsPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgedDomainPublicPage
    """

    return (
        await asyncio_detailed(
            client=client,
            q=q,
            tld=tld,
            language=language,
            category=category,
            min_dr=min_dr,
            max_dr=max_dr,
            min_tf=min_tf,
            min_rd=min_rd,
            max_added_year=max_added_year,
            min_price=min_price,
            max_price=max_price,
            indexed=indexed,
            wiki=wiki,
            sort=sort,
            page=page,
            per_page=per_page,
        )
    ).parsed
