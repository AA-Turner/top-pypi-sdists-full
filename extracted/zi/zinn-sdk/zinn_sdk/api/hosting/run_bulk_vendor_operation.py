from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_vendor_operation_request import BulkVendorOperationRequest
from ...models.bulk_vendor_operation_result import BulkVendorOperationResult
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: BulkVendorOperationRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/bulk-vendor-operation",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> BulkVendorOperationResult | Error | None:
    if response.status_code == 200:
        response_200 = BulkVendorOperationResult.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[BulkVendorOperationResult | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkVendorOperationRequest,
) -> Response[BulkVendorOperationResult | Error]:
    """Deprecated: one hosting-platform operation across many sites (use createBulkJob).

     ⛔ **Deprecated since 2026-12-08; stops answering on 2027-03-11.** Use `previewBulkJob` then
    `createBulkJob` (`POST /v1/bulk-jobs`): `cdn_purge`, `malware_scan` and `clear_ip_blocks` are
    durable job operations with a per-site preview, a typed confirmation where one is needed and a per-
    site report. This endpoint runs inside the request, with no preview and no job record. Every
    response carries `Deprecation`, `Sunset` and a `Link` to the changelog.

    Purge caches, fetch malware-scan results, regenerate sitemaps or set IP blocks for a whole selection
    of sites in **one call to the underlying hosting platform**, instead of one call per site.

    ⛔ **This is a rate-limit control, not a convenience.** The upstream platform limits by source IP —
    the one thing an API key cannot smooth — so 400 sites purged one at a time is 400 requests through a
    shared outbound pool that every other integration also uses. Here it is 8. `vendor_calls` in the
    response is that number, returned so a client can see the guarantee holding; if it ever equals the
    number of sites, the batching has regressed.

    ⛔⛔ **The response is per site and is never a bare success.** The platform answers per package and a
    batch can come back partially acknowledged, so results arrive in three disjoint lists that add up to
    `requested`:
    `succeeded` (the vendor confirmed it), `failed` (the vendor was asked and did not confirm, or the
    batch errored) and `skipped` (we could not ask at all — the site is not on a vendor hosting package,
    or it has no recorded package id). A client that renders only `succeeded` will tell a customer about
    42 sites when they selected 50.

    ⚠️ Only site ids are accepted, never vendor package ids: a package id is an integer anyone could
    type and the upstream platform would act on it regardless of which customer it belongs to. Ids are
    resolved inside the caller's own organisation.

    ⛔ Two of the platform's bulk operations are deliberately **not** offered. Country-blocking appends a
    line to the site's `.htaccess` on every call and never removes it, so it is not safe behind a retry
    — set it per site instead. Bulk deletion would bypass the quarantine, audit and undo that the normal
    delete flow provides. Asking for either answers `422` naming the reason and the alternative.

    Requires `sites.view` and `sites.restart`.

    Args:
        body (BulkVendorOperationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkVendorOperationResult | Error]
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
    body: BulkVendorOperationRequest,
) -> BulkVendorOperationResult | Error | None:
    """Deprecated: one hosting-platform operation across many sites (use createBulkJob).

     ⛔ **Deprecated since 2026-12-08; stops answering on 2027-03-11.** Use `previewBulkJob` then
    `createBulkJob` (`POST /v1/bulk-jobs`): `cdn_purge`, `malware_scan` and `clear_ip_blocks` are
    durable job operations with a per-site preview, a typed confirmation where one is needed and a per-
    site report. This endpoint runs inside the request, with no preview and no job record. Every
    response carries `Deprecation`, `Sunset` and a `Link` to the changelog.

    Purge caches, fetch malware-scan results, regenerate sitemaps or set IP blocks for a whole selection
    of sites in **one call to the underlying hosting platform**, instead of one call per site.

    ⛔ **This is a rate-limit control, not a convenience.** The upstream platform limits by source IP —
    the one thing an API key cannot smooth — so 400 sites purged one at a time is 400 requests through a
    shared outbound pool that every other integration also uses. Here it is 8. `vendor_calls` in the
    response is that number, returned so a client can see the guarantee holding; if it ever equals the
    number of sites, the batching has regressed.

    ⛔⛔ **The response is per site and is never a bare success.** The platform answers per package and a
    batch can come back partially acknowledged, so results arrive in three disjoint lists that add up to
    `requested`:
    `succeeded` (the vendor confirmed it), `failed` (the vendor was asked and did not confirm, or the
    batch errored) and `skipped` (we could not ask at all — the site is not on a vendor hosting package,
    or it has no recorded package id). A client that renders only `succeeded` will tell a customer about
    42 sites when they selected 50.

    ⚠️ Only site ids are accepted, never vendor package ids: a package id is an integer anyone could
    type and the upstream platform would act on it regardless of which customer it belongs to. Ids are
    resolved inside the caller's own organisation.

    ⛔ Two of the platform's bulk operations are deliberately **not** offered. Country-blocking appends a
    line to the site's `.htaccess` on every call and never removes it, so it is not safe behind a retry
    — set it per site instead. Bulk deletion would bypass the quarantine, audit and undo that the normal
    delete flow provides. Asking for either answers `422` naming the reason and the alternative.

    Requires `sites.view` and `sites.restart`.

    Args:
        body (BulkVendorOperationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkVendorOperationResult | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkVendorOperationRequest,
) -> Response[BulkVendorOperationResult | Error]:
    """Deprecated: one hosting-platform operation across many sites (use createBulkJob).

     ⛔ **Deprecated since 2026-12-08; stops answering on 2027-03-11.** Use `previewBulkJob` then
    `createBulkJob` (`POST /v1/bulk-jobs`): `cdn_purge`, `malware_scan` and `clear_ip_blocks` are
    durable job operations with a per-site preview, a typed confirmation where one is needed and a per-
    site report. This endpoint runs inside the request, with no preview and no job record. Every
    response carries `Deprecation`, `Sunset` and a `Link` to the changelog.

    Purge caches, fetch malware-scan results, regenerate sitemaps or set IP blocks for a whole selection
    of sites in **one call to the underlying hosting platform**, instead of one call per site.

    ⛔ **This is a rate-limit control, not a convenience.** The upstream platform limits by source IP —
    the one thing an API key cannot smooth — so 400 sites purged one at a time is 400 requests through a
    shared outbound pool that every other integration also uses. Here it is 8. `vendor_calls` in the
    response is that number, returned so a client can see the guarantee holding; if it ever equals the
    number of sites, the batching has regressed.

    ⛔⛔ **The response is per site and is never a bare success.** The platform answers per package and a
    batch can come back partially acknowledged, so results arrive in three disjoint lists that add up to
    `requested`:
    `succeeded` (the vendor confirmed it), `failed` (the vendor was asked and did not confirm, or the
    batch errored) and `skipped` (we could not ask at all — the site is not on a vendor hosting package,
    or it has no recorded package id). A client that renders only `succeeded` will tell a customer about
    42 sites when they selected 50.

    ⚠️ Only site ids are accepted, never vendor package ids: a package id is an integer anyone could
    type and the upstream platform would act on it regardless of which customer it belongs to. Ids are
    resolved inside the caller's own organisation.

    ⛔ Two of the platform's bulk operations are deliberately **not** offered. Country-blocking appends a
    line to the site's `.htaccess` on every call and never removes it, so it is not safe behind a retry
    — set it per site instead. Bulk deletion would bypass the quarantine, audit and undo that the normal
    delete flow provides. Asking for either answers `422` naming the reason and the alternative.

    Requires `sites.view` and `sites.restart`.

    Args:
        body (BulkVendorOperationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkVendorOperationResult | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkVendorOperationRequest,
) -> BulkVendorOperationResult | Error | None:
    """Deprecated: one hosting-platform operation across many sites (use createBulkJob).

     ⛔ **Deprecated since 2026-12-08; stops answering on 2027-03-11.** Use `previewBulkJob` then
    `createBulkJob` (`POST /v1/bulk-jobs`): `cdn_purge`, `malware_scan` and `clear_ip_blocks` are
    durable job operations with a per-site preview, a typed confirmation where one is needed and a per-
    site report. This endpoint runs inside the request, with no preview and no job record. Every
    response carries `Deprecation`, `Sunset` and a `Link` to the changelog.

    Purge caches, fetch malware-scan results, regenerate sitemaps or set IP blocks for a whole selection
    of sites in **one call to the underlying hosting platform**, instead of one call per site.

    ⛔ **This is a rate-limit control, not a convenience.** The upstream platform limits by source IP —
    the one thing an API key cannot smooth — so 400 sites purged one at a time is 400 requests through a
    shared outbound pool that every other integration also uses. Here it is 8. `vendor_calls` in the
    response is that number, returned so a client can see the guarantee holding; if it ever equals the
    number of sites, the batching has regressed.

    ⛔⛔ **The response is per site and is never a bare success.** The platform answers per package and a
    batch can come back partially acknowledged, so results arrive in three disjoint lists that add up to
    `requested`:
    `succeeded` (the vendor confirmed it), `failed` (the vendor was asked and did not confirm, or the
    batch errored) and `skipped` (we could not ask at all — the site is not on a vendor hosting package,
    or it has no recorded package id). A client that renders only `succeeded` will tell a customer about
    42 sites when they selected 50.

    ⚠️ Only site ids are accepted, never vendor package ids: a package id is an integer anyone could
    type and the upstream platform would act on it regardless of which customer it belongs to. Ids are
    resolved inside the caller's own organisation.

    ⛔ Two of the platform's bulk operations are deliberately **not** offered. Country-blocking appends a
    line to the site's `.htaccess` on every call and never removes it, so it is not safe behind a retry
    — set it per site instead. Bulk deletion would bypass the quarantine, audit and undo that the normal
    delete flow provides. Asking for either answers `422` naming the reason and the alternative.

    Requires `sites.view` and `sites.restart`.

    Args:
        body (BulkVendorOperationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkVendorOperationResult | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
