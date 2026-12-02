from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_target_page import LinkTargetPage
from ...models.list_link_targets_owned import ListLinkTargetsOwned
from ...models.list_link_targets_sort import ListLinkTargetsSort
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    owned: ListLinkTargetsOwned | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    include_ips: bool | Unset = True,
    min_links: int | Unset = UNSET,
    sort: ListLinkTargetsSort | Unset = ListLinkTargetsSort.LINKS,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["q"] = q

    json_owned: str | Unset = UNSET
    if not isinstance(owned, Unset):
        json_owned = owned.value

    params["owned"] = json_owned

    json_site_id: str | Unset = UNSET
    if not isinstance(site_id, Unset):
        json_site_id = str(site_id)
    params["site_id"] = json_site_id

    params["include_ips"] = include_ips

    params["min_links"] = min_links

    json_sort: str | Unset = UNSET
    if not isinstance(sort, Unset):
        json_sort = sort.value

    params["sort"] = json_sort

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/link-targets",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | LinkTargetPage | None:
    if response.status_code == 200:
        response_200 = LinkTargetPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LinkTargetPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    owned: ListLinkTargetsOwned | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    include_ips: bool | Unset = True,
    min_links: int | Unset = UNSET,
    sort: ListLinkTargetsSort | Unset = ListLinkTargetsSort.LINKS,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | LinkTargetPage]:
    """The Link Tracker report — domains this org's sites link out to.

     V1's columns, rebuilt: **Domain | Site | Reflinks | Ref posts | Ref sites**. Ranked by reflinks by
    default, because the question is *"who am I linking to most"*.

    **Search rolls variants up.** `www.`, letter case and punycode/Unicode are folded on the **write**
    path, so they are already one row by the time you search — that is the fix for the production defect
    where `cu-tv.com` showed 185 reflinks and `www.cu-tv.com` showed 1 (docs/96 §1.4, D1328).
    **Subdomains** stay separate rows, because an operator cares which host they hit, but a search for
    `skokka.com` finds `blog.skokka.com` too and `rollup` gives the combined totals across the whole
    match.

    ⛔ **Paged by `offset`, not by cursor.** The shared cursor paginator is keyset over the sortable id,
    which is chronological; this list is ranked, and a keyset cursor cannot express that ordering.
    `total` is the full match so the screen can page all of it — there is no hidden cap.

    `coverage` says how much of the estate the report is based on. ⛔ Without it a customer cannot tell
    *"no outbound links"* from *"nobody has scanned this yet"*, and those two readings lead to opposite
    actions.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        owned (ListLinkTargetsOwned | Unset):
        site_id (UUID | Unset):
        include_ips (bool | Unset):  Default: True.
        min_links (int | Unset):
        sort (ListLinkTargetsSort | Unset):  Default: ListLinkTargetsSort.LINKS.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkTargetPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        owned=owned,
        site_id=site_id,
        include_ips=include_ips,
        min_links=min_links,
        sort=sort,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    owned: ListLinkTargetsOwned | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    include_ips: bool | Unset = True,
    min_links: int | Unset = UNSET,
    sort: ListLinkTargetsSort | Unset = ListLinkTargetsSort.LINKS,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | LinkTargetPage | None:
    """The Link Tracker report — domains this org's sites link out to.

     V1's columns, rebuilt: **Domain | Site | Reflinks | Ref posts | Ref sites**. Ranked by reflinks by
    default, because the question is *"who am I linking to most"*.

    **Search rolls variants up.** `www.`, letter case and punycode/Unicode are folded on the **write**
    path, so they are already one row by the time you search — that is the fix for the production defect
    where `cu-tv.com` showed 185 reflinks and `www.cu-tv.com` showed 1 (docs/96 §1.4, D1328).
    **Subdomains** stay separate rows, because an operator cares which host they hit, but a search for
    `skokka.com` finds `blog.skokka.com` too and `rollup` gives the combined totals across the whole
    match.

    ⛔ **Paged by `offset`, not by cursor.** The shared cursor paginator is keyset over the sortable id,
    which is chronological; this list is ranked, and a keyset cursor cannot express that ordering.
    `total` is the full match so the screen can page all of it — there is no hidden cap.

    `coverage` says how much of the estate the report is based on. ⛔ Without it a customer cannot tell
    *"no outbound links"* from *"nobody has scanned this yet"*, and those two readings lead to opposite
    actions.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        owned (ListLinkTargetsOwned | Unset):
        site_id (UUID | Unset):
        include_ips (bool | Unset):  Default: True.
        min_links (int | Unset):
        sort (ListLinkTargetsSort | Unset):  Default: ListLinkTargetsSort.LINKS.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkTargetPage
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        q=q,
        owned=owned,
        site_id=site_id,
        include_ips=include_ips,
        min_links=min_links,
        sort=sort,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    owned: ListLinkTargetsOwned | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    include_ips: bool | Unset = True,
    min_links: int | Unset = UNSET,
    sort: ListLinkTargetsSort | Unset = ListLinkTargetsSort.LINKS,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Response[Error | LinkTargetPage]:
    """The Link Tracker report — domains this org's sites link out to.

     V1's columns, rebuilt: **Domain | Site | Reflinks | Ref posts | Ref sites**. Ranked by reflinks by
    default, because the question is *"who am I linking to most"*.

    **Search rolls variants up.** `www.`, letter case and punycode/Unicode are folded on the **write**
    path, so they are already one row by the time you search — that is the fix for the production defect
    where `cu-tv.com` showed 185 reflinks and `www.cu-tv.com` showed 1 (docs/96 §1.4, D1328).
    **Subdomains** stay separate rows, because an operator cares which host they hit, but a search for
    `skokka.com` finds `blog.skokka.com` too and `rollup` gives the combined totals across the whole
    match.

    ⛔ **Paged by `offset`, not by cursor.** The shared cursor paginator is keyset over the sortable id,
    which is chronological; this list is ranked, and a keyset cursor cannot express that ordering.
    `total` is the full match so the screen can page all of it — there is no hidden cap.

    `coverage` says how much of the estate the report is based on. ⛔ Without it a customer cannot tell
    *"no outbound links"* from *"nobody has scanned this yet"*, and those two readings lead to opposite
    actions.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        owned (ListLinkTargetsOwned | Unset):
        site_id (UUID | Unset):
        include_ips (bool | Unset):  Default: True.
        min_links (int | Unset):
        sort (ListLinkTargetsSort | Unset):  Default: ListLinkTargetsSort.LINKS.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkTargetPage]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        q=q,
        owned=owned,
        site_id=site_id,
        include_ips=include_ips,
        min_links=min_links,
        sort=sort,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    q: str | Unset = UNSET,
    owned: ListLinkTargetsOwned | Unset = UNSET,
    site_id: UUID | Unset = UNSET,
    include_ips: bool | Unset = True,
    min_links: int | Unset = UNSET,
    sort: ListLinkTargetsSort | Unset = ListLinkTargetsSort.LINKS,
    limit: int | Unset = 50,
    offset: int | Unset = 0,
) -> Error | LinkTargetPage | None:
    """The Link Tracker report — domains this org's sites link out to.

     V1's columns, rebuilt: **Domain | Site | Reflinks | Ref posts | Ref sites**. Ranked by reflinks by
    default, because the question is *"who am I linking to most"*.

    **Search rolls variants up.** `www.`, letter case and punycode/Unicode are folded on the **write**
    path, so they are already one row by the time you search — that is the fix for the production defect
    where `cu-tv.com` showed 185 reflinks and `www.cu-tv.com` showed 1 (docs/96 §1.4, D1328).
    **Subdomains** stay separate rows, because an operator cares which host they hit, but a search for
    `skokka.com` finds `blog.skokka.com` too and `rollup` gives the combined totals across the whole
    match.

    ⛔ **Paged by `offset`, not by cursor.** The shared cursor paginator is keyset over the sortable id,
    which is chronological; this list is ranked, and a keyset cursor cannot express that ordering.
    `total` is the full match so the screen can page all of it — there is no hidden cap.

    `coverage` says how much of the estate the report is based on. ⛔ Without it a customer cannot tell
    *"no outbound links"* from *"nobody has scanned this yet"*, and those two readings lead to opposite
    actions.

    Args:
        org_id (UUID | Unset):
        q (str | Unset):
        owned (ListLinkTargetsOwned | Unset):
        site_id (UUID | Unset):
        include_ips (bool | Unset):  Default: True.
        min_links (int | Unset):
        sort (ListLinkTargetsSort | Unset):  Default: ListLinkTargetsSort.LINKS.
        limit (int | Unset):  Default: 50.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkTargetPage
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            q=q,
            owned=owned,
            site_id=site_id,
            include_ips=include_ips,
            min_links=min_links,
            sort=sort,
            limit=limit,
            offset=offset,
        )
    ).parsed
