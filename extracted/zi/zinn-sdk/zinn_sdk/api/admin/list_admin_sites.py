from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_site_page import AdminSitePage
from ...models.error import Error
from ...models.list_admin_sites_ordering import ListAdminSitesOrdering
from ...models.list_admin_sites_owner import ListAdminSitesOwner
from ...models.site_status import SiteStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    owner: ListAdminSitesOwner | Unset = ListAdminSitesOwner.CUSTOMERS,
    product_line: str | Unset = UNSET,
    org: str | Unset = UNSET,
    ordering: ListAdminSitesOrdering | Unset = ListAdminSitesOrdering.VALUE_1,
    server: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    params["search"] = search

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_owner: str | Unset = UNSET
    if not isinstance(owner, Unset):
        json_owner = owner.value

    params["owner"] = json_owner

    params["product_line"] = product_line

    params["org"] = org

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params["server"] = server

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/sites",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdminSitePage | Error | None:
    if response.status_code == 200:
        response_200 = AdminSitePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdminSitePage | Error]:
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
    search: str | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    owner: ListAdminSitesOwner | Unset = ListAdminSitesOwner.CUSTOMERS,
    product_line: str | Unset = UNSET,
    org: str | Unset = UNSET,
    ordering: ListAdminSitesOrdering | Unset = ListAdminSitesOrdering.VALUE_1,
    server: str | Unset = UNSET,
) -> Response[AdminSitePage | Error]:
    """List sites across the whole fleet (staff, cross-tenant).

     Every site with its owning org joined in. Filterable by `search`, `status`, `product_line` and
    `owner`; cursor-paginated. Requires staff + `sites.view`.

    ⚖️ Owner decision D11 (2026-10-06): a `deleted` site is left out unless `status=deleted` is asked
    for; the last five deleted in the past 7 days come from `GET /v1/admin/deleted-
    sites?within_days=7&limit=5`. By default only customers' sites are listed (`owner=customers`);
    `owner=ours` lists our own internal/test orgs' sites and `owner=all` both.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        owner (ListAdminSitesOwner | Unset):  Default: ListAdminSitesOwner.CUSTOMERS.
        product_line (str | Unset):
        org (str | Unset):
        ordering (ListAdminSitesOrdering | Unset):  Default: ListAdminSitesOrdering.VALUE_1.
        server (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        status=status,
        owner=owner,
        product_line=product_line,
        org=org,
        ordering=ordering,
        server=server,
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
    search: str | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    owner: ListAdminSitesOwner | Unset = ListAdminSitesOwner.CUSTOMERS,
    product_line: str | Unset = UNSET,
    org: str | Unset = UNSET,
    ordering: ListAdminSitesOrdering | Unset = ListAdminSitesOrdering.VALUE_1,
    server: str | Unset = UNSET,
) -> AdminSitePage | Error | None:
    """List sites across the whole fleet (staff, cross-tenant).

     Every site with its owning org joined in. Filterable by `search`, `status`, `product_line` and
    `owner`; cursor-paginated. Requires staff + `sites.view`.

    ⚖️ Owner decision D11 (2026-10-06): a `deleted` site is left out unless `status=deleted` is asked
    for; the last five deleted in the past 7 days come from `GET /v1/admin/deleted-
    sites?within_days=7&limit=5`. By default only customers' sites are listed (`owner=customers`);
    `owner=ours` lists our own internal/test orgs' sites and `owner=all` both.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        owner (ListAdminSitesOwner | Unset):  Default: ListAdminSitesOwner.CUSTOMERS.
        product_line (str | Unset):
        org (str | Unset):
        ordering (ListAdminSitesOrdering | Unset):  Default: ListAdminSitesOrdering.VALUE_1.
        server (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSitePage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        search=search,
        status=status,
        owner=owner,
        product_line=product_line,
        org=org,
        ordering=ordering,
        server=server,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    owner: ListAdminSitesOwner | Unset = ListAdminSitesOwner.CUSTOMERS,
    product_line: str | Unset = UNSET,
    org: str | Unset = UNSET,
    ordering: ListAdminSitesOrdering | Unset = ListAdminSitesOrdering.VALUE_1,
    server: str | Unset = UNSET,
) -> Response[AdminSitePage | Error]:
    """List sites across the whole fleet (staff, cross-tenant).

     Every site with its owning org joined in. Filterable by `search`, `status`, `product_line` and
    `owner`; cursor-paginated. Requires staff + `sites.view`.

    ⚖️ Owner decision D11 (2026-10-06): a `deleted` site is left out unless `status=deleted` is asked
    for; the last five deleted in the past 7 days come from `GET /v1/admin/deleted-
    sites?within_days=7&limit=5`. By default only customers' sites are listed (`owner=customers`);
    `owner=ours` lists our own internal/test orgs' sites and `owner=all` both.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        owner (ListAdminSitesOwner | Unset):  Default: ListAdminSitesOwner.CUSTOMERS.
        product_line (str | Unset):
        org (str | Unset):
        ordering (ListAdminSitesOrdering | Unset):  Default: ListAdminSitesOrdering.VALUE_1.
        server (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        search=search,
        status=status,
        owner=owner,
        product_line=product_line,
        org=org,
        ordering=ordering,
        server=server,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    search: str | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    owner: ListAdminSitesOwner | Unset = ListAdminSitesOwner.CUSTOMERS,
    product_line: str | Unset = UNSET,
    org: str | Unset = UNSET,
    ordering: ListAdminSitesOrdering | Unset = ListAdminSitesOrdering.VALUE_1,
    server: str | Unset = UNSET,
) -> AdminSitePage | Error | None:
    """List sites across the whole fleet (staff, cross-tenant).

     Every site with its owning org joined in. Filterable by `search`, `status`, `product_line` and
    `owner`; cursor-paginated. Requires staff + `sites.view`.

    ⚖️ Owner decision D11 (2026-10-06): a `deleted` site is left out unless `status=deleted` is asked
    for; the last five deleted in the past 7 days come from `GET /v1/admin/deleted-
    sites?within_days=7&limit=5`. By default only customers' sites are listed (`owner=customers`);
    `owner=ours` lists our own internal/test orgs' sites and `owner=all` both.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        search (str | Unset):
        status (SiteStatus | Unset): A site's lifecycle state (docs/04 §3). A newly created site
            is `pending` until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs (docs/12 §6, #558)
            — states a site is put into because of a signal about it, rather than points in its own
            lifecycle. A `restricted` site **is still serving**: it has lost outbound mail, cron and
            every state-changing HTTP method (so writes, logins and checkout are refused), which is
            the rung a compromised site is put on while its owner cleans it. A `quarantined` site is
            offline **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: docs/12
            §6 reverses quarantine after "cleanup **and review**", and the next clean scan completes
            the promotion.
        owner (ListAdminSitesOwner | Unset):  Default: ListAdminSitesOwner.CUSTOMERS.
        product_line (str | Unset):
        org (str | Unset):
        ordering (ListAdminSitesOrdering | Unset):  Default: ListAdminSitesOrdering.VALUE_1.
        server (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminSitePage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            search=search,
            status=status,
            owner=owner,
            product_line=product_line,
            org=org,
            ordering=ordering,
            server=server,
        )
    ).parsed
