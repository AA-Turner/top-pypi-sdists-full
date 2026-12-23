from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.guest_post_site_page import GuestPostSitePage
from ...models.list_public_guest_post_sites_per_page import ListPublicGuestPostSitesPerPage
from ...models.list_public_guest_post_sites_sort import ListPublicGuestPostSitesSort
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    language: str | Unset = UNSET,
    country: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
    link_type: str | Unset = UNSET,
    niche: str | Unset = UNSET,
    min_traffic: int | Unset = UNSET,
    min_da: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_cf: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    sort: ListPublicGuestPostSitesSort | Unset = ListPublicGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListPublicGuestPostSitesPerPage | Unset = ListPublicGuestPostSitesPerPage.VALUE_24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["language"] = language

    params["country"] = country

    params["min_dr"] = min_dr

    params["max_price_minor"] = max_price_minor

    params["link_type"] = link_type

    params["niche"] = niche

    params["min_traffic"] = min_traffic

    params["min_da"] = min_da

    params["min_tf"] = min_tf

    params["min_cf"] = min_cf

    params["max_spam"] = max_spam

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params["page"] = page

    json_per_page: int | Unset = UNSET
    if not isinstance(per_page, Unset):
        json_per_page = per_page.value

    params["per_page"] = json_per_page

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/guest-post-sites",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> GuestPostSitePage | None:
    if response.status_code == 200:
        response_200 = GuestPostSitePage.from_dict(response.json())

        return response_200

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[GuestPostSitePage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    language: str | Unset = UNSET,
    country: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
    link_type: str | Unset = UNSET,
    niche: str | Unset = UNSET,
    min_traffic: int | Unset = UNSET,
    min_da: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_cf: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    sort: ListPublicGuestPostSitesSort | Unset = ListPublicGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListPublicGuestPostSitesPerPage | Unset = ListPublicGuestPostSitesPerPage.VALUE_24,
) -> Response[GuestPostSitePage]:
    """Guest-post sites on sale, filtered, sorted and paged, every row blurred (public).

     The guest-post sites from ZinnHub's site-listings feed (synced hourly), for a visitor who is not
    signed in. ⛔ No site is NAMED: every row is `label` "Site 12" (its number) with `domain`,
    `domain_ascii`, `name` and `sample_url` null and `revealed: false`, even when a bearer token is sent
    (this endpoint reads no credentials at all). No filter or sort reads the real domain, so it cannot
    be probed. Filters: `language`, `country`, `min_dr`, `max_price_minor`, `link_type`, and `niche`,
    `min_traffic`, `min_da`, `min_tf`, `min_cf`, `max_spam`; `sort` `dr` (default), `price` or `newest`;
    `per_page` 24, 48 or 96. Prices are integer minor units of `currency`, before VAT. Cached 5 minutes;
    no authentication.

    Args:
        language (str | Unset):
        country (str | Unset):
        min_dr (int | Unset):
        max_price_minor (int | Unset):
        link_type (str | Unset):
        niche (str | Unset):
        min_traffic (int | Unset):
        min_da (int | Unset):
        min_tf (int | Unset):
        min_cf (int | Unset):
        max_spam (int | Unset):
        sort (ListPublicGuestPostSitesSort | Unset):  Default: ListPublicGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListPublicGuestPostSitesPerPage | Unset):  Default:
            ListPublicGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GuestPostSitePage]
    """

    kwargs = _get_kwargs(
        language=language,
        country=country,
        min_dr=min_dr,
        max_price_minor=max_price_minor,
        link_type=link_type,
        niche=niche,
        min_traffic=min_traffic,
        min_da=min_da,
        min_tf=min_tf,
        min_cf=min_cf,
        max_spam=max_spam,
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
    language: str | Unset = UNSET,
    country: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
    link_type: str | Unset = UNSET,
    niche: str | Unset = UNSET,
    min_traffic: int | Unset = UNSET,
    min_da: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_cf: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    sort: ListPublicGuestPostSitesSort | Unset = ListPublicGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListPublicGuestPostSitesPerPage | Unset = ListPublicGuestPostSitesPerPage.VALUE_24,
) -> GuestPostSitePage | None:
    """Guest-post sites on sale, filtered, sorted and paged, every row blurred (public).

     The guest-post sites from ZinnHub's site-listings feed (synced hourly), for a visitor who is not
    signed in. ⛔ No site is NAMED: every row is `label` "Site 12" (its number) with `domain`,
    `domain_ascii`, `name` and `sample_url` null and `revealed: false`, even when a bearer token is sent
    (this endpoint reads no credentials at all). No filter or sort reads the real domain, so it cannot
    be probed. Filters: `language`, `country`, `min_dr`, `max_price_minor`, `link_type`, and `niche`,
    `min_traffic`, `min_da`, `min_tf`, `min_cf`, `max_spam`; `sort` `dr` (default), `price` or `newest`;
    `per_page` 24, 48 or 96. Prices are integer minor units of `currency`, before VAT. Cached 5 minutes;
    no authentication.

    Args:
        language (str | Unset):
        country (str | Unset):
        min_dr (int | Unset):
        max_price_minor (int | Unset):
        link_type (str | Unset):
        niche (str | Unset):
        min_traffic (int | Unset):
        min_da (int | Unset):
        min_tf (int | Unset):
        min_cf (int | Unset):
        max_spam (int | Unset):
        sort (ListPublicGuestPostSitesSort | Unset):  Default: ListPublicGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListPublicGuestPostSitesPerPage | Unset):  Default:
            ListPublicGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GuestPostSitePage
    """

    return sync_detailed(
        client=client,
        language=language,
        country=country,
        min_dr=min_dr,
        max_price_minor=max_price_minor,
        link_type=link_type,
        niche=niche,
        min_traffic=min_traffic,
        min_da=min_da,
        min_tf=min_tf,
        min_cf=min_cf,
        max_spam=max_spam,
        sort=sort,
        page=page,
        per_page=per_page,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    language: str | Unset = UNSET,
    country: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
    link_type: str | Unset = UNSET,
    niche: str | Unset = UNSET,
    min_traffic: int | Unset = UNSET,
    min_da: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_cf: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    sort: ListPublicGuestPostSitesSort | Unset = ListPublicGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListPublicGuestPostSitesPerPage | Unset = ListPublicGuestPostSitesPerPage.VALUE_24,
) -> Response[GuestPostSitePage]:
    """Guest-post sites on sale, filtered, sorted and paged, every row blurred (public).

     The guest-post sites from ZinnHub's site-listings feed (synced hourly), for a visitor who is not
    signed in. ⛔ No site is NAMED: every row is `label` "Site 12" (its number) with `domain`,
    `domain_ascii`, `name` and `sample_url` null and `revealed: false`, even when a bearer token is sent
    (this endpoint reads no credentials at all). No filter or sort reads the real domain, so it cannot
    be probed. Filters: `language`, `country`, `min_dr`, `max_price_minor`, `link_type`, and `niche`,
    `min_traffic`, `min_da`, `min_tf`, `min_cf`, `max_spam`; `sort` `dr` (default), `price` or `newest`;
    `per_page` 24, 48 or 96. Prices are integer minor units of `currency`, before VAT. Cached 5 minutes;
    no authentication.

    Args:
        language (str | Unset):
        country (str | Unset):
        min_dr (int | Unset):
        max_price_minor (int | Unset):
        link_type (str | Unset):
        niche (str | Unset):
        min_traffic (int | Unset):
        min_da (int | Unset):
        min_tf (int | Unset):
        min_cf (int | Unset):
        max_spam (int | Unset):
        sort (ListPublicGuestPostSitesSort | Unset):  Default: ListPublicGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListPublicGuestPostSitesPerPage | Unset):  Default:
            ListPublicGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[GuestPostSitePage]
    """

    kwargs = _get_kwargs(
        language=language,
        country=country,
        min_dr=min_dr,
        max_price_minor=max_price_minor,
        link_type=link_type,
        niche=niche,
        min_traffic=min_traffic,
        min_da=min_da,
        min_tf=min_tf,
        min_cf=min_cf,
        max_spam=max_spam,
        sort=sort,
        page=page,
        per_page=per_page,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    language: str | Unset = UNSET,
    country: str | Unset = UNSET,
    min_dr: int | Unset = UNSET,
    max_price_minor: int | Unset = UNSET,
    link_type: str | Unset = UNSET,
    niche: str | Unset = UNSET,
    min_traffic: int | Unset = UNSET,
    min_da: int | Unset = UNSET,
    min_tf: int | Unset = UNSET,
    min_cf: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    sort: ListPublicGuestPostSitesSort | Unset = ListPublicGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListPublicGuestPostSitesPerPage | Unset = ListPublicGuestPostSitesPerPage.VALUE_24,
) -> GuestPostSitePage | None:
    """Guest-post sites on sale, filtered, sorted and paged, every row blurred (public).

     The guest-post sites from ZinnHub's site-listings feed (synced hourly), for a visitor who is not
    signed in. ⛔ No site is NAMED: every row is `label` "Site 12" (its number) with `domain`,
    `domain_ascii`, `name` and `sample_url` null and `revealed: false`, even when a bearer token is sent
    (this endpoint reads no credentials at all). No filter or sort reads the real domain, so it cannot
    be probed. Filters: `language`, `country`, `min_dr`, `max_price_minor`, `link_type`, and `niche`,
    `min_traffic`, `min_da`, `min_tf`, `min_cf`, `max_spam`; `sort` `dr` (default), `price` or `newest`;
    `per_page` 24, 48 or 96. Prices are integer minor units of `currency`, before VAT. Cached 5 minutes;
    no authentication.

    Args:
        language (str | Unset):
        country (str | Unset):
        min_dr (int | Unset):
        max_price_minor (int | Unset):
        link_type (str | Unset):
        niche (str | Unset):
        min_traffic (int | Unset):
        min_da (int | Unset):
        min_tf (int | Unset):
        min_cf (int | Unset):
        max_spam (int | Unset):
        sort (ListPublicGuestPostSitesSort | Unset):  Default: ListPublicGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListPublicGuestPostSitesPerPage | Unset):  Default:
            ListPublicGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        GuestPostSitePage
    """

    return (
        await asyncio_detailed(
            client=client,
            language=language,
            country=country,
            min_dr=min_dr,
            max_price_minor=max_price_minor,
            link_type=link_type,
            niche=niche,
            min_traffic=min_traffic,
            min_da=min_da,
            min_tf=min_tf,
            min_cf=min_cf,
            max_spam=max_spam,
            sort=sort,
            page=page,
            per_page=per_page,
        )
    ).parsed
