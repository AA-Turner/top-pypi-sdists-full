from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_apm_trace_detail import SiteApmTraceDetail
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    trace_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/apm/traces/{trace_id}".format(
            site_id=quote(str(site_id), safe=""),
            trace_id=quote(str(trace_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteApmTraceDetail | None:
    if response.status_code == 200:
        response_200 = SiteApmTraceDetail.from_dict(response.json())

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
) -> Response[Error | SiteApmTraceDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    trace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteApmTraceDetail]:
    """Show where one kept request's milliseconds went.

     The function-level breakdown for one stored request: which WordPress plugin, PHP extension, PHP
    function or SQL query consumed the time, heaviest first, with the call site relative to the site's
    own document root.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here. That redaction is why a slow query can be shown to a customer at all.

    ⛔ A trace past retention answers `404` rather than `410`: the customer's next action is identical,
    and a distinct code would be an oracle for which trace ids ever existed.

    Requires `sites.view` and the `request_profiling` entitlement. A trace belonging to another site
    answers `404`, never another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trace_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApmTraceDetail]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        trace_id=trace_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    trace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteApmTraceDetail | None:
    """Show where one kept request's milliseconds went.

     The function-level breakdown for one stored request: which WordPress plugin, PHP extension, PHP
    function or SQL query consumed the time, heaviest first, with the call site relative to the site's
    own document root.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here. That redaction is why a slow query can be shown to a customer at all.

    ⛔ A trace past retention answers `404` rather than `410`: the customer's next action is identical,
    and a distinct code would be an oracle for which trace ids ever existed.

    Requires `sites.view` and the `request_profiling` entitlement. A trace belonging to another site
    answers `404`, never another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trace_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApmTraceDetail
    """

    return sync_detailed(
        site_id=site_id,
        trace_id=trace_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    trace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteApmTraceDetail]:
    """Show where one kept request's milliseconds went.

     The function-level breakdown for one stored request: which WordPress plugin, PHP extension, PHP
    function or SQL query consumed the time, heaviest first, with the call site relative to the site's
    own document root.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here. That redaction is why a slow query can be shown to a customer at all.

    ⛔ A trace past retention answers `404` rather than `410`: the customer's next action is identical,
    and a distinct code would be an oracle for which trace ids ever existed.

    Requires `sites.view` and the `request_profiling` entitlement. A trace belonging to another site
    answers `404`, never another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trace_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApmTraceDetail]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        trace_id=trace_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    trace_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteApmTraceDetail | None:
    """Show where one kept request's milliseconds went.

     The function-level breakdown for one stored request: which WordPress plugin, PHP extension, PHP
    function or SQL query consumed the time, heaviest first, with the call site relative to the site's
    own document root.

    ⭐ SQL literals arrive already redacted by the vendor (`WHERE autoload IN ('xxx')`) and are neither
    restored nor re-redacted here. That redaction is why a slow query can be shown to a customer at all.

    ⛔ A trace past retention answers `404` rather than `410`: the customer's next action is identical,
    and a distinct code would be an oracle for which trace ids ever existed.

    Requires `sites.view` and the `request_profiling` entitlement. A trace belonging to another site
    answers `404`, never another tenant's data.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        trace_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApmTraceDetail
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            trace_id=trace_id,
            client=client,
        )
    ).parsed
