from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_transfer import CreateSiteTransfer
from ...models.error import Error
from ...models.site_transfer import SiteTransfer
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CreateSiteTransfer,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/transfer".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteTransfer | None:
    if response.status_code == 201:
        response_201 = SiteTransfer.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteTransfer]:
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
    body: CreateSiteTransfer,
) -> Response[Error | SiteTransfer]:
    """Offer this site to another organization.

     Creates a transfer offer the receiving organization must accept. **Nothing moves until they do** —
    consent is two-sided in both directions, push and pull alike (owner ruling 2026-08-14).

    **What the receiver inherits.** The remaining paid term travels with the site: the subscription
    moves as-is, same period end, same locked price, same currency, so the receiver has the paid period
    free and is billed normally at renewal. No money moves, no credit note, no VAT event. Renewal is in
    the **subscription's** currency, not the receiver's.

    **`include_domain`** decides whether the domain registration, its DNS zone and records, and its mail
    travel too. Default `true`. With `false` the site moves alone and the receiver points a domain of
    their own at it — the sender keeps a renewable asset, and the receiver's site is not hostage to DNS
    somebody else controls.

    `409` when this site already has an offer waiting for a reply. `422` when the guard refuses: unpaid
    invoices, failed payments, active dunning, unbilled page-view or bandwidth overage, an unpaid
    wholesale statement, a plan shared with other sites, a staff-granted plan, a busy or non-active
    site, a running migration or import, a scheduled deletion, or a DNS zone the receiving account
    already holds. **Both organizations are checked, and both are checked again at accept time** — an
    offer may stand for fourteen days, and an account that was clear when it was made can be in arrears
    when it is accepted.

    Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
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
    body: CreateSiteTransfer,
) -> Error | SiteTransfer | None:
    """Offer this site to another organization.

     Creates a transfer offer the receiving organization must accept. **Nothing moves until they do** —
    consent is two-sided in both directions, push and pull alike (owner ruling 2026-08-14).

    **What the receiver inherits.** The remaining paid term travels with the site: the subscription
    moves as-is, same period end, same locked price, same currency, so the receiver has the paid period
    free and is billed normally at renewal. No money moves, no credit note, no VAT event. Renewal is in
    the **subscription's** currency, not the receiver's.

    **`include_domain`** decides whether the domain registration, its DNS zone and records, and its mail
    travel too. Default `true`. With `false` the site moves alone and the receiver points a domain of
    their own at it — the sender keeps a renewable asset, and the receiver's site is not hostage to DNS
    somebody else controls.

    `409` when this site already has an offer waiting for a reply. `422` when the guard refuses: unpaid
    invoices, failed payments, active dunning, unbilled page-view or bandwidth overage, an unpaid
    wholesale statement, a plan shared with other sites, a staff-granted plan, a busy or non-active
    site, a running migration or import, a scheduled deletion, or a DNS zone the receiving account
    already holds. **Both organizations are checked, and both are checked again at accept time** — an
    offer may stand for fourteen days, and an account that was clear when it was made can be in arrears
    when it is accepted.

    Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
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
    body: CreateSiteTransfer,
) -> Response[Error | SiteTransfer]:
    """Offer this site to another organization.

     Creates a transfer offer the receiving organization must accept. **Nothing moves until they do** —
    consent is two-sided in both directions, push and pull alike (owner ruling 2026-08-14).

    **What the receiver inherits.** The remaining paid term travels with the site: the subscription
    moves as-is, same period end, same locked price, same currency, so the receiver has the paid period
    free and is billed normally at renewal. No money moves, no credit note, no VAT event. Renewal is in
    the **subscription's** currency, not the receiver's.

    **`include_domain`** decides whether the domain registration, its DNS zone and records, and its mail
    travel too. Default `true`. With `false` the site moves alone and the receiver points a domain of
    their own at it — the sender keeps a renewable asset, and the receiver's site is not hostage to DNS
    somebody else controls.

    `409` when this site already has an offer waiting for a reply. `422` when the guard refuses: unpaid
    invoices, failed payments, active dunning, unbilled page-view or bandwidth overage, an unpaid
    wholesale statement, a plan shared with other sites, a staff-granted plan, a busy or non-active
    site, a running migration or import, a scheduled deletion, or a DNS zone the receiving account
    already holds. **Both organizations are checked, and both are checked again at accept time** — an
    offer may stand for fourteen days, and an account that was clear when it was made can be in arrears
    when it is accepted.

    Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransfer]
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
    body: CreateSiteTransfer,
) -> Error | SiteTransfer | None:
    """Offer this site to another organization.

     Creates a transfer offer the receiving organization must accept. **Nothing moves until they do** —
    consent is two-sided in both directions, push and pull alike (owner ruling 2026-08-14).

    **What the receiver inherits.** The remaining paid term travels with the site: the subscription
    moves as-is, same period end, same locked price, same currency, so the receiver has the paid period
    free and is billed normally at renewal. No money moves, no credit note, no VAT event. Renewal is in
    the **subscription's** currency, not the receiver's.

    **`include_domain`** decides whether the domain registration, its DNS zone and records, and its mail
    travel too. Default `true`. With `false` the site moves alone and the receiver points a domain of
    their own at it — the sender keeps a renewable asset, and the receiver's site is not hostage to DNS
    somebody else controls.

    `409` when this site already has an offer waiting for a reply. `422` when the guard refuses: unpaid
    invoices, failed payments, active dunning, unbilled page-view or bandwidth overage, an unpaid
    wholesale statement, a plan shared with other sites, a staff-granted plan, a busy or non-active
    site, a running migration or import, a scheduled deletion, or a DNS zone the receiving account
    already holds. **Both organizations are checked, and both are checked again at accept time** — an
    offer may stand for fourteen days, and an account that was clear when it was made can be in arrears
    when it is accepted.

    Requires `sites.view` **and** `sites.transfer`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteTransfer):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransfer
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
