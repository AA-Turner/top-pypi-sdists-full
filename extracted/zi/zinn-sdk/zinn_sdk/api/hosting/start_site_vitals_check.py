from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.vitals_check import VitalsCheck
from ...models.vitals_check_request import VitalsCheckRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: VitalsCheckRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/vitals/checks".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | VitalsCheck | None:
    if response.status_code == 202:
        response_202 = VitalsCheck.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | VitalsCheck]:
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
    body: VitalsCheckRequest,
) -> Response[Error | VitalsCheck]:
    """Measure one page of this site on demand.

     `getSiteVitals` measures the **homepage** on a schedule, which makes the product descriptive. This
    makes it diagnostic: *"the homepage is fine, it is `/shop/category/boots` that is slow"*. Gated on
    `sites.view` — asking how fast your own page is changes nothing about it.

    **Returns `202`, never the measurement.** A Lighthouse run takes 10-30 seconds; holding the request
    open is the uncached hot-path work CLAUDE.md 2.16 forbids and it times out behind Cloudflare. Poll
    `getSiteVitalsCheck` with the returned `id` until `status` is `done` or `failed`.

    **A URL outside this site is a `404`, not a `403`.** A 403 would confirm that some other
    organisation owns that hostname, turning this endpoint into an ownership oracle over the estate. The
    submitted address may be a path (`/shop/boots`), a bare hostname, or an absolute URL; it is
    normalised — lowercased, port and trailing dot stripped, leading `www.` folded — before being
    compared against the site's `primary_domain` and its aliases. The URL that comes back is rebuilt on
    whichever of the site's own hostnames matched, **not** on the folded form and not on what was typed:
    a site that lives on `www.` is measured on `www.`, because the apex may 301 or not resolve at all.
    Clients should display the returned `url`.

    **A recent identical check is returned instead of starting a new one.** Within the cache window the
    stored measurement comes back with `cached: true` and `status` already `done`, and it costs no
    quota. Clients should render `measured_at` rather than implying the page was just re-measured.

    **A check of the same URL that is still running is returned too** — same `202`, `cached: false`,
    `status` `queued` or `running`. A double-click is therefore one measurement and one quota unit, not
    two. Clients get an `id` to poll either way, so no branch on this is needed; it is documented
    because the `id` may be one the caller has already seen.

    **A check that has not finished within the staleness window is reported `failed`** with `error_code:
    timed_out`, by the read path rather than by a writer. Nothing writes a terminal status when a
    workflow is cancelled or its task queue has no worker, so a client that waits for one would poll a
    `running` check for ever.

    **`429` when the organisation's daily allowance is spent**, with `Retry-After` and a body naming the
    limit. The allowance exists because one customer in a refresh loop would otherwise burn the whole
    estate's shared PageSpeed quota and take a free feature down for everyone. Cached results never
    count against it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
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
    body: VitalsCheckRequest,
) -> Error | VitalsCheck | None:
    """Measure one page of this site on demand.

     `getSiteVitals` measures the **homepage** on a schedule, which makes the product descriptive. This
    makes it diagnostic: *"the homepage is fine, it is `/shop/category/boots` that is slow"*. Gated on
    `sites.view` — asking how fast your own page is changes nothing about it.

    **Returns `202`, never the measurement.** A Lighthouse run takes 10-30 seconds; holding the request
    open is the uncached hot-path work CLAUDE.md 2.16 forbids and it times out behind Cloudflare. Poll
    `getSiteVitalsCheck` with the returned `id` until `status` is `done` or `failed`.

    **A URL outside this site is a `404`, not a `403`.** A 403 would confirm that some other
    organisation owns that hostname, turning this endpoint into an ownership oracle over the estate. The
    submitted address may be a path (`/shop/boots`), a bare hostname, or an absolute URL; it is
    normalised — lowercased, port and trailing dot stripped, leading `www.` folded — before being
    compared against the site's `primary_domain` and its aliases. The URL that comes back is rebuilt on
    whichever of the site's own hostnames matched, **not** on the folded form and not on what was typed:
    a site that lives on `www.` is measured on `www.`, because the apex may 301 or not resolve at all.
    Clients should display the returned `url`.

    **A recent identical check is returned instead of starting a new one.** Within the cache window the
    stored measurement comes back with `cached: true` and `status` already `done`, and it costs no
    quota. Clients should render `measured_at` rather than implying the page was just re-measured.

    **A check of the same URL that is still running is returned too** — same `202`, `cached: false`,
    `status` `queued` or `running`. A double-click is therefore one measurement and one quota unit, not
    two. Clients get an `id` to poll either way, so no branch on this is needed; it is documented
    because the `id` may be one the caller has already seen.

    **A check that has not finished within the staleness window is reported `failed`** with `error_code:
    timed_out`, by the read path rather than by a writer. Nothing writes a terminal status when a
    workflow is cancelled or its task queue has no worker, so a client that waits for one would poll a
    `running` check for ever.

    **`429` when the organisation's daily allowance is spent**, with `Retry-After` and a body naming the
    limit. The allowance exists because one customer in a refresh loop would otherwise burn the whole
    estate's shared PageSpeed quota and take a free feature down for everyone. Cached results never
    count against it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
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
    body: VitalsCheckRequest,
) -> Response[Error | VitalsCheck]:
    """Measure one page of this site on demand.

     `getSiteVitals` measures the **homepage** on a schedule, which makes the product descriptive. This
    makes it diagnostic: *"the homepage is fine, it is `/shop/category/boots` that is slow"*. Gated on
    `sites.view` — asking how fast your own page is changes nothing about it.

    **Returns `202`, never the measurement.** A Lighthouse run takes 10-30 seconds; holding the request
    open is the uncached hot-path work CLAUDE.md 2.16 forbids and it times out behind Cloudflare. Poll
    `getSiteVitalsCheck` with the returned `id` until `status` is `done` or `failed`.

    **A URL outside this site is a `404`, not a `403`.** A 403 would confirm that some other
    organisation owns that hostname, turning this endpoint into an ownership oracle over the estate. The
    submitted address may be a path (`/shop/boots`), a bare hostname, or an absolute URL; it is
    normalised — lowercased, port and trailing dot stripped, leading `www.` folded — before being
    compared against the site's `primary_domain` and its aliases. The URL that comes back is rebuilt on
    whichever of the site's own hostnames matched, **not** on the folded form and not on what was typed:
    a site that lives on `www.` is measured on `www.`, because the apex may 301 or not resolve at all.
    Clients should display the returned `url`.

    **A recent identical check is returned instead of starting a new one.** Within the cache window the
    stored measurement comes back with `cached: true` and `status` already `done`, and it costs no
    quota. Clients should render `measured_at` rather than implying the page was just re-measured.

    **A check of the same URL that is still running is returned too** — same `202`, `cached: false`,
    `status` `queued` or `running`. A double-click is therefore one measurement and one quota unit, not
    two. Clients get an `id` to poll either way, so no branch on this is needed; it is documented
    because the `id` may be one the caller has already seen.

    **A check that has not finished within the staleness window is reported `failed`** with `error_code:
    timed_out`, by the read path rather than by a writer. Nothing writes a terminal status when a
    workflow is cancelled or its task queue has no worker, so a client that waits for one would poll a
    `running` check for ever.

    **`429` when the organisation's daily allowance is spent**, with `Retry-After` and a body naming the
    limit. The allowance exists because one customer in a refresh loop would otherwise burn the whole
    estate's shared PageSpeed quota and take a free feature down for everyone. Cached results never
    count against it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | VitalsCheck]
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
    body: VitalsCheckRequest,
) -> Error | VitalsCheck | None:
    """Measure one page of this site on demand.

     `getSiteVitals` measures the **homepage** on a schedule, which makes the product descriptive. This
    makes it diagnostic: *"the homepage is fine, it is `/shop/category/boots` that is slow"*. Gated on
    `sites.view` — asking how fast your own page is changes nothing about it.

    **Returns `202`, never the measurement.** A Lighthouse run takes 10-30 seconds; holding the request
    open is the uncached hot-path work CLAUDE.md 2.16 forbids and it times out behind Cloudflare. Poll
    `getSiteVitalsCheck` with the returned `id` until `status` is `done` or `failed`.

    **A URL outside this site is a `404`, not a `403`.** A 403 would confirm that some other
    organisation owns that hostname, turning this endpoint into an ownership oracle over the estate. The
    submitted address may be a path (`/shop/boots`), a bare hostname, or an absolute URL; it is
    normalised — lowercased, port and trailing dot stripped, leading `www.` folded — before being
    compared against the site's `primary_domain` and its aliases. The URL that comes back is rebuilt on
    whichever of the site's own hostnames matched, **not** on the folded form and not on what was typed:
    a site that lives on `www.` is measured on `www.`, because the apex may 301 or not resolve at all.
    Clients should display the returned `url`.

    **A recent identical check is returned instead of starting a new one.** Within the cache window the
    stored measurement comes back with `cached: true` and `status` already `done`, and it costs no
    quota. Clients should render `measured_at` rather than implying the page was just re-measured.

    **A check of the same URL that is still running is returned too** — same `202`, `cached: false`,
    `status` `queued` or `running`. A double-click is therefore one measurement and one quota unit, not
    two. Clients get an `id` to poll either way, so no branch on this is needed; it is documented
    because the `id` may be one the caller has already seen.

    **A check that has not finished within the staleness window is reported `failed`** with `error_code:
    timed_out`, by the read path rather than by a writer. Nothing writes a terminal status when a
    workflow is cancelled or its task queue has no worker, so a client that waits for one would poll a
    `running` check for ever.

    **`429` when the organisation's daily allowance is spent**, with `Retry-After` and a body naming the
    limit. The allowance exists because one customer in a refresh loop would otherwise burn the whole
    estate's shared PageSpeed quota and take a free feature down for everyone. Cached results never
    count against it.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (VitalsCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | VitalsCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
