from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_mysql_database_list import SiteMysqlDatabaseList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/databases".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMysqlDatabaseList | None:
    if response.status_code == 200:
        response_200 = SiteMysqlDatabaseList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteMysqlDatabaseList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMysqlDatabaseList]:
    """List a site's MySQL databases and the room to add more.

     The site's own database first, then every extra database it holds, each with its measured size (null
    when the server did not report one — never a made-up 0). Only sites on our own servers have this
    surface; any other site is `404`.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any database or FTP
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    **The ceiling is `included + paid`** (`docs/1081` §1). `included` is the plan's database allowance —
    a plan that publishes no figure still includes the site's own database, so it is never 0 — and
    `paid` counts the site's `extra_database` add-ons that are paid up today. `can_create` says whether
    one more fits under `limit`; `can_buy` says whether this caller may buy one more database for this
    site now, and `extra_price` is that price in the caller's currency (null when not on sale). A
    cancelled add-on never drops a database: the customer is refused a NEW one until they are back under
    the ceiling. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMysqlDatabaseList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMysqlDatabaseList | None:
    """List a site's MySQL databases and the room to add more.

     The site's own database first, then every extra database it holds, each with its measured size (null
    when the server did not report one — never a made-up 0). Only sites on our own servers have this
    surface; any other site is `404`.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any database or FTP
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    **The ceiling is `included + paid`** (`docs/1081` §1). `included` is the plan's database allowance —
    a plan that publishes no figure still includes the site's own database, so it is never 0 — and
    `paid` counts the site's `extra_database` add-ons that are paid up today. `can_create` says whether
    one more fits under `limit`; `can_buy` says whether this caller may buy one more database for this
    site now, and `extra_price` is that price in the caller's currency (null when not on sale). A
    cancelled add-on never drops a database: the customer is refused a NEW one until they are back under
    the ceiling. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMysqlDatabaseList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteMysqlDatabaseList]:
    """List a site's MySQL databases and the room to add more.

     The site's own database first, then every extra database it holds, each with its measured size (null
    when the server did not report one — never a made-up 0). Only sites on our own servers have this
    surface; any other site is `404`.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any database or FTP
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    **The ceiling is `included + paid`** (`docs/1081` §1). `included` is the plan's database allowance —
    a plan that publishes no figure still includes the site's own database, so it is never 0 — and
    `paid` counts the site's `extra_database` add-ons that are paid up today. `can_create` says whether
    one more fits under `limit`; `can_buy` says whether this caller may buy one more database for this
    site now, and `extra_price` is that price in the caller's currency (null when not on sale). A
    cancelled add-on never drops a database: the customer is refused a NEW one until they are back under
    the ceiling. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMysqlDatabaseList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteMysqlDatabaseList | None:
    """List a site's MySQL databases and the room to add more.

     The site's own database first, then every extra database it holds, each with its measured size (null
    when the server did not report one — never a made-up 0). Only sites on our own servers have this
    surface; any other site is `404`.

    **Served stale-while-revalidate** (`docs/1081` §"Freshness"): a reading from the last 60 s is
    returned as is; an older one (up to 7 days) is returned at once while one background refresh reads
    the server again; only a site with no reading reads the server in the request. Any database or FTP
    change through this API drops the cached reading, so the customer's own change is always visible on
    the next call.

    **The ceiling is `included + paid`** (`docs/1081` §1). `included` is the plan's database allowance —
    a plan that publishes no figure still includes the site's own database, so it is never 0 — and
    `paid` counts the site's `extra_database` add-ons that are paid up today. `can_create` says whether
    one more fits under `limit`; `can_buy` says whether this caller may buy one more database for this
    site now, and `extra_price` is that price in the caller's currency (null when not on sale). A
    cancelled add-on never drops a database: the customer is refused a NEW one until they are back under
    the ceiling. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMysqlDatabaseList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
