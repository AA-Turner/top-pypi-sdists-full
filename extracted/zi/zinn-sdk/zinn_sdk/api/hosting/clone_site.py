from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_clone_accepted import SiteCloneAccepted
from ...models.site_clone_request import SiteCloneRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCloneRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/clone".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCloneAccepted | None:
    if response.status_code == 202:
        response_202 = SiteCloneAccepted.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteCloneAccepted]:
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
    body: SiteCloneRequest,
) -> Response[Error | SiteCloneAccepted]:
    """Copy this site onto a new domain, as a new site.

     P3-078: on a WordPress multisite network copying the site is refused with `422` and the refusal key
    `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    Creates a new site on the same plan, product line, stack and region as this one, takes a copy of
    this site's files and database, and restores that copy onto the new site once it has finished being
    built — then points the copy's stored web addresses (a WordPress database names its own URLs) at the
    new domain. This site is only read, never changed.

    ⭐ A clone is a **site blueprint** capture and a blueprint deploy in one call, so it is durable end
    to end and every guard those enforce applies here. The copy is kept as a blueprint named after both
    domains, and progress is read from `GET /v1/sites/{siteId}/clones`.

    The copy's backup does **not** spend the on-demand backup allowance: a clone is paid for with a site
    slot, which is checked exactly as `POST /v1/sites` checks it. A refusal from that check (no slot
    left, the domain taken) creates nothing.

    Refusals carry a machine code in `error.details[0].code`: `site_not_active`, `app_copy_unavailable`
    (a stack other than WordPress/WooCommerce, temporarily: its config would still name this site's
    database on the copy) and `clone_not_supported` (422), `backup_in_flight` (409).

    ⛔ *"As staging"* is a different product — a private copy on the SAME site that publishes back — and
    lives at `/v1/sites/{siteId}/wordpress/staging`.

    Requires **both** `sites.create` and `sites.blueprint.manage`: it spends a site slot and it reads
    this site's whole content into a copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCloneRequest): Send exactly one of `primary_domain` or `temporary_domain: true`
            (P2c-089). Both or neither is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCloneAccepted]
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
    body: SiteCloneRequest,
) -> Error | SiteCloneAccepted | None:
    """Copy this site onto a new domain, as a new site.

     P3-078: on a WordPress multisite network copying the site is refused with `422` and the refusal key
    `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    Creates a new site on the same plan, product line, stack and region as this one, takes a copy of
    this site's files and database, and restores that copy onto the new site once it has finished being
    built — then points the copy's stored web addresses (a WordPress database names its own URLs) at the
    new domain. This site is only read, never changed.

    ⭐ A clone is a **site blueprint** capture and a blueprint deploy in one call, so it is durable end
    to end and every guard those enforce applies here. The copy is kept as a blueprint named after both
    domains, and progress is read from `GET /v1/sites/{siteId}/clones`.

    The copy's backup does **not** spend the on-demand backup allowance: a clone is paid for with a site
    slot, which is checked exactly as `POST /v1/sites` checks it. A refusal from that check (no slot
    left, the domain taken) creates nothing.

    Refusals carry a machine code in `error.details[0].code`: `site_not_active`, `app_copy_unavailable`
    (a stack other than WordPress/WooCommerce, temporarily: its config would still name this site's
    database on the copy) and `clone_not_supported` (422), `backup_in_flight` (409).

    ⛔ *"As staging"* is a different product — a private copy on the SAME site that publishes back — and
    lives at `/v1/sites/{siteId}/wordpress/staging`.

    Requires **both** `sites.create` and `sites.blueprint.manage`: it spends a site slot and it reads
    this site's whole content into a copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCloneRequest): Send exactly one of `primary_domain` or `temporary_domain: true`
            (P2c-089). Both or neither is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCloneAccepted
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
    body: SiteCloneRequest,
) -> Response[Error | SiteCloneAccepted]:
    """Copy this site onto a new domain, as a new site.

     P3-078: on a WordPress multisite network copying the site is refused with `422` and the refusal key
    `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    Creates a new site on the same plan, product line, stack and region as this one, takes a copy of
    this site's files and database, and restores that copy onto the new site once it has finished being
    built — then points the copy's stored web addresses (a WordPress database names its own URLs) at the
    new domain. This site is only read, never changed.

    ⭐ A clone is a **site blueprint** capture and a blueprint deploy in one call, so it is durable end
    to end and every guard those enforce applies here. The copy is kept as a blueprint named after both
    domains, and progress is read from `GET /v1/sites/{siteId}/clones`.

    The copy's backup does **not** spend the on-demand backup allowance: a clone is paid for with a site
    slot, which is checked exactly as `POST /v1/sites` checks it. A refusal from that check (no slot
    left, the domain taken) creates nothing.

    Refusals carry a machine code in `error.details[0].code`: `site_not_active`, `app_copy_unavailable`
    (a stack other than WordPress/WooCommerce, temporarily: its config would still name this site's
    database on the copy) and `clone_not_supported` (422), `backup_in_flight` (409).

    ⛔ *"As staging"* is a different product — a private copy on the SAME site that publishes back — and
    lives at `/v1/sites/{siteId}/wordpress/staging`.

    Requires **both** `sites.create` and `sites.blueprint.manage`: it spends a site slot and it reads
    this site's whole content into a copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCloneRequest): Send exactly one of `primary_domain` or `temporary_domain: true`
            (P2c-089). Both or neither is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCloneAccepted]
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
    body: SiteCloneRequest,
) -> Error | SiteCloneAccepted | None:
    """Copy this site onto a new domain, as a new site.

     P3-078: on a WordPress multisite network copying the site is refused with `422` and the refusal key
    `refusal.wordpress.multisiteUnsafe`, because it would leave the sub-sites pointing at the wrong
    address; nothing is changed.
    Creates a new site on the same plan, product line, stack and region as this one, takes a copy of
    this site's files and database, and restores that copy onto the new site once it has finished being
    built — then points the copy's stored web addresses (a WordPress database names its own URLs) at the
    new domain. This site is only read, never changed.

    ⭐ A clone is a **site blueprint** capture and a blueprint deploy in one call, so it is durable end
    to end and every guard those enforce applies here. The copy is kept as a blueprint named after both
    domains, and progress is read from `GET /v1/sites/{siteId}/clones`.

    The copy's backup does **not** spend the on-demand backup allowance: a clone is paid for with a site
    slot, which is checked exactly as `POST /v1/sites` checks it. A refusal from that check (no slot
    left, the domain taken) creates nothing.

    Refusals carry a machine code in `error.details[0].code`: `site_not_active`, `app_copy_unavailable`
    (a stack other than WordPress/WooCommerce, temporarily: its config would still name this site's
    database on the copy) and `clone_not_supported` (422), `backup_in_flight` (409).

    ⛔ *"As staging"* is a different product — a private copy on the SAME site that publishes back — and
    lives at `/v1/sites/{siteId}/wordpress/staging`.

    Requires **both** `sites.create` and `sites.blueprint.manage`: it spends a site slot and it reads
    this site's whole content into a copy.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCloneRequest): Send exactly one of `primary_domain` or `temporary_domain: true`
            (P2c-089). Both or neither is a 422.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCloneAccepted
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
