from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_web_logs import SiteWebLogs
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/web-logs".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteWebLogs | None:
    if response.status_code == 200:
        response_200 = SiteWebLogs.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteWebLogs]:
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
) -> Response[Error | SiteWebLogs]:
    """Get the tail of a site's access and error logs.

     The customer's own web-server logs for their own site. Until this endpoint existed a customer could
    not see their access log **at all**, which is why *"why is my site slow"* was a support ticket
    rather than a tab.

    ⛔ **The path is `/web-logs`, deliberately not `/logs`.** `/v1/ops/logs` is Loki and staff-only, and
    two endpoints differing by a prefix are two endpoints somebody confuses in a runbook at three in the
    morning.

    ⛔ `access` is a list of the customer's **visitors'** IP addresses — personal data held under the
    customer's lawful basis, not ours. It is served only to a principal entitled to the site, must not
    be cached by the client, and both streams are cut to their most recent bytes so a busy site cannot
    answer with tens of megabytes; `truncated` says so rather than implying the tail is the whole.
    `unreadable` is `true` when the vendor answered with a body naming neither log — which is **not**
    the same as a site with no traffic, and must never render as two empty panes.

    ⭐ Serves sites on **our own servers** as well as vendor-hosted ones (W43-54). A fleet site's access
    log is its own account's file; its error log is filtered for that account **on the host**, so no
    other tenant's lines are ever transferred. Each stream carries its own `*_available`, because on the
    fleet one log can be readable while the other is not.

    Requires `sites.view` **and** `sites.panel_access`. `404` for a site that does not exist or is not
    in scope.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWebLogs]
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
) -> Error | SiteWebLogs | None:
    """Get the tail of a site's access and error logs.

     The customer's own web-server logs for their own site. Until this endpoint existed a customer could
    not see their access log **at all**, which is why *"why is my site slow"* was a support ticket
    rather than a tab.

    ⛔ **The path is `/web-logs`, deliberately not `/logs`.** `/v1/ops/logs` is Loki and staff-only, and
    two endpoints differing by a prefix are two endpoints somebody confuses in a runbook at three in the
    morning.

    ⛔ `access` is a list of the customer's **visitors'** IP addresses — personal data held under the
    customer's lawful basis, not ours. It is served only to a principal entitled to the site, must not
    be cached by the client, and both streams are cut to their most recent bytes so a busy site cannot
    answer with tens of megabytes; `truncated` says so rather than implying the tail is the whole.
    `unreadable` is `true` when the vendor answered with a body naming neither log — which is **not**
    the same as a site with no traffic, and must never render as two empty panes.

    ⭐ Serves sites on **our own servers** as well as vendor-hosted ones (W43-54). A fleet site's access
    log is its own account's file; its error log is filtered for that account **on the host**, so no
    other tenant's lines are ever transferred. Each stream carries its own `*_available`, because on the
    fleet one log can be readable while the other is not.

    Requires `sites.view` **and** `sites.panel_access`. `404` for a site that does not exist or is not
    in scope.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWebLogs
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWebLogs]:
    """Get the tail of a site's access and error logs.

     The customer's own web-server logs for their own site. Until this endpoint existed a customer could
    not see their access log **at all**, which is why *"why is my site slow"* was a support ticket
    rather than a tab.

    ⛔ **The path is `/web-logs`, deliberately not `/logs`.** `/v1/ops/logs` is Loki and staff-only, and
    two endpoints differing by a prefix are two endpoints somebody confuses in a runbook at three in the
    morning.

    ⛔ `access` is a list of the customer's **visitors'** IP addresses — personal data held under the
    customer's lawful basis, not ours. It is served only to a principal entitled to the site, must not
    be cached by the client, and both streams are cut to their most recent bytes so a busy site cannot
    answer with tens of megabytes; `truncated` says so rather than implying the tail is the whole.
    `unreadable` is `true` when the vendor answered with a body naming neither log — which is **not**
    the same as a site with no traffic, and must never render as two empty panes.

    ⭐ Serves sites on **our own servers** as well as vendor-hosted ones (W43-54). A fleet site's access
    log is its own account's file; its error log is filtered for that account **on the host**, so no
    other tenant's lines are ever transferred. Each stream carries its own `*_available`, because on the
    fleet one log can be readable while the other is not.

    Requires `sites.view` **and** `sites.panel_access`. `404` for a site that does not exist or is not
    in scope.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWebLogs]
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
) -> Error | SiteWebLogs | None:
    """Get the tail of a site's access and error logs.

     The customer's own web-server logs for their own site. Until this endpoint existed a customer could
    not see their access log **at all**, which is why *"why is my site slow"* was a support ticket
    rather than a tab.

    ⛔ **The path is `/web-logs`, deliberately not `/logs`.** `/v1/ops/logs` is Loki and staff-only, and
    two endpoints differing by a prefix are two endpoints somebody confuses in a runbook at three in the
    morning.

    ⛔ `access` is a list of the customer's **visitors'** IP addresses — personal data held under the
    customer's lawful basis, not ours. It is served only to a principal entitled to the site, must not
    be cached by the client, and both streams are cut to their most recent bytes so a busy site cannot
    answer with tens of megabytes; `truncated` says so rather than implying the tail is the whole.
    `unreadable` is `true` when the vendor answered with a body naming neither log — which is **not**
    the same as a site with no traffic, and must never render as two empty panes.

    ⭐ Serves sites on **our own servers** as well as vendor-hosted ones (W43-54). A fleet site's access
    log is its own account's file; its error log is filtered for that account **on the host**, so no
    other tenant's lines are ever transferred. Each stream carries its own `*_available`, because on the
    fleet one log can be readable while the other is not.

    Requires `sites.view` **and** `sites.panel_access`. `404` for a site that does not exist or is not
    in scope.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWebLogs
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
