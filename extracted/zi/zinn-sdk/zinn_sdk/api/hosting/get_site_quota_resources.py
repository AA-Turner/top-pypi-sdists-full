from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_quota_resources import SiteQuotaResources
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/quota/resources".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteQuotaResources | None:
    if response.status_code == 200:
        response_200 = SiteQuotaResources.from_dict(response.json())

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
) -> Response[Error | SiteQuotaResources]:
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
) -> Response[Error | SiteQuotaResources]:
    """What this site is allowed per resource, what it is using, and what more costs.

     The **lifecycle** view, where `GET /v1/sites/{siteId}/quota` is the live read of what the box is
    enforcing right now. Owner ruling 2026-08-16: a plan grants **site slots**; disk, inodes, bandwidth
    and database size (W43-78) are **per-site** resources with an admin-set default and a paid per-site
    upgrade.

    Each entry decomposes the allowance into `base` (the site's own copied default), `granted` (live
    grants — staff gestures and purchased upgrades) and `total`, because a card showing only the total
    cannot explain why the number changed when a grant expired. `reverts_at` is when the ceiling next
    **drops** because a temporary grant ends, so a customer learns before it happens rather than after.

    `measured_at` is surfaced deliberately: a bar drawn from a two-day-old reading looks identical to
    one drawn from a fresh reading, and `null` means nothing has ever measured this site. `price_minor`
    is `null` when no price is published in the caller's currency, and the client must then offer **no
    upgrade control** rather than one that cannot complete.

    Only resources this site's driver can actually enforce are listed. On a managed shared package the
    disk ceiling belongs to the package *type* and an inode limit does not exist at any level, so the
    list is empty there — the control is absent rather than inert. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResources]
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
) -> Error | SiteQuotaResources | None:
    """What this site is allowed per resource, what it is using, and what more costs.

     The **lifecycle** view, where `GET /v1/sites/{siteId}/quota` is the live read of what the box is
    enforcing right now. Owner ruling 2026-08-16: a plan grants **site slots**; disk, inodes, bandwidth
    and database size (W43-78) are **per-site** resources with an admin-set default and a paid per-site
    upgrade.

    Each entry decomposes the allowance into `base` (the site's own copied default), `granted` (live
    grants — staff gestures and purchased upgrades) and `total`, because a card showing only the total
    cannot explain why the number changed when a grant expired. `reverts_at` is when the ceiling next
    **drops** because a temporary grant ends, so a customer learns before it happens rather than after.

    `measured_at` is surfaced deliberately: a bar drawn from a two-day-old reading looks identical to
    one drawn from a fresh reading, and `null` means nothing has ever measured this site. `price_minor`
    is `null` when no price is published in the caller's currency, and the client must then offer **no
    upgrade control** rather than one that cannot complete.

    Only resources this site's driver can actually enforce are listed. On a managed shared package the
    disk ceiling belongs to the package *type* and an inode limit does not exist at any level, so the
    list is empty there — the control is absent rather than inert. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResources
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteQuotaResources]:
    """What this site is allowed per resource, what it is using, and what more costs.

     The **lifecycle** view, where `GET /v1/sites/{siteId}/quota` is the live read of what the box is
    enforcing right now. Owner ruling 2026-08-16: a plan grants **site slots**; disk, inodes, bandwidth
    and database size (W43-78) are **per-site** resources with an admin-set default and a paid per-site
    upgrade.

    Each entry decomposes the allowance into `base` (the site's own copied default), `granted` (live
    grants — staff gestures and purchased upgrades) and `total`, because a card showing only the total
    cannot explain why the number changed when a grant expired. `reverts_at` is when the ceiling next
    **drops** because a temporary grant ends, so a customer learns before it happens rather than after.

    `measured_at` is surfaced deliberately: a bar drawn from a two-day-old reading looks identical to
    one drawn from a fresh reading, and `null` means nothing has ever measured this site. `price_minor`
    is `null` when no price is published in the caller's currency, and the client must then offer **no
    upgrade control** rather than one that cannot complete.

    Only resources this site's driver can actually enforce are listed. On a managed shared package the
    disk ceiling belongs to the package *type* and an inode limit does not exist at any level, so the
    list is empty there — the control is absent rather than inert. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteQuotaResources]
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
) -> Error | SiteQuotaResources | None:
    """What this site is allowed per resource, what it is using, and what more costs.

     The **lifecycle** view, where `GET /v1/sites/{siteId}/quota` is the live read of what the box is
    enforcing right now. Owner ruling 2026-08-16: a plan grants **site slots**; disk, inodes, bandwidth
    and database size (W43-78) are **per-site** resources with an admin-set default and a paid per-site
    upgrade.

    Each entry decomposes the allowance into `base` (the site's own copied default), `granted` (live
    grants — staff gestures and purchased upgrades) and `total`, because a card showing only the total
    cannot explain why the number changed when a grant expired. `reverts_at` is when the ceiling next
    **drops** because a temporary grant ends, so a customer learns before it happens rather than after.

    `measured_at` is surfaced deliberately: a bar drawn from a two-day-old reading looks identical to
    one drawn from a fresh reading, and `null` means nothing has ever measured this site. `price_minor`
    is `null` when no price is published in the caller's currency, and the client must then offer **no
    upgrade control** rather than one that cannot complete.

    Only resources this site's driver can actually enforce are listed. On a managed shared package the
    disk ceiling belongs to the package *type* and an inode limit does not exist at any level, so the
    list is empty there — the control is absent rather than inert. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteQuotaResources
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
