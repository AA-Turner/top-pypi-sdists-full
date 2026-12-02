from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.preview_site_word_press_search_replace_body import PreviewSiteWordPressSearchReplaceBody
from ...models.preview_site_word_press_search_replace_response_200 import PreviewSiteWordPressSearchReplaceResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: PreviewSiteWordPressSearchReplaceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/search-replace/preview".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PreviewSiteWordPressSearchReplaceResponse200 | None:
    if response.status_code == 200:
        response_200 = PreviewSiteWordPressSearchReplaceResponse200.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PreviewSiteWordPressSearchReplaceResponse200]:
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
    body: PreviewSiteWordPressSearchReplaceBody,
) -> Response[Error | PreviewSiteWordPressSearchReplaceResponse200]:
    """Count what a search and replace would change, without changing anything.

     P3-094. A `wp search-replace --dry-run` with the run's own flags (`--all-tables --precise --report-
    changed-only`, and the same `tables`), so the count a customer confirms is the count the run
    rewrites. `matches` lists each table column with at least one match; `total` is wp-cli's own figure.
    Read-only: no backup, no activity row. Runs in the request; a database too large to scan within the
    request budget answers `503`, and the rewrite itself can still be run. The same refusals as the run
    (`wp_search_replace` capability, WordPress installed, non-blank `search`). Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PreviewSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewSiteWordPressSearchReplaceResponse200]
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
    body: PreviewSiteWordPressSearchReplaceBody,
) -> Error | PreviewSiteWordPressSearchReplaceResponse200 | None:
    """Count what a search and replace would change, without changing anything.

     P3-094. A `wp search-replace --dry-run` with the run's own flags (`--all-tables --precise --report-
    changed-only`, and the same `tables`), so the count a customer confirms is the count the run
    rewrites. `matches` lists each table column with at least one match; `total` is wp-cli's own figure.
    Read-only: no backup, no activity row. Runs in the request; a database too large to scan within the
    request budget answers `503`, and the rewrite itself can still be run. The same refusals as the run
    (`wp_search_replace` capability, WordPress installed, non-blank `search`). Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PreviewSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewSiteWordPressSearchReplaceResponse200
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
    body: PreviewSiteWordPressSearchReplaceBody,
) -> Response[Error | PreviewSiteWordPressSearchReplaceResponse200]:
    """Count what a search and replace would change, without changing anything.

     P3-094. A `wp search-replace --dry-run` with the run's own flags (`--all-tables --precise --report-
    changed-only`, and the same `tables`), so the count a customer confirms is the count the run
    rewrites. `matches` lists each table column with at least one match; `total` is wp-cli's own figure.
    Read-only: no backup, no activity row. Runs in the request; a database too large to scan within the
    request budget answers `503`, and the rewrite itself can still be run. The same refusals as the run
    (`wp_search_replace` capability, WordPress installed, non-blank `search`). Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PreviewSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PreviewSiteWordPressSearchReplaceResponse200]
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
    body: PreviewSiteWordPressSearchReplaceBody,
) -> Error | PreviewSiteWordPressSearchReplaceResponse200 | None:
    """Count what a search and replace would change, without changing anything.

     P3-094. A `wp search-replace --dry-run` with the run's own flags (`--all-tables --precise --report-
    changed-only`, and the same `tables`), so the count a customer confirms is the count the run
    rewrites. `matches` lists each table column with at least one match; `total` is wp-cli's own figure.
    Read-only: no backup, no activity row. Runs in the request; a database too large to scan within the
    request budget answers `503`, and the rewrite itself can still be run. The same refusals as the run
    (`wp_search_replace` capability, WordPress installed, non-blank `search`). Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PreviewSiteWordPressSearchReplaceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PreviewSiteWordPressSearchReplaceResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
