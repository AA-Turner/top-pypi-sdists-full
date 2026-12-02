from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_swap import CdnSwap
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/cdn/rotate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnSwap | Error | None:
    if response.status_code == 202:
        response_202 = CdnSwap.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnSwap | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[CdnSwap | Error]:
    """Move a site to a different CDN pool account (footprint rotation)

     Rotates a site onto a **different** account in the platform CDN pool — the "footprint-aware
    rotation" half of the Footprint-Free product (`CLAUDE.md` §2.14), which had no endpoint until W29-J.

    ⚖️ **Owner ruling 2026-08-26: rotation is STAFF-ONLY.** A customer sees which account their site is
    on and cannot move it. That is a permission boundary, enforced here by `provider_accounts.manage` —
    not by the dashboard omitting a button, which is the version of this rule that a UI review passes
    and an API call walks straight through.

    ⛔⛔ It is a durable CDN move (`startSiteCdnSwap`'s workflow), answered `202` with the move to poll.
    Rotation used to migrate inside the request and delete the source zone in the same call — but the
    pool is Cloudflare accounts, which assign nameservers per ACCOUNT, so the delegation still pointed
    at the zone being deleted and the site went dark (D23680, D24553). The source zone now goes only
    once the new nameservers are observed answering, and a destination that cannot be reached leaves the
    site working exactly where it is, with the placement back on the account actually serving it.
    Releasing a placement and letting the next resolution pick again is still not a rotation (D366).

    The destination is the least-used other account in the pool that serves this site — never an account
    of the customer's own.

    ⛔ Refuses a site on the customer's **own** account: there is nothing to rotate between. Rotation is
    about our pool's footprint, not about their account.

    ⛔ The origin address is read from the site's worker placement and is **never** accepted from the
    request body — a caller-supplied origin is a way to point our edge at somebody else's server.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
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
    client: AuthenticatedClient,
) -> CdnSwap | Error | None:
    """Move a site to a different CDN pool account (footprint rotation)

     Rotates a site onto a **different** account in the platform CDN pool — the "footprint-aware
    rotation" half of the Footprint-Free product (`CLAUDE.md` §2.14), which had no endpoint until W29-J.

    ⚖️ **Owner ruling 2026-08-26: rotation is STAFF-ONLY.** A customer sees which account their site is
    on and cannot move it. That is a permission boundary, enforced here by `provider_accounts.manage` —
    not by the dashboard omitting a button, which is the version of this rule that a UI review passes
    and an API call walks straight through.

    ⛔⛔ It is a durable CDN move (`startSiteCdnSwap`'s workflow), answered `202` with the move to poll.
    Rotation used to migrate inside the request and delete the source zone in the same call — but the
    pool is Cloudflare accounts, which assign nameservers per ACCOUNT, so the delegation still pointed
    at the zone being deleted and the site went dark (D23680, D24553). The source zone now goes only
    once the new nameservers are observed answering, and a destination that cannot be reached leaves the
    site working exactly where it is, with the placement back on the account actually serving it.
    Releasing a placement and letting the next resolution pick again is still not a rotation (D366).

    The destination is the least-used other account in the pool that serves this site — never an account
    of the customer's own.

    ⛔ Refuses a site on the customer's **own** account: there is nothing to rotate between. Rotation is
    about our pool's footprint, not about their account.

    ⛔ The origin address is read from the site's worker placement and is **never** accepted from the
    request body — a caller-supplied origin is a way to point our edge at somebody else's server.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[CdnSwap | Error]:
    """Move a site to a different CDN pool account (footprint rotation)

     Rotates a site onto a **different** account in the platform CDN pool — the "footprint-aware
    rotation" half of the Footprint-Free product (`CLAUDE.md` §2.14), which had no endpoint until W29-J.

    ⚖️ **Owner ruling 2026-08-26: rotation is STAFF-ONLY.** A customer sees which account their site is
    on and cannot move it. That is a permission boundary, enforced here by `provider_accounts.manage` —
    not by the dashboard omitting a button, which is the version of this rule that a UI review passes
    and an API call walks straight through.

    ⛔⛔ It is a durable CDN move (`startSiteCdnSwap`'s workflow), answered `202` with the move to poll.
    Rotation used to migrate inside the request and delete the source zone in the same call — but the
    pool is Cloudflare accounts, which assign nameservers per ACCOUNT, so the delegation still pointed
    at the zone being deleted and the site went dark (D23680, D24553). The source zone now goes only
    once the new nameservers are observed answering, and a destination that cannot be reached leaves the
    site working exactly where it is, with the placement back on the account actually serving it.
    Releasing a placement and letting the next resolution pick again is still not a rotation (D366).

    The destination is the least-used other account in the pool that serves this site — never an account
    of the customer's own.

    ⛔ Refuses a site on the customer's **own** account: there is nothing to rotate between. Rotation is
    about our pool's footprint, not about their account.

    ⛔ The origin address is read from the site's worker placement and is **never** accepted from the
    request body — a caller-supplied origin is a way to point our edge at somebody else's server.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient,
) -> CdnSwap | Error | None:
    """Move a site to a different CDN pool account (footprint rotation)

     Rotates a site onto a **different** account in the platform CDN pool — the "footprint-aware
    rotation" half of the Footprint-Free product (`CLAUDE.md` §2.14), which had no endpoint until W29-J.

    ⚖️ **Owner ruling 2026-08-26: rotation is STAFF-ONLY.** A customer sees which account their site is
    on and cannot move it. That is a permission boundary, enforced here by `provider_accounts.manage` —
    not by the dashboard omitting a button, which is the version of this rule that a UI review passes
    and an API call walks straight through.

    ⛔⛔ It is a durable CDN move (`startSiteCdnSwap`'s workflow), answered `202` with the move to poll.
    Rotation used to migrate inside the request and delete the source zone in the same call — but the
    pool is Cloudflare accounts, which assign nameservers per ACCOUNT, so the delegation still pointed
    at the zone being deleted and the site went dark (D23680, D24553). The source zone now goes only
    once the new nameservers are observed answering, and a destination that cannot be reached leaves the
    site working exactly where it is, with the placement back on the account actually serving it.
    Releasing a placement and letting the next resolution pick again is still not a rotation (D366).

    The destination is the least-used other account in the pool that serves this site — never an account
    of the customer's own.

    ⛔ Refuses a site on the customer's **own** account: there is nothing to rotate between. Rotation is
    about our pool's footprint, not about their account.

    ⛔ The origin address is read from the site's worker placement and is **never** accepted from the
    request body — a caller-supplied origin is a way to point our edge at somebody else's server.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
