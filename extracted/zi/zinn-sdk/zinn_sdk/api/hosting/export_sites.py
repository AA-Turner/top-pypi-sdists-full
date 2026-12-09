from http import HTTPStatus
from io import BytesIO
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.export_sites_include import ExportSitesInclude
from ...models.site_status import SiteStatus
from ...types import UNSET, File, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    include: ExportSitesInclude | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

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

    params["min_da"] = min_da

    params["max_da"] = max_da

    params["min_pa"] = min_pa

    params["max_pa"] = max_pa

    params["min_spam"] = min_spam

    params["max_spam"] = max_spam

    json_include: str | Unset = UNSET
    if not isinstance(include, Unset):
        json_include = include.value

    params["include"] = json_include

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/export",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | File | None:
    if response.status_code == 200:
        response_200 = File(payload=BytesIO(response.text))

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | File]:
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
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    include: ExportSitesInclude | Unset = UNSET,
) -> Response[Error | File]:
    """Download the sites in scope as a CSV.

     The same sites `listSites` would return for the same query, as a streamed `text/csv` attachment — V1
    parity (`deploy.views.SiteExport`, "Choose sites → Export to CSV"), recorded as unported until
    W29-U.

    ⛔⛔ **Server-side over the WHOLE matching set, and that is the point of it existing as an endpoint at
    all.** `listSites` is cursor-paginated, so a CSV assembled in the browser would contain one page and
    would look exactly like a complete file — no error, no truncation marker, and nothing a customer
    could use to tell the difference. There is deliberately **no `limit`**: a bound here would silently
    exclude rows and nothing downstream would ever pick up the remainder.

    ⛔ It shares the list's filter chain rather than reproducing it, so "export" means "export what I am
    looking at" by construction. Every filter below behaves exactly as it does on `listSites`, including
    narrowing to nothing — rather than 403-ing — for an `org_id` outside the caller's scope.

    ⛔⛔ **It requires `Authorization`, so it cannot be fetched with a plain `<a href>`.** A browser
    anchor navigation sends no bearer token and the engine has no cookie authentication to fall back on,
    so an anchor answers **401** and the customer sees nothing happen. Download it with an authenticated
    `fetch` and hand the result to the browser as a blob. This is not hypothetical: the estate shipped
    three staff download buttons built as anchors and every one of them was dead.

    The header row is English and is **not** localized: the consumer is a spreadsheet or a script, and a
    header that changed with the viewer's locale would make one customer's file unreadable by another's
    tooling. Column order is part of the contract — new columns are appended, never inserted. The fixed
    columns end with `groups`, `login_url`, `server`, `php_version` and `da` (P3-144); no IP column, as
    an origin IP is the footprint a footprint-free site hides.

    Args:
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
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        include (ExportSitesInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        include=include,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    include: ExportSitesInclude | Unset = UNSET,
) -> Error | File | None:
    """Download the sites in scope as a CSV.

     The same sites `listSites` would return for the same query, as a streamed `text/csv` attachment — V1
    parity (`deploy.views.SiteExport`, "Choose sites → Export to CSV"), recorded as unported until
    W29-U.

    ⛔⛔ **Server-side over the WHOLE matching set, and that is the point of it existing as an endpoint at
    all.** `listSites` is cursor-paginated, so a CSV assembled in the browser would contain one page and
    would look exactly like a complete file — no error, no truncation marker, and nothing a customer
    could use to tell the difference. There is deliberately **no `limit`**: a bound here would silently
    exclude rows and nothing downstream would ever pick up the remainder.

    ⛔ It shares the list's filter chain rather than reproducing it, so "export" means "export what I am
    looking at" by construction. Every filter below behaves exactly as it does on `listSites`, including
    narrowing to nothing — rather than 403-ing — for an `org_id` outside the caller's scope.

    ⛔⛔ **It requires `Authorization`, so it cannot be fetched with a plain `<a href>`.** A browser
    anchor navigation sends no bearer token and the engine has no cookie authentication to fall back on,
    so an anchor answers **401** and the customer sees nothing happen. Download it with an authenticated
    `fetch` and hand the result to the browser as a blob. This is not hypothetical: the estate shipped
    three staff download buttons built as anchors and every one of them was dead.

    The header row is English and is **not** localized: the consumer is a spreadsheet or a script, and a
    header that changed with the viewer's locale would make one customer's file unreadable by another's
    tooling. Column order is part of the contract — new columns are appended, never inserted. The fixed
    columns end with `groups`, `login_url`, `server`, `php_version` and `da` (P3-144); no IP column, as
    an origin IP is the footprint a footprint-free site hides.

    Args:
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
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        include (ExportSitesInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        include=include,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    include: ExportSitesInclude | Unset = UNSET,
) -> Response[Error | File]:
    """Download the sites in scope as a CSV.

     The same sites `listSites` would return for the same query, as a streamed `text/csv` attachment — V1
    parity (`deploy.views.SiteExport`, "Choose sites → Export to CSV"), recorded as unported until
    W29-U.

    ⛔⛔ **Server-side over the WHOLE matching set, and that is the point of it existing as an endpoint at
    all.** `listSites` is cursor-paginated, so a CSV assembled in the browser would contain one page and
    would look exactly like a complete file — no error, no truncation marker, and nothing a customer
    could use to tell the difference. There is deliberately **no `limit`**: a bound here would silently
    exclude rows and nothing downstream would ever pick up the remainder.

    ⛔ It shares the list's filter chain rather than reproducing it, so "export" means "export what I am
    looking at" by construction. Every filter below behaves exactly as it does on `listSites`, including
    narrowing to nothing — rather than 403-ing — for an `org_id` outside the caller's scope.

    ⛔⛔ **It requires `Authorization`, so it cannot be fetched with a plain `<a href>`.** A browser
    anchor navigation sends no bearer token and the engine has no cookie authentication to fall back on,
    so an anchor answers **401** and the customer sees nothing happen. Download it with an authenticated
    `fetch` and hand the result to the browser as a blob. This is not hypothetical: the estate shipped
    three staff download buttons built as anchors and every one of them was dead.

    The header row is English and is **not** localized: the consumer is a spreadsheet or a script, and a
    header that changed with the viewer's locale would make one customer's file unreadable by another's
    tooling. Column order is part of the contract — new columns are appended, never inserted. The fixed
    columns end with `groups`, `login_url`, `server`, `php_version` and `da` (P3-144); no IP column, as
    an origin IP is the footprint a footprint-free site hides.

    Args:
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
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        include (ExportSitesInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | File]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        status=status,
        product_line=product_line,
        group=group,
        server=server,
        search=search,
        min_da=min_da,
        max_da=max_da,
        min_pa=min_pa,
        max_pa=max_pa,
        min_spam=min_spam,
        max_spam=max_spam,
        include=include,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    status: SiteStatus | Unset = UNSET,
    product_line: str | Unset = UNSET,
    group: UUID | Unset = UNSET,
    server: str | Unset = UNSET,
    search: str | Unset = UNSET,
    min_da: int | Unset = UNSET,
    max_da: int | Unset = UNSET,
    min_pa: int | Unset = UNSET,
    max_pa: int | Unset = UNSET,
    min_spam: int | Unset = UNSET,
    max_spam: int | Unset = UNSET,
    include: ExportSitesInclude | Unset = UNSET,
) -> Error | File | None:
    """Download the sites in scope as a CSV.

     The same sites `listSites` would return for the same query, as a streamed `text/csv` attachment — V1
    parity (`deploy.views.SiteExport`, "Choose sites → Export to CSV"), recorded as unported until
    W29-U.

    ⛔⛔ **Server-side over the WHOLE matching set, and that is the point of it existing as an endpoint at
    all.** `listSites` is cursor-paginated, so a CSV assembled in the browser would contain one page and
    would look exactly like a complete file — no error, no truncation marker, and nothing a customer
    could use to tell the difference. There is deliberately **no `limit`**: a bound here would silently
    exclude rows and nothing downstream would ever pick up the remainder.

    ⛔ It shares the list's filter chain rather than reproducing it, so "export" means "export what I am
    looking at" by construction. Every filter below behaves exactly as it does on `listSites`, including
    narrowing to nothing — rather than 403-ing — for an `org_id` outside the caller's scope.

    ⛔⛔ **It requires `Authorization`, so it cannot be fetched with a plain `<a href>`.** A browser
    anchor navigation sends no bearer token and the engine has no cookie authentication to fall back on,
    so an anchor answers **401** and the customer sees nothing happen. Download it with an authenticated
    `fetch` and hand the result to the browser as a blob. This is not hypothetical: the estate shipped
    three staff download buttons built as anchors and every one of them was dead.

    The header row is English and is **not** localized: the consumer is a spreadsheet or a script, and a
    header that changed with the viewer's locale would make one customer's file unreadable by another's
    tooling. Column order is part of the contract — new columns are appended, never inserted. The fixed
    columns end with `groups`, `login_url`, `server`, `php_version` and `da` (P3-144); no IP column, as
    an origin IP is the footprint a footprint-free site hides.

    Args:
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
        min_da (int | Unset):
        max_da (int | Unset):
        min_pa (int | Unset):
        max_pa (int | Unset):
        min_spam (int | Unset):
        max_spam (int | Unset):
        include (ExportSitesInclude | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | File
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            status=status,
            product_line=product_line,
            group=group,
            server=server,
            search=search,
            min_da=min_da,
            max_da=max_da,
            min_pa=min_pa,
            max_pa=max_pa,
            min_spam=min_spam,
            max_spam=max_spam,
            include=include,
        )
    ).parsed
