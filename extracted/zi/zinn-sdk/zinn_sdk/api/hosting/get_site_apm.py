from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_apm_summary import SiteApmSummary
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    hours: int | Unset = 24,
    limit: int | Unset = 10,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["hours"] = hours

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/apm".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteApmSummary | None:
    if response.status_code == 200:
        response_200 = SiteApmSummary.from_dict(response.json())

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
) -> Response[Error | SiteApmSummary]:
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
    limit: int | Unset = 10,
) -> Response[Error | SiteApmSummary]:
    """Ranked transactions, ranked hotspots and the hourly timeline for a site.

     Stored, aggregated PHP profiling: which **pages** cost the most server time, which **plugin, PHP
    function or SQL query** is eating it, and how the site's PHP execution time has moved hour by hour.

    ⭐ Read from rows, not from the machine. The sibling `…/performance/slow-requests` surface opens an
    SSH session to the worker box on every call; this one is a database query, which is why it can be
    rendered on a customer-facing tab without a §2.16 problem.

    ⛔ **An empty payload is a `200` WITH A REASON.** `enrolment_state` says which of four things
    happened — `unknown` (not collected yet), `enrolled` (collected, and the site was genuinely quiet),
    `refused` (the server would not start tracing), `unsupported` (hosting that cannot trace). A surface
    that cannot tell a quiet site from a feature that is switched off was the live state of the fleet on
    2026-09-03: one of two boxes had zero sites enrolled and every screen said "nothing traced yet".

    Requires `sites.view` and the `request_profiling` entitlement, which is included on every product
    line. No visitor IP addresses appear in the response — the field does not exist at any layer beneath
    this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApmSummary]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
        limit=limit,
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
    limit: int | Unset = 10,
) -> Error | SiteApmSummary | None:
    """Ranked transactions, ranked hotspots and the hourly timeline for a site.

     Stored, aggregated PHP profiling: which **pages** cost the most server time, which **plugin, PHP
    function or SQL query** is eating it, and how the site's PHP execution time has moved hour by hour.

    ⭐ Read from rows, not from the machine. The sibling `…/performance/slow-requests` surface opens an
    SSH session to the worker box on every call; this one is a database query, which is why it can be
    rendered on a customer-facing tab without a §2.16 problem.

    ⛔ **An empty payload is a `200` WITH A REASON.** `enrolment_state` says which of four things
    happened — `unknown` (not collected yet), `enrolled` (collected, and the site was genuinely quiet),
    `refused` (the server would not start tracing), `unsupported` (hosting that cannot trace). A surface
    that cannot tell a quiet site from a feature that is switched off was the live state of the fleet on
    2026-09-03: one of two boxes had zero sites enrolled and every screen said "nothing traced yet".

    Requires `sites.view` and the `request_profiling` entitlement, which is included on every product
    line. No visitor IP addresses appear in the response — the field does not exist at any layer beneath
    this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApmSummary
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        hours=hours,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
    limit: int | Unset = 10,
) -> Response[Error | SiteApmSummary]:
    """Ranked transactions, ranked hotspots and the hourly timeline for a site.

     Stored, aggregated PHP profiling: which **pages** cost the most server time, which **plugin, PHP
    function or SQL query** is eating it, and how the site's PHP execution time has moved hour by hour.

    ⭐ Read from rows, not from the machine. The sibling `…/performance/slow-requests` surface opens an
    SSH session to the worker box on every call; this one is a database query, which is why it can be
    rendered on a customer-facing tab without a §2.16 problem.

    ⛔ **An empty payload is a `200` WITH A REASON.** `enrolment_state` says which of four things
    happened — `unknown` (not collected yet), `enrolled` (collected, and the site was genuinely quiet),
    `refused` (the server would not start tracing), `unsupported` (hosting that cannot trace). A surface
    that cannot tell a quiet site from a feature that is switched off was the live state of the fleet on
    2026-09-03: one of two boxes had zero sites enrolled and every screen said "nothing traced yet".

    Requires `sites.view` and the `request_profiling` entitlement, which is included on every product
    line. No visitor IP addresses appear in the response — the field does not exist at any layer beneath
    this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApmSummary]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hours=hours,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    hours: int | Unset = 24,
    limit: int | Unset = 10,
) -> Error | SiteApmSummary | None:
    """Ranked transactions, ranked hotspots and the hourly timeline for a site.

     Stored, aggregated PHP profiling: which **pages** cost the most server time, which **plugin, PHP
    function or SQL query** is eating it, and how the site's PHP execution time has moved hour by hour.

    ⭐ Read from rows, not from the machine. The sibling `…/performance/slow-requests` surface opens an
    SSH session to the worker box on every call; this one is a database query, which is why it can be
    rendered on a customer-facing tab without a §2.16 problem.

    ⛔ **An empty payload is a `200` WITH A REASON.** `enrolment_state` says which of four things
    happened — `unknown` (not collected yet), `enrolled` (collected, and the site was genuinely quiet),
    `refused` (the server would not start tracing), `unsupported` (hosting that cannot trace). A surface
    that cannot tell a quiet site from a feature that is switched off was the live state of the fleet on
    2026-09-03: one of two boxes had zero sites enrolled and every screen said "nothing traced yet".

    Requires `sites.view` and the `request_profiling` entitlement, which is included on every product
    line. No visitor IP addresses appear in the response — the field does not exist at any layer beneath
    this one.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        hours (int | Unset):  Default: 24.
        limit (int | Unset):  Default: 10.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApmSummary
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            hours=hours,
            limit=limit,
        )
    ).parsed
