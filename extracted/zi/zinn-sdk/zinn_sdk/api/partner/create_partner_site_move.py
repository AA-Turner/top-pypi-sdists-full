from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_site_move import PartnerSiteMove
from ...models.partner_site_move_create import PartnerSiteMoveCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    external_id: str,
    *,
    body: PartnerSiteMoveCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/site-moves".format(
            external_id=quote(str(external_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSiteMove | None:
    if response.status_code == 202:
        response_202 = PartnerSiteMove.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PartnerSiteMove]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Move one of your customer's sites onto their money-site hosting, from an archive.

     Starts an asynchronous move of ONE site into the customer's hosting plan (docs/808 §12). Nothing is
    charged: the move spends a site slot the customer already pays for. The call is validated and
    answered at once (`202`); the work runs as a durable workflow and is read back with
    `getPartnerSiteMove`.

    **The archive.** `archive_url` is an `https` link our hosting box downloads directly (never through
    this API): a `.tar.gz` (or `.zip`) holding the document root under `www/` and, for a site with a
    database, a MySQL dump named `dump.sql` at the top level — the V1 backup layout. The link must
    answer without cookies and must survive a `HEAD` plus up to three `GET`s (a retried download fetches
    again). `archive_sha256` is checked on the box before anything is applied; a mismatch fails the move
    with `archive_checksum_mismatch` without touching the site.

    **The site.** It is created in the customer's organization on the plan named by `subscription_id`,
    on `domain`, with `app` (a key from `getPartnerCapabilities` `site_moves.plans[].apps`). Or pass
    `replace_site_id` — one of `listPartnerHostingSlots` `replaceable_sites` — to import into that empty
    site and move it onto `domain` instead of taking a new slot. `domain` may be the replaced site's own
    name (an `empty_starter` is built on the customer's real domain); that is not `domain_in_use`. A
    replaced `empty_starter` that has content on it when the move starts fails with
    `replace_site_not_empty`, and nothing on it is touched. If another site takes `domain` after the
    move is accepted, the move fails with `error_code: domain_in_use` before the replaced site is moved
    onto it, and nothing on it is touched. The domain's DNS is never touched: it keeps pointing where it
    points until you repoint it, and it may stay in your (or your customer's) Cloudflare for good. A
    subdomain whose apex is somebody else's live site is fine.

    **Refusals** (`422`, `details[0].code`): `no_free_slot`, `subscription_not_found`,
    `app_not_supported_by_plan`, `plan_cannot_import`, `domain_invalid`, `domain_in_use`,
    `archive_url_invalid`, `archive_checksum_invalid`, `replace_site_not_replaceable`,
    `move_already_running`, `idempotency_key_required`, `moves_not_open`, `no_capacity`, `dns_invalid`,
    `not_linked`. There is **no size limit** (D28455): room is made for a large archive, and the move is
    slower, never refused. ⚖️ **A full plan does not refuse a move** (row 1107#13, owner 2026-11-07):
    the site lands past the plan's site limit and is **frozen** (served, but read-only, no cron, no
    mail) until the customer upgrades or frees a slot, when it unfreezes by itself within about ten
    minutes (the quota sweep). `no_free_slot` is returned only past the hard cap of `max(10 × the plan's
    sites, sites + 9)`.

    **DNS (contract v2).** `dns` says where the zone is held and who changes it: with `auto_switch:
    true` YOU repoint the record when the move reaches `step: ready_to_switch` (then call go-live);
    otherwise the customer is shown and e-mailed the exact records, the change is detected
    automatically, and the move goes live on its own. A retry with the same `Idempotency-Key` returns
    the same move. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSiteMoveCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Move one of your customer's sites onto their money-site hosting, from an archive.

     Starts an asynchronous move of ONE site into the customer's hosting plan (docs/808 §12). Nothing is
    charged: the move spends a site slot the customer already pays for. The call is validated and
    answered at once (`202`); the work runs as a durable workflow and is read back with
    `getPartnerSiteMove`.

    **The archive.** `archive_url` is an `https` link our hosting box downloads directly (never through
    this API): a `.tar.gz` (or `.zip`) holding the document root under `www/` and, for a site with a
    database, a MySQL dump named `dump.sql` at the top level — the V1 backup layout. The link must
    answer without cookies and must survive a `HEAD` plus up to three `GET`s (a retried download fetches
    again). `archive_sha256` is checked on the box before anything is applied; a mismatch fails the move
    with `archive_checksum_mismatch` without touching the site.

    **The site.** It is created in the customer's organization on the plan named by `subscription_id`,
    on `domain`, with `app` (a key from `getPartnerCapabilities` `site_moves.plans[].apps`). Or pass
    `replace_site_id` — one of `listPartnerHostingSlots` `replaceable_sites` — to import into that empty
    site and move it onto `domain` instead of taking a new slot. `domain` may be the replaced site's own
    name (an `empty_starter` is built on the customer's real domain); that is not `domain_in_use`. A
    replaced `empty_starter` that has content on it when the move starts fails with
    `replace_site_not_empty`, and nothing on it is touched. If another site takes `domain` after the
    move is accepted, the move fails with `error_code: domain_in_use` before the replaced site is moved
    onto it, and nothing on it is touched. The domain's DNS is never touched: it keeps pointing where it
    points until you repoint it, and it may stay in your (or your customer's) Cloudflare for good. A
    subdomain whose apex is somebody else's live site is fine.

    **Refusals** (`422`, `details[0].code`): `no_free_slot`, `subscription_not_found`,
    `app_not_supported_by_plan`, `plan_cannot_import`, `domain_invalid`, `domain_in_use`,
    `archive_url_invalid`, `archive_checksum_invalid`, `replace_site_not_replaceable`,
    `move_already_running`, `idempotency_key_required`, `moves_not_open`, `no_capacity`, `dns_invalid`,
    `not_linked`. There is **no size limit** (D28455): room is made for a large archive, and the move is
    slower, never refused. ⚖️ **A full plan does not refuse a move** (row 1107#13, owner 2026-11-07):
    the site lands past the plan's site limit and is **frozen** (served, but read-only, no cron, no
    mail) until the customer upgrades or frees a slot, when it unfreezes by itself within about ten
    minutes (the quota sweep). `no_free_slot` is returned only past the hard cap of `max(10 × the plan's
    sites, sites + 9)`.

    **DNS (contract v2).** `dns` says where the zone is held and who changes it: with `auto_switch:
    true` YOU repoint the record when the move reaches `step: ready_to_switch` (then call go-live);
    otherwise the customer is shown and e-mailed the exact records, the change is detected
    automatically, and the move goes live on its own. A retry with the same `Idempotency-Key` returns
    the same move. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSiteMoveCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return sync_detailed(
        external_id=external_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | PartnerSiteMove]:
    """Move one of your customer's sites onto their money-site hosting, from an archive.

     Starts an asynchronous move of ONE site into the customer's hosting plan (docs/808 §12). Nothing is
    charged: the move spends a site slot the customer already pays for. The call is validated and
    answered at once (`202`); the work runs as a durable workflow and is read back with
    `getPartnerSiteMove`.

    **The archive.** `archive_url` is an `https` link our hosting box downloads directly (never through
    this API): a `.tar.gz` (or `.zip`) holding the document root under `www/` and, for a site with a
    database, a MySQL dump named `dump.sql` at the top level — the V1 backup layout. The link must
    answer without cookies and must survive a `HEAD` plus up to three `GET`s (a retried download fetches
    again). `archive_sha256` is checked on the box before anything is applied; a mismatch fails the move
    with `archive_checksum_mismatch` without touching the site.

    **The site.** It is created in the customer's organization on the plan named by `subscription_id`,
    on `domain`, with `app` (a key from `getPartnerCapabilities` `site_moves.plans[].apps`). Or pass
    `replace_site_id` — one of `listPartnerHostingSlots` `replaceable_sites` — to import into that empty
    site and move it onto `domain` instead of taking a new slot. `domain` may be the replaced site's own
    name (an `empty_starter` is built on the customer's real domain); that is not `domain_in_use`. A
    replaced `empty_starter` that has content on it when the move starts fails with
    `replace_site_not_empty`, and nothing on it is touched. If another site takes `domain` after the
    move is accepted, the move fails with `error_code: domain_in_use` before the replaced site is moved
    onto it, and nothing on it is touched. The domain's DNS is never touched: it keeps pointing where it
    points until you repoint it, and it may stay in your (or your customer's) Cloudflare for good. A
    subdomain whose apex is somebody else's live site is fine.

    **Refusals** (`422`, `details[0].code`): `no_free_slot`, `subscription_not_found`,
    `app_not_supported_by_plan`, `plan_cannot_import`, `domain_invalid`, `domain_in_use`,
    `archive_url_invalid`, `archive_checksum_invalid`, `replace_site_not_replaceable`,
    `move_already_running`, `idempotency_key_required`, `moves_not_open`, `no_capacity`, `dns_invalid`,
    `not_linked`. There is **no size limit** (D28455): room is made for a large archive, and the move is
    slower, never refused. ⚖️ **A full plan does not refuse a move** (row 1107#13, owner 2026-11-07):
    the site lands past the plan's site limit and is **frozen** (served, but read-only, no cron, no
    mail) until the customer upgrades or frees a slot, when it unfreezes by itself within about ten
    minutes (the quota sweep). `no_free_slot` is returned only past the hard cap of `max(10 × the plan's
    sites, sites + 9)`.

    **DNS (contract v2).** `dns` says where the zone is held and who changes it: with `auto_switch:
    true` YOU repoint the record when the move reaches `step: ready_to_switch` (then call go-live);
    otherwise the customer is shown and e-mailed the exact records, the change is detected
    automatically, and the move goes live on its own. A retry with the same `Idempotency-Key` returns
    the same move. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSiteMoveCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSiteMove]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerSiteMoveCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | PartnerSiteMove | None:
    """Move one of your customer's sites onto their money-site hosting, from an archive.

     Starts an asynchronous move of ONE site into the customer's hosting plan (docs/808 §12). Nothing is
    charged: the move spends a site slot the customer already pays for. The call is validated and
    answered at once (`202`); the work runs as a durable workflow and is read back with
    `getPartnerSiteMove`.

    **The archive.** `archive_url` is an `https` link our hosting box downloads directly (never through
    this API): a `.tar.gz` (or `.zip`) holding the document root under `www/` and, for a site with a
    database, a MySQL dump named `dump.sql` at the top level — the V1 backup layout. The link must
    answer without cookies and must survive a `HEAD` plus up to three `GET`s (a retried download fetches
    again). `archive_sha256` is checked on the box before anything is applied; a mismatch fails the move
    with `archive_checksum_mismatch` without touching the site.

    **The site.** It is created in the customer's organization on the plan named by `subscription_id`,
    on `domain`, with `app` (a key from `getPartnerCapabilities` `site_moves.plans[].apps`). Or pass
    `replace_site_id` — one of `listPartnerHostingSlots` `replaceable_sites` — to import into that empty
    site and move it onto `domain` instead of taking a new slot. `domain` may be the replaced site's own
    name (an `empty_starter` is built on the customer's real domain); that is not `domain_in_use`. A
    replaced `empty_starter` that has content on it when the move starts fails with
    `replace_site_not_empty`, and nothing on it is touched. If another site takes `domain` after the
    move is accepted, the move fails with `error_code: domain_in_use` before the replaced site is moved
    onto it, and nothing on it is touched. The domain's DNS is never touched: it keeps pointing where it
    points until you repoint it, and it may stay in your (or your customer's) Cloudflare for good. A
    subdomain whose apex is somebody else's live site is fine.

    **Refusals** (`422`, `details[0].code`): `no_free_slot`, `subscription_not_found`,
    `app_not_supported_by_plan`, `plan_cannot_import`, `domain_invalid`, `domain_in_use`,
    `archive_url_invalid`, `archive_checksum_invalid`, `replace_site_not_replaceable`,
    `move_already_running`, `idempotency_key_required`, `moves_not_open`, `no_capacity`, `dns_invalid`,
    `not_linked`. There is **no size limit** (D28455): room is made for a large archive, and the move is
    slower, never refused. ⚖️ **A full plan does not refuse a move** (row 1107#13, owner 2026-11-07):
    the site lands past the plan's site limit and is **frozen** (served, but read-only, no cron, no
    mail) until the customer upgrades or frees a slot, when it unfreezes by itself within about ten
    minutes (the quota sweep). `no_free_slot` is returned only past the hard cap of `max(10 × the plan's
    sites, sites + 9)`.

    **DNS (contract v2).** `dns` says where the zone is held and who changes it: with `auto_switch:
    true` YOU repoint the record when the move reaches `step: ready_to_switch` (then call go-live);
    otherwise the customer is shown and e-mailed the exact records, the change is detected
    automatically, and the move goes live on its own. A retry with the same `Idempotency-Key` returns
    the same move. Requires `partner.domains`.

    Args:
        external_id (str):
        idempotency_key (UUID | Unset):
        body (PartnerSiteMoveCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSiteMove
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
