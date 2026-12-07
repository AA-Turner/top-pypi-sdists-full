from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ai_crawlers import SiteAiCrawlers
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    hours: int | Unset = 24,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hours"] = hours

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/ai-crawlers".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteAiCrawlers | None:
    if response.status_code == 200:
        response_200 = SiteAiCrawlers.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteAiCrawlers]:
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
    hours: int | Unset = 24,
) -> Response[Error | SiteAiCrawlers]:
    """Get the AI-crawler ledger and the allow/block choices for a site.

     The AI crawlers the platform recognises (`catalogue`), which of them fetched the site's own
    hostnames over the last `hours` (1-168, default 24) with requests, served and refused (`403`/`429`:
    this site's block, or a crawler claiming a name from outside its vendor's published ranges, refused
    by the server) counts, bytes and the top paths (`ledger`), and the saved choice per crawler
    (`rules`, `allow` by default). `ledger.available` is `false` when the log store could not be read,
    never an empty list that would read as "no crawler visited". `applied` is `false` while a saved
    choice is still being written to the site; `apply_error` says why a write failed. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiCrawlers]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteAiCrawlers | None:
    """Get the AI-crawler ledger and the allow/block choices for a site.

     The AI crawlers the platform recognises (`catalogue`), which of them fetched the site's own
    hostnames over the last `hours` (1-168, default 24) with requests, served and refused (`403`/`429`:
    this site's block, or a crawler claiming a name from outside its vendor's published ranges, refused
    by the server) counts, bytes and the top paths (`ledger`), and the saved choice per crawler
    (`rules`, `allow` by default). `ledger.available` is `false` when the log store could not be read,
    never an empty list that would read as "no crawler visited". `applied` is `false` while a saved
    choice is still being written to the site; `apply_error` says why a write failed. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiCrawlers
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        hours=hours,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Response[Error | SiteAiCrawlers]:
    """Get the AI-crawler ledger and the allow/block choices for a site.

     The AI crawlers the platform recognises (`catalogue`), which of them fetched the site's own
    hostnames over the last `hours` (1-168, default 24) with requests, served and refused (`403`/`429`:
    this site's block, or a crawler claiming a name from outside its vendor's published ranges, refused
    by the server) counts, bytes and the top paths (`ledger`), and the saved choice per crawler
    (`rules`, `allow` by default). `ledger.available` is `false` when the log store could not be read,
    never an empty list that would read as "no crawler visited". `applied` is `false` while a saved
    choice is still being written to the site; `apply_error` says why a write failed. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiCrawlers]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
) -> Error | SiteAiCrawlers | None:
    """Get the AI-crawler ledger and the allow/block choices for a site.

     The AI crawlers the platform recognises (`catalogue`), which of them fetched the site's own
    hostnames over the last `hours` (1-168, default 24) with requests, served and refused (`403`/`429`:
    this site's block, or a crawler claiming a name from outside its vendor's published ranges, refused
    by the server) counts, bytes and the top paths (`ledger`), and the saved choice per crawler
    (`rules`, `allow` by default). `ledger.available` is `false` when the log store could not be read,
    never an empty list that would read as "no crawler visited". `applied` is `false` while a saved
    choice is still being written to the site; `apply_error` says why a write failed. Requires
    `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiCrawlers
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            hours=hours,
        )
    ).parsed
