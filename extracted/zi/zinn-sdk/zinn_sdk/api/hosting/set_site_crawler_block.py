from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.crawler_block import CrawlerBlock
from ...models.crawler_block_update import CrawlerBlockUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CrawlerBlockUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/crawler-block".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CrawlerBlock | Error | None:
    if response.status_code == 200:
        response_200 = CrawlerBlock.from_dict(response.json())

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
) -> Response[CrawlerBlock | Error]:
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
    body: CrawlerBlockUpdate,
) -> Response[CrawlerBlock | Error]:
    """Deprecated: replace a site's blocked-crawler selection (use setCrawlerPolicy).

     Deprecated: use `setCrawlerPolicy`. Replaces the blocked set. Only keys from `available_bots` are
    accepted; an unknown key is rejected rather than ignored. Settings this surface does not expose
    (`robots_txt`, `ip_deny`) are preserved, never reset. Answers at once with `enforcement.reason:
    pending` on a platform that can carry the rules; a background workflow writes the server and records
    the outcome, which the GET then returns. Requires `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerBlockUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerBlock | Error]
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
    body: CrawlerBlockUpdate,
) -> CrawlerBlock | Error | None:
    """Deprecated: replace a site's blocked-crawler selection (use setCrawlerPolicy).

     Deprecated: use `setCrawlerPolicy`. Replaces the blocked set. Only keys from `available_bots` are
    accepted; an unknown key is rejected rather than ignored. Settings this surface does not expose
    (`robots_txt`, `ip_deny`) are preserved, never reset. Answers at once with `enforcement.reason:
    pending` on a platform that can carry the rules; a background workflow writes the server and records
    the outcome, which the GET then returns. Requires `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerBlockUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerBlock | Error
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
    body: CrawlerBlockUpdate,
) -> Response[CrawlerBlock | Error]:
    """Deprecated: replace a site's blocked-crawler selection (use setCrawlerPolicy).

     Deprecated: use `setCrawlerPolicy`. Replaces the blocked set. Only keys from `available_bots` are
    accepted; an unknown key is rejected rather than ignored. Settings this surface does not expose
    (`robots_txt`, `ip_deny`) are preserved, never reset. Answers at once with `enforcement.reason:
    pending` on a platform that can carry the rules; a background workflow writes the server and records
    the outcome, which the GET then returns. Requires `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerBlockUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CrawlerBlock | Error]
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
    body: CrawlerBlockUpdate,
) -> CrawlerBlock | Error | None:
    """Deprecated: replace a site's blocked-crawler selection (use setCrawlerPolicy).

     Deprecated: use `setCrawlerPolicy`. Replaces the blocked set. Only keys from `available_bots` are
    accepted; an unknown key is rejected rather than ignored. Settings this surface does not expose
    (`robots_txt`, `ip_deny`) are preserved, never reset. Answers at once with `enforcement.reason:
    pending` on a platform that can carry the rules; a background workflow writes the server and records
    the outcome, which the GET then returns. Requires `sites.crawler.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CrawlerBlockUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CrawlerBlock | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
