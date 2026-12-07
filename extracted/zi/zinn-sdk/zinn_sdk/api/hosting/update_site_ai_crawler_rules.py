from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_ai_crawler_rules_update import SiteAiCrawlerRulesUpdate
from ...models.site_ai_crawlers import SiteAiCrawlers
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteAiCrawlerRulesUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/ai-crawlers/rules".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteAiCrawlers | None:
    if response.status_code == 202:
        response_202 = SiteAiCrawlers.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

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
    body: SiteAiCrawlerRulesUpdate,
) -> Response[Error | SiteAiCrawlers]:
    """Allow or block AI crawlers on a site.

     Saves `{crawler: allow|block}` for the named crawlers (others keep their saved choice) and returns
    `202`: the write to the site runs in the background and `applied` turns `true` when the server
    confirms it. A blocked crawler gets `403` on every path except `/robots.txt`. A robots-only token
    (`robots_only`, e.g. `google-extended`) has no fetcher of its own and is only listed in robots.txt.
    An unknown crawler or action is refused `422`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAiCrawlerRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiCrawlers]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteAiCrawlerRulesUpdate,
) -> Error | SiteAiCrawlers | None:
    """Allow or block AI crawlers on a site.

     Saves `{crawler: allow|block}` for the named crawlers (others keep their saved choice) and returns
    `202`: the write to the site runs in the background and `applied` turns `true` when the server
    confirms it. A blocked crawler gets `403` on every path except `/robots.txt`. A robots-only token
    (`robots_only`, e.g. `google-extended`) has no fetcher of its own and is only listed in robots.txt.
    An unknown crawler or action is refused `422`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAiCrawlerRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAiCrawlers
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteAiCrawlerRulesUpdate,
) -> Response[Error | SiteAiCrawlers]:
    """Allow or block AI crawlers on a site.

     Saves `{crawler: allow|block}` for the named crawlers (others keep their saved choice) and returns
    `202`: the write to the site runs in the background and `applied` turns `true` when the server
    confirms it. A blocked crawler gets `403` on every path except `/robots.txt`. A robots-only token
    (`robots_only`, e.g. `google-extended`) has no fetcher of its own and is only listed in robots.txt.
    An unknown crawler or action is refused `422`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAiCrawlerRulesUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAiCrawlers]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteAiCrawlerRulesUpdate,
) -> Error | SiteAiCrawlers | None:
    """Allow or block AI crawlers on a site.

     Saves `{crawler: allow|block}` for the named crawlers (others keep their saved choice) and returns
    `202`: the write to the site runs in the background and `applied` turns `true` when the server
    confirms it. A blocked crawler gets `403` on every path except `/robots.txt`. A robots-only token
    (`robots_only`, e.g. `google-extended`) has no fetcher of its own and is only listed in robots.txt.
    An unknown crawler or action is refused `422`. Requires `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAiCrawlerRulesUpdate):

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
            body=body,
        )
    ).parsed
