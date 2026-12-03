from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.index_monitoring_sitemap_preview import IndexMonitoringSitemapPreview
from ...models.index_monitoring_sitemap_preview_request import IndexMonitoringSitemapPreviewRequest
from ...types import Response


def _get_kwargs(
    *,
    body: IndexMonitoringSitemapPreviewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/index-monitoring/sitemap-preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IndexMonitoringSitemapPreview | None:
    if response.status_code == 200:
        response_200 = IndexMonitoringSitemapPreview.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | IndexMonitoringSitemapPreview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringSitemapPreviewRequest,
) -> Response[Error | IndexMonitoringSitemapPreview]:
    """Count the pages a site's sitemap would add to index monitoring, before adding any.

     Reads the sitemap of `fqdn` (the one named in `sitemap_url`, or the usual `/wp-sitemap.xml`,
    `/sitemap.xml`, `/sitemap_index.xml`, one index level and up to ten child sitemaps) and answers
    which page paths on that host it lists, how many are already monitored, and how much room the plan
    has (`room`). It adds **nothing**: the dashboard shows this count first and then adds pages through
    `createIndexMonitoringTarget`, so the allowance, duplicate and row-ceiling rules apply to each page.

    A sitemap that cannot be read (none found, not on `fqdn`, not public, or too slow) answers `200`
    with `sitemap_url: null`, because a site with no sitemap is normal. `paths` is capped at the per-
    organisation target ceiling (500); `found` is the whole count. `other_host` counts page URLs on
    another host (usually `www.` against the apex) and `other_host_name` names the commonest one, so the
    customer can preview that name.

    Args:
        body (IndexMonitoringSitemapPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoringSitemapPreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringSitemapPreviewRequest,
) -> Error | IndexMonitoringSitemapPreview | None:
    """Count the pages a site's sitemap would add to index monitoring, before adding any.

     Reads the sitemap of `fqdn` (the one named in `sitemap_url`, or the usual `/wp-sitemap.xml`,
    `/sitemap.xml`, `/sitemap_index.xml`, one index level and up to ten child sitemaps) and answers
    which page paths on that host it lists, how many are already monitored, and how much room the plan
    has (`room`). It adds **nothing**: the dashboard shows this count first and then adds pages through
    `createIndexMonitoringTarget`, so the allowance, duplicate and row-ceiling rules apply to each page.

    A sitemap that cannot be read (none found, not on `fqdn`, not public, or too slow) answers `200`
    with `sitemap_url: null`, because a site with no sitemap is normal. `paths` is capped at the per-
    organisation target ceiling (500); `found` is the whole count. `other_host` counts page URLs on
    another host (usually `www.` against the apex) and `other_host_name` names the commonest one, so the
    customer can preview that name.

    Args:
        body (IndexMonitoringSitemapPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoringSitemapPreview
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringSitemapPreviewRequest,
) -> Response[Error | IndexMonitoringSitemapPreview]:
    """Count the pages a site's sitemap would add to index monitoring, before adding any.

     Reads the sitemap of `fqdn` (the one named in `sitemap_url`, or the usual `/wp-sitemap.xml`,
    `/sitemap.xml`, `/sitemap_index.xml`, one index level and up to ten child sitemaps) and answers
    which page paths on that host it lists, how many are already monitored, and how much room the plan
    has (`room`). It adds **nothing**: the dashboard shows this count first and then adds pages through
    `createIndexMonitoringTarget`, so the allowance, duplicate and row-ceiling rules apply to each page.

    A sitemap that cannot be read (none found, not on `fqdn`, not public, or too slow) answers `200`
    with `sitemap_url: null`, because a site with no sitemap is normal. `paths` is capped at the per-
    organisation target ceiling (500); `found` is the whole count. `other_host` counts page URLs on
    another host (usually `www.` against the apex) and `other_host_name` names the commonest one, so the
    customer can preview that name.

    Args:
        body (IndexMonitoringSitemapPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IndexMonitoringSitemapPreview]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: IndexMonitoringSitemapPreviewRequest,
) -> Error | IndexMonitoringSitemapPreview | None:
    """Count the pages a site's sitemap would add to index monitoring, before adding any.

     Reads the sitemap of `fqdn` (the one named in `sitemap_url`, or the usual `/wp-sitemap.xml`,
    `/sitemap.xml`, `/sitemap_index.xml`, one index level and up to ten child sitemaps) and answers
    which page paths on that host it lists, how many are already monitored, and how much room the plan
    has (`room`). It adds **nothing**: the dashboard shows this count first and then adds pages through
    `createIndexMonitoringTarget`, so the allowance, duplicate and row-ceiling rules apply to each page.

    A sitemap that cannot be read (none found, not on `fqdn`, not public, or too slow) answers `200`
    with `sitemap_url: null`, because a site with no sitemap is normal. `paths` is capped at the per-
    organisation target ceiling (500); `found` is the whole count. `other_host` counts page URLs on
    another host (usually `www.` against the apex) and `other_host_name` names the commonest one, so the
    customer can preview that name.

    Args:
        body (IndexMonitoringSitemapPreviewRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IndexMonitoringSitemapPreview
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
