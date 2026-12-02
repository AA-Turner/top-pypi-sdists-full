from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_security import SiteSecurity
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/security".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSecurity | None:
    if response.status_code == 200:
        response_200 = SiteSecurity.from_dict(response.json())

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
) -> Response[Error | SiteSecurity]:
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
) -> Response[Error | SiteSecurity]:
    """A site's malware state and live findings.

     The per-site Tools tab's *Malware and security* card — the scan verdict, when it last completed, and
    every live finding. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or
    unknown id is a `404`, exactly like `getSite`.

    **This reads a stored projection and never calls the scanner.** The card mounts with the Tools tab
    for every site and polls while a scan is in flight, so a vendor round-trip here would be an un-
    cached external call in a hot path (CLAUDE.md §2.16). A scan is a durable Temporal workflow (§2.9)
    that writes the row this returns.

    `status: clean` with `last_scan_at: null` means **not scanned yet** — one nullable timestamp rather
    than a fourth status. "We could not look" is deliberately distinguishable from "we looked and it is
    fine", because neither a failed nor an un-attempted scan stamps `last_scan_at`.

    ⛔ **"We tried and could not" and "we have never tried" are different facts and arrive in different
    fields.** `last_scan_error` carries the first (an attempt ran and broke — an unreachable host, a
    vendor error, a scan abandoned after timing out); `unavailable_reason` carries the second as a
    machine identifier (nothing is attached to scan this site, or its platform cannot be scanned at
    all). They are never both non-empty. Render the first as a warning and the second as a neutral
    notice: showing *"we couldn't scan this site"* over a scan that was never attempted tells a customer
    their site might be infected when nothing of the sort is known.

    `detections[].path` is always **relative to the document root** — an absolute path would disclose
    the host account handle and the fleet's filesystem layout (§2.4).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurity]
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
) -> Error | SiteSecurity | None:
    """A site's malware state and live findings.

     The per-site Tools tab's *Malware and security* card — the scan verdict, when it last completed, and
    every live finding. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or
    unknown id is a `404`, exactly like `getSite`.

    **This reads a stored projection and never calls the scanner.** The card mounts with the Tools tab
    for every site and polls while a scan is in flight, so a vendor round-trip here would be an un-
    cached external call in a hot path (CLAUDE.md §2.16). A scan is a durable Temporal workflow (§2.9)
    that writes the row this returns.

    `status: clean` with `last_scan_at: null` means **not scanned yet** — one nullable timestamp rather
    than a fourth status. "We could not look" is deliberately distinguishable from "we looked and it is
    fine", because neither a failed nor an un-attempted scan stamps `last_scan_at`.

    ⛔ **"We tried and could not" and "we have never tried" are different facts and arrive in different
    fields.** `last_scan_error` carries the first (an attempt ran and broke — an unreachable host, a
    vendor error, a scan abandoned after timing out); `unavailable_reason` carries the second as a
    machine identifier (nothing is attached to scan this site, or its platform cannot be scanned at
    all). They are never both non-empty. Render the first as a warning and the second as a neutral
    notice: showing *"we couldn't scan this site"* over a scan that was never attempted tells a customer
    their site might be infected when nothing of the sort is known.

    `detections[].path` is always **relative to the document root** — an absolute path would disclose
    the host account handle and the fleet's filesystem layout (§2.4).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurity
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteSecurity]:
    """A site's malware state and live findings.

     The per-site Tools tab's *Malware and security* card — the scan verdict, when it last completed, and
    every live finding. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or
    unknown id is a `404`, exactly like `getSite`.

    **This reads a stored projection and never calls the scanner.** The card mounts with the Tools tab
    for every site and polls while a scan is in flight, so a vendor round-trip here would be an un-
    cached external call in a hot path (CLAUDE.md §2.16). A scan is a durable Temporal workflow (§2.9)
    that writes the row this returns.

    `status: clean` with `last_scan_at: null` means **not scanned yet** — one nullable timestamp rather
    than a fourth status. "We could not look" is deliberately distinguishable from "we looked and it is
    fine", because neither a failed nor an un-attempted scan stamps `last_scan_at`.

    ⛔ **"We tried and could not" and "we have never tried" are different facts and arrive in different
    fields.** `last_scan_error` carries the first (an attempt ran and broke — an unreachable host, a
    vendor error, a scan abandoned after timing out); `unavailable_reason` carries the second as a
    machine identifier (nothing is attached to scan this site, or its platform cannot be scanned at
    all). They are never both non-empty. Render the first as a warning and the second as a neutral
    notice: showing *"we couldn't scan this site"* over a scan that was never attempted tells a customer
    their site might be infected when nothing of the sort is known.

    `detections[].path` is always **relative to the document root** — an absolute path would disclose
    the host account handle and the fleet's filesystem layout (§2.4).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSecurity]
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
) -> Error | SiteSecurity | None:
    """A site's malware state and live findings.

     The per-site Tools tab's *Malware and security* card — the scan verdict, when it last completed, and
    every live finding. RLS-scoped to a site the caller can view (`sites.view`); an out-of-scope or
    unknown id is a `404`, exactly like `getSite`.

    **This reads a stored projection and never calls the scanner.** The card mounts with the Tools tab
    for every site and polls while a scan is in flight, so a vendor round-trip here would be an un-
    cached external call in a hot path (CLAUDE.md §2.16). A scan is a durable Temporal workflow (§2.9)
    that writes the row this returns.

    `status: clean` with `last_scan_at: null` means **not scanned yet** — one nullable timestamp rather
    than a fourth status. "We could not look" is deliberately distinguishable from "we looked and it is
    fine", because neither a failed nor an un-attempted scan stamps `last_scan_at`.

    ⛔ **"We tried and could not" and "we have never tried" are different facts and arrive in different
    fields.** `last_scan_error` carries the first (an attempt ran and broke — an unreachable host, a
    vendor error, a scan abandoned after timing out); `unavailable_reason` carries the second as a
    machine identifier (nothing is attached to scan this site, or its platform cannot be scanned at
    all). They are never both non-empty. Render the first as a warning and the second as a neutral
    notice: showing *"we couldn't scan this site"* over a scan that was never attempted tells a customer
    their site might be infected when nothing of the sort is known.

    `detections[].path` is always **relative to the document root** — an absolute path would disclose
    the host account handle and the fleet's filesystem layout (§2.4).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSecurity
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
