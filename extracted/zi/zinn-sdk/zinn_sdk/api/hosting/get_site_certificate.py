from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_certificate_status import SiteCertificateStatus
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/certificate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCertificateStatus | None:
    if response.status_code == 200:
        response_200 = SiteCertificateStatus.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCertificateStatus]:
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
) -> Response[Error | SiteCertificateStatus]:
    """The TLS certificate serving this site.

     Whether this site is served over HTTPS **on its own name**, and if not, why not.

    Sites on our own fleet are served a per-vhost certificate the platform obtains itself by ACME (owner
    ruling 2026-09-07, `docs/537`), because not every site sits behind a CDN and a site with DNS pointed
    straight at our fleet needs a publicly-trusted certificate of its own.

    ⛔ `state` is never simply "no". `issued` / `pending` / `failed` with a reason are three different
    facts, and the failure directions are asymmetric: behind Cloudflare Full (strict) an uncovered host
    answers HTTP 526 — a hard outage — while behind plain Full it is a silent downgrade. A payload that
    could only say "no" would leave a customer looking at a broken site with no explanation.

    ⛔ `covered` and `serving` are DIFFERENT and both are returned. `covered` means a CA signed it;
    `serving` means the box actually presents it. A certificate that exists and is not installed serves
    nobody, and a screen built from `covered` alone would report a healthy site to a customer whose
    visitors see a name-mismatch warning.

    `scope` is `shared` when the site is covered by one platform certificate for a registrable domain we
    own — the ordinary case for a preview hostname, where a single wildcard covers every site on that
    domain rather than one certificate each.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCertificateStatus]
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
) -> Error | SiteCertificateStatus | None:
    """The TLS certificate serving this site.

     Whether this site is served over HTTPS **on its own name**, and if not, why not.

    Sites on our own fleet are served a per-vhost certificate the platform obtains itself by ACME (owner
    ruling 2026-09-07, `docs/537`), because not every site sits behind a CDN and a site with DNS pointed
    straight at our fleet needs a publicly-trusted certificate of its own.

    ⛔ `state` is never simply "no". `issued` / `pending` / `failed` with a reason are three different
    facts, and the failure directions are asymmetric: behind Cloudflare Full (strict) an uncovered host
    answers HTTP 526 — a hard outage — while behind plain Full it is a silent downgrade. A payload that
    could only say "no" would leave a customer looking at a broken site with no explanation.

    ⛔ `covered` and `serving` are DIFFERENT and both are returned. `covered` means a CA signed it;
    `serving` means the box actually presents it. A certificate that exists and is not installed serves
    nobody, and a screen built from `covered` alone would report a healthy site to a customer whose
    visitors see a name-mismatch warning.

    `scope` is `shared` when the site is covered by one platform certificate for a registrable domain we
    own — the ordinary case for a preview hostname, where a single wildcard covers every site on that
    domain rather than one certificate each.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCertificateStatus
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCertificateStatus]:
    """The TLS certificate serving this site.

     Whether this site is served over HTTPS **on its own name**, and if not, why not.

    Sites on our own fleet are served a per-vhost certificate the platform obtains itself by ACME (owner
    ruling 2026-09-07, `docs/537`), because not every site sits behind a CDN and a site with DNS pointed
    straight at our fleet needs a publicly-trusted certificate of its own.

    ⛔ `state` is never simply "no". `issued` / `pending` / `failed` with a reason are three different
    facts, and the failure directions are asymmetric: behind Cloudflare Full (strict) an uncovered host
    answers HTTP 526 — a hard outage — while behind plain Full it is a silent downgrade. A payload that
    could only say "no" would leave a customer looking at a broken site with no explanation.

    ⛔ `covered` and `serving` are DIFFERENT and both are returned. `covered` means a CA signed it;
    `serving` means the box actually presents it. A certificate that exists and is not installed serves
    nobody, and a screen built from `covered` alone would report a healthy site to a customer whose
    visitors see a name-mismatch warning.

    `scope` is `shared` when the site is covered by one platform certificate for a registrable domain we
    own — the ordinary case for a preview hostname, where a single wildcard covers every site on that
    domain rather than one certificate each.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCertificateStatus]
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
) -> Error | SiteCertificateStatus | None:
    """The TLS certificate serving this site.

     Whether this site is served over HTTPS **on its own name**, and if not, why not.

    Sites on our own fleet are served a per-vhost certificate the platform obtains itself by ACME (owner
    ruling 2026-09-07, `docs/537`), because not every site sits behind a CDN and a site with DNS pointed
    straight at our fleet needs a publicly-trusted certificate of its own.

    ⛔ `state` is never simply "no". `issued` / `pending` / `failed` with a reason are three different
    facts, and the failure directions are asymmetric: behind Cloudflare Full (strict) an uncovered host
    answers HTTP 526 — a hard outage — while behind plain Full it is a silent downgrade. A payload that
    could only say "no" would leave a customer looking at a broken site with no explanation.

    ⛔ `covered` and `serving` are DIFFERENT and both are returned. `covered` means a CA signed it;
    `serving` means the box actually presents it. A certificate that exists and is not installed serves
    nobody, and a screen built from `covered` alone would report a healthy site to a customer whose
    visitors see a name-mismatch warning.

    `scope` is `shared` when the site is covered by one platform certificate for a registrable domain we
    own — the ordinary case for a preview hostname, where a single wildcard covers every site on that
    domain rather than one certificate each.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCertificateStatus
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
