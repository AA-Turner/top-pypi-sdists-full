from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_slow_request_breakdown import SiteSlowRequestBreakdown
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    task_id: str,
    request_id: int,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/performance/slow-requests/{task_id}/{request_id}".format(
            site_id=quote(str(site_id), safe=""),
            task_id=quote(str(task_id), safe=""),
            request_id=quote(str(request_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteSlowRequestBreakdown | None:
    if response.status_code == 200:
        response_200 = SiteSlowRequestBreakdown.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SiteSlowRequestBreakdown]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    task_id: str,
    request_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSlowRequestBreakdown]:
    """Show where one request's milliseconds went.

     The cost breakdown for a single traced request: which WordPress plugin, PHP extension, PHP function
    or SQL query consumed the time, heaviest first, with the call site relative to the site's own
    document root.

    ⭐ Rows are merged by name — the vendor emits one row per call site, so a plugin called from four
    places arrives four times and would otherwise render as four small percentages instead of one real
    one.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here.

    Requires `sites.view`. A task that does not belong to this site answers `503` with a sentence, never
    another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        request_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSlowRequestBreakdown]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        task_id=task_id,
        request_id=request_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    task_id: str,
    request_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSlowRequestBreakdown | None:
    """Show where one request's milliseconds went.

     The cost breakdown for a single traced request: which WordPress plugin, PHP extension, PHP function
    or SQL query consumed the time, heaviest first, with the call site relative to the site's own
    document root.

    ⭐ Rows are merged by name — the vendor emits one row per call site, so a plugin called from four
    places arrives four times and would otherwise render as four small percentages instead of one real
    one.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here.

    Requires `sites.view`. A task that does not belong to this site answers `503` with a sentence, never
    another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        request_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSlowRequestBreakdown
    """

    return sync_detailed(
        site_id=site_id,
        task_id=task_id,
        request_id=request_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    task_id: str,
    request_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSlowRequestBreakdown]:
    """Show where one request's milliseconds went.

     The cost breakdown for a single traced request: which WordPress plugin, PHP extension, PHP function
    or SQL query consumed the time, heaviest first, with the call site relative to the site's own
    document root.

    ⭐ Rows are merged by name — the vendor emits one row per call site, so a plugin called from four
    places arrives four times and would otherwise render as four small percentages instead of one real
    one.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here.

    Requires `sites.view`. A task that does not belong to this site answers `503` with a sentence, never
    another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        request_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSlowRequestBreakdown]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        task_id=task_id,
        request_id=request_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    task_id: str,
    request_id: int,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteSlowRequestBreakdown | None:
    """Show where one request's milliseconds went.

     The cost breakdown for a single traced request: which WordPress plugin, PHP extension, PHP function
    or SQL query consumed the time, heaviest first, with the call site relative to the site's own
    document root.

    ⭐ Rows are merged by name — the vendor emits one row per call site, so a plugin called from four
    places arrives four times and would otherwise render as four small percentages instead of one real
    one.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here.

    Requires `sites.view`. A task that does not belong to this site answers `503` with a sentence, never
    another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        request_id (int):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSlowRequestBreakdown
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            task_id=task_id,
            request_id=request_id,
            client=client,
        )
    ).parsed
