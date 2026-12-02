from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_security_overview_filter import ListSecurityOverviewFilter
from ...models.security_overview import SecurityOverview
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    filter_: ListSecurityOverviewFilter | Unset = ListSecurityOverviewFilter.ALL,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_filter_: str | Unset = UNSET
    if not isinstance(filter_, Unset):
        json_filter_ = filter_.value

    params["filter"] = json_filter_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/security/overview",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SecurityOverview | None:
    if response.status_code == 200:
        response_200 = SecurityOverview.from_dict(response.json())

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
) -> Response[Error | SecurityOverview]:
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
    filter_: ListSecurityOverviewFilter | Unset = ListSecurityOverviewFilter.ALL,
) -> Response[Error | SecurityOverview]:
    """The platform-wide malware triage queue (staff).

     One row per site across **every** tenant, plus platform-wide counts. Requires staff +
    `hosting.security.manage`.

    **The ordering is part of the contract: infected, then scanning, then clean** (#382 item 3). It is
    applied in the database over every site, not in the console over a page, and a client must preserve
    the server's order through its own filtering. The cursor is therefore composite (sort weight + id),
    which is opaque like every other cursor here.

    `filter` narrows the queue **server-side**. `attention` is not-clean **or** paused — a site the
    ladder suspended reads `clean` once the malware is gone and must stay in the queue until someone
    resumes it. Filtering client-side over a fetched page is how an infected site hides behind fifty
    clean ones (#487).

    `summary` counts over the whole platform, never over the returned page; `suspended` counts only
    sites *this ladder* suspended, because *Resume* here applies to no other kind. Rows carry the
    finding **count**, not the paths: a staff member who needs those opens the site (`getSiteSecurity`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        filter_ (ListSecurityOverviewFilter | Unset):  Default: ListSecurityOverviewFilter.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SecurityOverview]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        filter_=filter_,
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
    filter_: ListSecurityOverviewFilter | Unset = ListSecurityOverviewFilter.ALL,
) -> Error | SecurityOverview | None:
    """The platform-wide malware triage queue (staff).

     One row per site across **every** tenant, plus platform-wide counts. Requires staff +
    `hosting.security.manage`.

    **The ordering is part of the contract: infected, then scanning, then clean** (#382 item 3). It is
    applied in the database over every site, not in the console over a page, and a client must preserve
    the server's order through its own filtering. The cursor is therefore composite (sort weight + id),
    which is opaque like every other cursor here.

    `filter` narrows the queue **server-side**. `attention` is not-clean **or** paused — a site the
    ladder suspended reads `clean` once the malware is gone and must stay in the queue until someone
    resumes it. Filtering client-side over a fetched page is how an infected site hides behind fifty
    clean ones (#487).

    `summary` counts over the whole platform, never over the returned page; `suspended` counts only
    sites *this ladder* suspended, because *Resume* here applies to no other kind. Rows carry the
    finding **count**, not the paths: a staff member who needs those opens the site (`getSiteSecurity`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        filter_ (ListSecurityOverviewFilter | Unset):  Default: ListSecurityOverviewFilter.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SecurityOverview
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        filter_=filter_,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    filter_: ListSecurityOverviewFilter | Unset = ListSecurityOverviewFilter.ALL,
) -> Response[Error | SecurityOverview]:
    """The platform-wide malware triage queue (staff).

     One row per site across **every** tenant, plus platform-wide counts. Requires staff +
    `hosting.security.manage`.

    **The ordering is part of the contract: infected, then scanning, then clean** (#382 item 3). It is
    applied in the database over every site, not in the console over a page, and a client must preserve
    the server's order through its own filtering. The cursor is therefore composite (sort weight + id),
    which is opaque like every other cursor here.

    `filter` narrows the queue **server-side**. `attention` is not-clean **or** paused — a site the
    ladder suspended reads `clean` once the malware is gone and must stay in the queue until someone
    resumes it. Filtering client-side over a fetched page is how an infected site hides behind fifty
    clean ones (#487).

    `summary` counts over the whole platform, never over the returned page; `suspended` counts only
    sites *this ladder* suspended, because *Resume* here applies to no other kind. Rows carry the
    finding **count**, not the paths: a staff member who needs those opens the site (`getSiteSecurity`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        filter_ (ListSecurityOverviewFilter | Unset):  Default: ListSecurityOverviewFilter.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SecurityOverview]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        filter_=filter_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    filter_: ListSecurityOverviewFilter | Unset = ListSecurityOverviewFilter.ALL,
) -> Error | SecurityOverview | None:
    """The platform-wide malware triage queue (staff).

     One row per site across **every** tenant, plus platform-wide counts. Requires staff +
    `hosting.security.manage`.

    **The ordering is part of the contract: infected, then scanning, then clean** (#382 item 3). It is
    applied in the database over every site, not in the console over a page, and a client must preserve
    the server's order through its own filtering. The cursor is therefore composite (sort weight + id),
    which is opaque like every other cursor here.

    `filter` narrows the queue **server-side**. `attention` is not-clean **or** paused — a site the
    ladder suspended reads `clean` once the malware is gone and must stay in the queue until someone
    resumes it. Filtering client-side over a fetched page is how an infected site hides behind fifty
    clean ones (#487).

    `summary` counts over the whole platform, never over the returned page; `suspended` counts only
    sites *this ladder* suspended, because *Resume* here applies to no other kind. Rows carry the
    finding **count**, not the paths: a staff member who needs those opens the site (`getSiteSecurity`).

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        filter_ (ListSecurityOverviewFilter | Unset):  Default: ListSecurityOverviewFilter.ALL.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SecurityOverview
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            filter_=filter_,
        )
    ).parsed
