from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_preview import SitePreview
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/preview-urls".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePreview | None:
    if response.status_code == 200:
        response_200 = SitePreview.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SitePreview]:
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
) -> Response[Error | SitePreview]:
    """Get the URLs at which a site can be viewed before its DNS resolves.

     How a customer sees their site **before** they point their domain at us — the "temporary URL" the
    product has advertised on both lines since the first feature matrix (docs/37) and the import flow
    tells them to use ("Check it over, then point your domain at us"). Requires `sites.view`.

    Every hostname is **read from the hosting platform, never derived**: they are not uniformly
    `<label>.<preview-domain>` and a formula produces confidently wrong links (one live package answers
    with a datacentre label in the middle of the hostname).

    `vendor_branded` marks a URL whose hostname is not under our configured preview domain — a docs/62
    §3.7 breach. Such a URL is reported so staff can see it, and **must not be offered to a customer**
    by any client.

    A site with no preview URL returns `200` with an empty `urls` and a machine-readable
    `unavailable_reason` — that is an answer, not an error. ⛔ A fleet site is deliberately **not** a
    `404` here, unlike the `/hosting/*` reads: a vendor package is a property of the vendor, so a site
    without one has no such resource, but a preview URL is a property of the site and the reason it has
    none is something the customer is owed.

    Since W41-L a site on **our own fleet** has a real preview address of its own, minted under our
    preview domain and served over HTTPS, so `unsupported_driver` no longer describes the fleet. The
    reasons now mean: `not_needed` — the site is already reachable at its own address, which is the
    answer once the customer's domain points at us (⚖️ owner, 2026-09-08: *"no one needs a preview url
    for something that is already pointing to us"*); `none_issued` — the address is decided but not yet
    published, or a resold package's temporary URL is switched off; `unsupported_driver` — the site runs
    somewhere this platform cannot mint one, such as an edge host.

    ⭐ A platform preview address is a **converged state, not an issuance**: it is withdrawn a fortnight
    after the customer's own domain starts reaching us, and it comes **back** on its own if their DNS
    later moves away again. `platform` and `retires_at` on each URL are what a client needs to say which
    of those is true.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePreview]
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
) -> Error | SitePreview | None:
    """Get the URLs at which a site can be viewed before its DNS resolves.

     How a customer sees their site **before** they point their domain at us — the "temporary URL" the
    product has advertised on both lines since the first feature matrix (docs/37) and the import flow
    tells them to use ("Check it over, then point your domain at us"). Requires `sites.view`.

    Every hostname is **read from the hosting platform, never derived**: they are not uniformly
    `<label>.<preview-domain>` and a formula produces confidently wrong links (one live package answers
    with a datacentre label in the middle of the hostname).

    `vendor_branded` marks a URL whose hostname is not under our configured preview domain — a docs/62
    §3.7 breach. Such a URL is reported so staff can see it, and **must not be offered to a customer**
    by any client.

    A site with no preview URL returns `200` with an empty `urls` and a machine-readable
    `unavailable_reason` — that is an answer, not an error. ⛔ A fleet site is deliberately **not** a
    `404` here, unlike the `/hosting/*` reads: a vendor package is a property of the vendor, so a site
    without one has no such resource, but a preview URL is a property of the site and the reason it has
    none is something the customer is owed.

    Since W41-L a site on **our own fleet** has a real preview address of its own, minted under our
    preview domain and served over HTTPS, so `unsupported_driver` no longer describes the fleet. The
    reasons now mean: `not_needed` — the site is already reachable at its own address, which is the
    answer once the customer's domain points at us (⚖️ owner, 2026-09-08: *"no one needs a preview url
    for something that is already pointing to us"*); `none_issued` — the address is decided but not yet
    published, or a resold package's temporary URL is switched off; `unsupported_driver` — the site runs
    somewhere this platform cannot mint one, such as an edge host.

    ⭐ A platform preview address is a **converged state, not an issuance**: it is withdrawn a fortnight
    after the customer's own domain starts reaching us, and it comes **back** on its own if their DNS
    later moves away again. `platform` and `retires_at` on each URL are what a client needs to say which
    of those is true.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePreview
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SitePreview]:
    """Get the URLs at which a site can be viewed before its DNS resolves.

     How a customer sees their site **before** they point their domain at us — the "temporary URL" the
    product has advertised on both lines since the first feature matrix (docs/37) and the import flow
    tells them to use ("Check it over, then point your domain at us"). Requires `sites.view`.

    Every hostname is **read from the hosting platform, never derived**: they are not uniformly
    `<label>.<preview-domain>` and a formula produces confidently wrong links (one live package answers
    with a datacentre label in the middle of the hostname).

    `vendor_branded` marks a URL whose hostname is not under our configured preview domain — a docs/62
    §3.7 breach. Such a URL is reported so staff can see it, and **must not be offered to a customer**
    by any client.

    A site with no preview URL returns `200` with an empty `urls` and a machine-readable
    `unavailable_reason` — that is an answer, not an error. ⛔ A fleet site is deliberately **not** a
    `404` here, unlike the `/hosting/*` reads: a vendor package is a property of the vendor, so a site
    without one has no such resource, but a preview URL is a property of the site and the reason it has
    none is something the customer is owed.

    Since W41-L a site on **our own fleet** has a real preview address of its own, minted under our
    preview domain and served over HTTPS, so `unsupported_driver` no longer describes the fleet. The
    reasons now mean: `not_needed` — the site is already reachable at its own address, which is the
    answer once the customer's domain points at us (⚖️ owner, 2026-09-08: *"no one needs a preview url
    for something that is already pointing to us"*); `none_issued` — the address is decided but not yet
    published, or a resold package's temporary URL is switched off; `unsupported_driver` — the site runs
    somewhere this platform cannot mint one, such as an edge host.

    ⭐ A platform preview address is a **converged state, not an issuance**: it is withdrawn a fortnight
    after the customer's own domain starts reaching us, and it comes **back** on its own if their DNS
    later moves away again. `platform` and `retires_at` on each URL are what a client needs to say which
    of those is true.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePreview]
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
) -> Error | SitePreview | None:
    """Get the URLs at which a site can be viewed before its DNS resolves.

     How a customer sees their site **before** they point their domain at us — the "temporary URL" the
    product has advertised on both lines since the first feature matrix (docs/37) and the import flow
    tells them to use ("Check it over, then point your domain at us"). Requires `sites.view`.

    Every hostname is **read from the hosting platform, never derived**: they are not uniformly
    `<label>.<preview-domain>` and a formula produces confidently wrong links (one live package answers
    with a datacentre label in the middle of the hostname).

    `vendor_branded` marks a URL whose hostname is not under our configured preview domain — a docs/62
    §3.7 breach. Such a URL is reported so staff can see it, and **must not be offered to a customer**
    by any client.

    A site with no preview URL returns `200` with an empty `urls` and a machine-readable
    `unavailable_reason` — that is an answer, not an error. ⛔ A fleet site is deliberately **not** a
    `404` here, unlike the `/hosting/*` reads: a vendor package is a property of the vendor, so a site
    without one has no such resource, but a preview URL is a property of the site and the reason it has
    none is something the customer is owed.

    Since W41-L a site on **our own fleet** has a real preview address of its own, minted under our
    preview domain and served over HTTPS, so `unsupported_driver` no longer describes the fleet. The
    reasons now mean: `not_needed` — the site is already reachable at its own address, which is the
    answer once the customer's domain points at us (⚖️ owner, 2026-09-08: *"no one needs a preview url
    for something that is already pointing to us"*); `none_issued` — the address is decided but not yet
    published, or a resold package's temporary URL is switched off; `unsupported_driver` — the site runs
    somewhere this platform cannot mint one, such as an edge host.

    ⭐ A platform preview address is a **converged state, not an issuance**: it is withdrawn a fortnight
    after the customer's own domain starts reaching us, and it comes **back** on its own if their DNS
    later moves away again. `platform` and `retires_at` on each URL are what a client needs to say which
    of those is true.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePreview
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
