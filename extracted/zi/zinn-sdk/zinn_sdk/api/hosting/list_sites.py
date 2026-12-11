from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_sites_ordering import ListSitesOrdering
from ...models.site_page import SitePage
from ...models.site_status import SiteStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    domains: str | Unset = UNSET,
    ordering: ListSitesOrdering | Unset = ListSitesOrdering.VALUE_15,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(x_zinn_org, Unset):
        headers["X-Zinn-Org"] = str(x_zinn_org)

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params["product_line"] = product_line

    json_group: str | Unset = UNSET
    if not isinstance(group, Unset):
        json_group = str(group)
    params["group"] = json_group

    params["server"] = server

    params["search"] = search

    params["domains"] = domains

    json_ordering: str | Unset = UNSET
    if not isinstance(ordering, Unset):
        json_ordering = ordering.value

    params["ordering"] = json_ordering

    params["min_da"] = min_da

    params["max_da"] = max_da

    params["min_pa"] = min_pa

    params["max_pa"] = max_pa

    params["min_spam"] = min_spam

    params["max_spam"] = max_spam

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites",
        "params": params,
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePage | None:
    if response.status_code == 200:
        response_200 = SitePage.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SitePage]:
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
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    domains: str | Unset = UNSET,
    ordering: ListSitesOrdering | Unset = ListSitesOrdering.VALUE_15,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | SitePage]:
    """List sites in scope.

     Lists the sites the principal can view across its tenancy subtree. Cursor-paginated. RLS guarantees
    no site outside the principal's subtree is ever returned.

    Sites with status `deleted` are **not** listed by default — they are a terminal state with their own
    endpoint, `GET /v1/sites/deleted`, which also reports how long each one stays recoverable. Pass
    `status=deleted` explicitly to list them here. Every other status, including `deleting`, is listed
    as normal.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state. A newly created site is `pending`
            until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is
            put into because of a signal about it, rather than points in its own lifecycle. A
            `restricted` site **is still serving**: it has lost outbound mail, cron and every state-
            changing HTTP method (so writes, logins and checkout are refused), which is the rung a
            compromised site is put on while its owner cleans it. A `quarantined` site is offline
            **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses
            quarantine after "cleanup **and review**", and the next clean scan completes the
            promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        server (str | Unset):
        search (str | Unset):
        domains (str | Unset):
        ordering (ListSitesOrdering | Unset):  Default: ListSitesOrdering.VALUE_15.
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        domains=domains,
        ordering=ordering,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        x_zinn_org=x_zinn_org,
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
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    domains: str | Unset = UNSET,
    ordering: ListSitesOrdering | Unset = ListSitesOrdering.VALUE_15,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | SitePage | None:
    """List sites in scope.

     Lists the sites the principal can view across its tenancy subtree. Cursor-paginated. RLS guarantees
    no site outside the principal's subtree is ever returned.

    Sites with status `deleted` are **not** listed by default — they are a terminal state with their own
    endpoint, `GET /v1/sites/deleted`, which also reports how long each one stays recoverable. Pass
    `status=deleted` explicitly to list them here. Every other status, including `deleting`, is listed
    as normal.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state. A newly created site is `pending`
            until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is
            put into because of a signal about it, rather than points in its own lifecycle. A
            `restricted` site **is still serving**: it has lost outbound mail, cron and every state-
            changing HTTP method (so writes, logins and checkout are refused), which is the rung a
            compromised site is put on while its owner cleans it. A `quarantined` site is offline
            **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses
            quarantine after "cleanup **and review**", and the next clean scan completes the
            promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        server (str | Unset):
        search (str | Unset):
        domains (str | Unset):
        ordering (ListSitesOrdering | Unset):  Default: ListSitesOrdering.VALUE_15.
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        domains=domains,
        ordering=ordering,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        x_zinn_org=x_zinn_org,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    domains: str | Unset = UNSET,
    ordering: ListSitesOrdering | Unset = ListSitesOrdering.VALUE_15,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Response[Error | SitePage]:
    """List sites in scope.

     Lists the sites the principal can view across its tenancy subtree. Cursor-paginated. RLS guarantees
    no site outside the principal's subtree is ever returned.

    Sites with status `deleted` are **not** listed by default — they are a terminal state with their own
    endpoint, `GET /v1/sites/deleted`, which also reports how long each one stays recoverable. Pass
    `status=deleted` explicitly to list them here. Every other status, including `deleting`, is listed
    as normal.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state. A newly created site is `pending`
            until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is
            put into because of a signal about it, rather than points in its own lifecycle. A
            `restricted` site **is still serving**: it has lost outbound mail, cron and every state-
            changing HTTP method (so writes, logins and checkout are refused), which is the rung a
            compromised site is put on while its owner cleans it. A `quarantined` site is offline
            **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses
            quarantine after "cleanup **and review**", and the next clean scan completes the
            promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        server (str | Unset):
        search (str | Unset):
        domains (str | Unset):
        ordering (ListSitesOrdering | Unset):  Default: ListSitesOrdering.VALUE_15.
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        domains=domains,
        ordering=ordering,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        x_zinn_org=x_zinn_org,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    domains: str | Unset = UNSET,
    ordering: ListSitesOrdering | Unset = ListSitesOrdering.VALUE_15,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    x_zinn_org: UUID | Unset = UNSET,
) -> Error | SitePage | None:
    """List sites in scope.

     Lists the sites the principal can view across its tenancy subtree. Cursor-paginated. RLS guarantees
    no site outside the principal's subtree is ever returned.

    Sites with status `deleted` are **not** listed by default — they are a terminal state with their own
    endpoint, `GET /v1/sites/deleted`, which also reports how long each one stays recoverable. Pass
    `status=deleted` explicitly to list them here. Every other status, including `deleting`, is listed
    as normal.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        status (SiteStatus | Unset): A site's lifecycle state. A newly created site is `pending`
            until the provisioning workflow picks it up; `deleted` is terminal.

            `restricted` and `quarantined` are the graduated **enforcement** rungs — states a site is
            put into because of a signal about it, rather than points in its own lifecycle. A
            `restricted` site **is still serving**: it has lost outbound mail, cron and every state-
            changing HTTP method (so writes, logins and checkout are refused), which is the rung a
            compromised site is put on while its owner cleans it. A `quarantined` site is offline
            **and** execution-disabled, with its files held as evidence — used for a confirmed
            compromise, and reached immediately for confirmed phishing.

            ⛔ Recovery from `quarantined` lands on `restricted`, never straight on `active`: reverses
            quarantine after "cleanup **and review**", and the next clean scan completes the
            promotion.
        product_line (str | Unset):
        group (UUID | Unset):
        server (str | Unset):
        search (str | Unset):
        domains (str | Unset):
        ordering (ListSitesOrdering | Unset):  Default: ListSitesOrdering.VALUE_15.
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        x_zinn_org (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            status=status,
            product_line=product_line,
            group=group,
            server=server,
            search=search,
            domains=domains,
            ordering=ordering,
            min_da=min_da,
            max_da=max_da,
            min_pa=min_pa,
            max_pa=max_pa,
            min_spam=min_spam,
            max_spam=max_spam,
            x_zinn_org=x_zinn_org,
        )
    ).parsed
