from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.guest_post_site_page import GuestPostSitePage
from ...models.list_guest_post_sites_per_page import ListGuestPostSitesPerPage
from ...models.list_guest_post_sites_sort import ListGuestPostSitesSort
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
    sort: ListGuestPostSitesSort | Unset = ListGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListGuestPostSitesPerPage | Unset = ListGuestPostSitesPerPage.VALUE_24,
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
        "url": "/v1/marketplace/guest-post-sites",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GuestPostSitePage | None:
    if response.status_code == 200:
        response_200 = GuestPostSitePage.from_dict(response.json())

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
) -> Response[Error | GuestPostSitePage]:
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
    sort: ListGuestPostSitesSort | Unset = ListGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListGuestPostSitesPerPage | Unset = ListGuestPostSitesPerPage.VALUE_24,
) -> Response[Error | GuestPostSitePage]:
    """Guest-post sites on sale, for a signed-in buyer, every row with its real domain.

     GUESTFEED1114 — the same filters as `listPublicGuestPostSites`. Real site names are shown once you
    sign in: every row carries its real `domain` and `domain_ascii` with `revealed: true`, and `name`
    and `sample_url` where the site has them (otherwise null). A row the feed sent without a real domain
    is left out of this list (and is 404 on `getGuestPostSite` and `orderGuestPostSite`), and the sync
    raises an ops alert naming the count; a blurred ZinnHub feed (consumer `v2-catalogue`) raises a
    critical alert. Responses are `Cache-Control: private, no-store`. Requires authentication — any
    signed-in user (rule 1a).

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
        sort (ListGuestPostSitesSort | Unset):  Default: ListGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListGuestPostSitesPerPage | Unset):  Default:
            ListGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostSitePage]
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
    sort: ListGuestPostSitesSort | Unset = ListGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListGuestPostSitesPerPage | Unset = ListGuestPostSitesPerPage.VALUE_24,
) -> Error | GuestPostSitePage | None:
    """Guest-post sites on sale, for a signed-in buyer, every row with its real domain.

     GUESTFEED1114 — the same filters as `listPublicGuestPostSites`. Real site names are shown once you
    sign in: every row carries its real `domain` and `domain_ascii` with `revealed: true`, and `name`
    and `sample_url` where the site has them (otherwise null). A row the feed sent without a real domain
    is left out of this list (and is 404 on `getGuestPostSite` and `orderGuestPostSite`), and the sync
    raises an ops alert naming the count; a blurred ZinnHub feed (consumer `v2-catalogue`) raises a
    critical alert. Responses are `Cache-Control: private, no-store`. Requires authentication — any
    signed-in user (rule 1a).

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
        sort (ListGuestPostSitesSort | Unset):  Default: ListGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListGuestPostSitesPerPage | Unset):  Default:
            ListGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostSitePage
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
    sort: ListGuestPostSitesSort | Unset = ListGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListGuestPostSitesPerPage | Unset = ListGuestPostSitesPerPage.VALUE_24,
) -> Response[Error | GuestPostSitePage]:
    """Guest-post sites on sale, for a signed-in buyer, every row with its real domain.

     GUESTFEED1114 — the same filters as `listPublicGuestPostSites`. Real site names are shown once you
    sign in: every row carries its real `domain` and `domain_ascii` with `revealed: true`, and `name`
    and `sample_url` where the site has them (otherwise null). A row the feed sent without a real domain
    is left out of this list (and is 404 on `getGuestPostSite` and `orderGuestPostSite`), and the sync
    raises an ops alert naming the count; a blurred ZinnHub feed (consumer `v2-catalogue`) raises a
    critical alert. Responses are `Cache-Control: private, no-store`. Requires authentication — any
    signed-in user (rule 1a).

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
        sort (ListGuestPostSitesSort | Unset):  Default: ListGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListGuestPostSitesPerPage | Unset):  Default:
            ListGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GuestPostSitePage]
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
    sort: ListGuestPostSitesSort | Unset = ListGuestPostSitesSort.DR,
    page: int | Unset = 1,
    per_page: ListGuestPostSitesPerPage | Unset = ListGuestPostSitesPerPage.VALUE_24,
) -> Error | GuestPostSitePage | None:
    """Guest-post sites on sale, for a signed-in buyer, every row with its real domain.

     GUESTFEED1114 — the same filters as `listPublicGuestPostSites`. Real site names are shown once you
    sign in: every row carries its real `domain` and `domain_ascii` with `revealed: true`, and `name`
    and `sample_url` where the site has them (otherwise null). A row the feed sent without a real domain
    is left out of this list (and is 404 on `getGuestPostSite` and `orderGuestPostSite`), and the sync
    raises an ops alert naming the count; a blurred ZinnHub feed (consumer `v2-catalogue`) raises a
    critical alert. Responses are `Cache-Control: private, no-store`. Requires authentication — any
    signed-in user (rule 1a).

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
        sort (ListGuestPostSitesSort | Unset):  Default: ListGuestPostSitesSort.DR.
        page (int | Unset):  Default: 1.
        per_page (ListGuestPostSitesPerPage | Unset):  Default:
            ListGuestPostSitesPerPage.VALUE_24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GuestPostSitePage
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
