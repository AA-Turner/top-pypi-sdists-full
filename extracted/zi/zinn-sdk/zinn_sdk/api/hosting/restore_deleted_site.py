from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deleted_site import DeletedSite
from ...models.error import Error
from ...models.restore_deleted_site_body import RestoreDeletedSiteBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    deleted_site_id: UUID,
    *,
    body: RestoreDeletedSiteBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/deleted/{deleted_site_id}/restore".format(
            deleted_site_id=quote(str(deleted_site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> DeletedSite | Error | None:
    if response.status_code == 202:
        response_202 = DeletedSite.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[DeletedSite | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    deleted_site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreDeletedSiteBody | Unset = UNSET,
) -> Response[DeletedSite | Error]:
    """Restore a deleted site.

     Brings a deleted site back. Answers `202` — the site is rebuilt by a workflow, and returns to
    `suspended` rather than `active` until it is actually serving again.

    ⛔ **The guard is re-evaluated on this request, never trusted from the button.** Between the list
    rendering and the click the customer may have recreated a site on the same domain, the retention
    window may have closed, or the purge may have run. A `422` carries the machine-readable reason
    (`no_backup`, `purged`, `domain_in_use`, `already_restored`, `abuse_hold`, `org_closed`,
    `not_in_good_standing`, `no_server`) so the client can say which it was. `not_in_good_standing`: the
    org may not be spent for (§2.46) — a restore re-places and re-activates the site. `abuse_hold` also
    covers a site the malware or abuse ladder, or an unpaid dev-work invoice, still holds: it is lifted
    on its own ladder first, by staff as well. Both are checked before anything changes; the record
    stays restorable.

    When the refusal is an unpaid balance, the request is KEPT (`restore_requested_at` on the record):
    paying restores the site automatically, before its purge date. Withdraw it with
    `cancelDeletedSiteRestoreRequest`.

    A site whose OWN plan has ended (`canceled`/`expired`) goes back on a live plan the same
    organization holds on the same product line with a free site slot (PLANREBIND): with one such plan
    it is used; with several the `422` is `package_choice_required` and its `details[0].choices` list
    them, and the client sends the chosen one as `subscription_id`; a named plan that cannot take the
    site (not this organization's, another line, ended or full) is `package_not_available`. With none,
    the refusal is `not_in_good_standing` and the request is kept: a new plan on the line restores the
    site automatically. `subscription_id` is ignored for a site whose own plan is live.

    Requires `sites.create` as well as `sites.view`: a restore *creates* a live site.

    Args:
        deleted_site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreDeletedSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSite | Error]
    """

    kwargs = _get_kwargs(
        deleted_site_id=deleted_site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    deleted_site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreDeletedSiteBody | Unset = UNSET,
) -> DeletedSite | Error | None:
    """Restore a deleted site.

     Brings a deleted site back. Answers `202` — the site is rebuilt by a workflow, and returns to
    `suspended` rather than `active` until it is actually serving again.

    ⛔ **The guard is re-evaluated on this request, never trusted from the button.** Between the list
    rendering and the click the customer may have recreated a site on the same domain, the retention
    window may have closed, or the purge may have run. A `422` carries the machine-readable reason
    (`no_backup`, `purged`, `domain_in_use`, `already_restored`, `abuse_hold`, `org_closed`,
    `not_in_good_standing`, `no_server`) so the client can say which it was. `not_in_good_standing`: the
    org may not be spent for (§2.46) — a restore re-places and re-activates the site. `abuse_hold` also
    covers a site the malware or abuse ladder, or an unpaid dev-work invoice, still holds: it is lifted
    on its own ladder first, by staff as well. Both are checked before anything changes; the record
    stays restorable.

    When the refusal is an unpaid balance, the request is KEPT (`restore_requested_at` on the record):
    paying restores the site automatically, before its purge date. Withdraw it with
    `cancelDeletedSiteRestoreRequest`.

    A site whose OWN plan has ended (`canceled`/`expired`) goes back on a live plan the same
    organization holds on the same product line with a free site slot (PLANREBIND): with one such plan
    it is used; with several the `422` is `package_choice_required` and its `details[0].choices` list
    them, and the client sends the chosen one as `subscription_id`; a named plan that cannot take the
    site (not this organization's, another line, ended or full) is `package_not_available`. With none,
    the refusal is `not_in_good_standing` and the request is kept: a new plan on the line restores the
    site automatically. `subscription_id` is ignored for a site whose own plan is live.

    Requires `sites.create` as well as `sites.view`: a restore *creates* a live site.

    Args:
        deleted_site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreDeletedSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSite | Error
    """

    return sync_detailed(
        deleted_site_id=deleted_site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    deleted_site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreDeletedSiteBody | Unset = UNSET,
) -> Response[DeletedSite | Error]:
    """Restore a deleted site.

     Brings a deleted site back. Answers `202` — the site is rebuilt by a workflow, and returns to
    `suspended` rather than `active` until it is actually serving again.

    ⛔ **The guard is re-evaluated on this request, never trusted from the button.** Between the list
    rendering and the click the customer may have recreated a site on the same domain, the retention
    window may have closed, or the purge may have run. A `422` carries the machine-readable reason
    (`no_backup`, `purged`, `domain_in_use`, `already_restored`, `abuse_hold`, `org_closed`,
    `not_in_good_standing`, `no_server`) so the client can say which it was. `not_in_good_standing`: the
    org may not be spent for (§2.46) — a restore re-places and re-activates the site. `abuse_hold` also
    covers a site the malware or abuse ladder, or an unpaid dev-work invoice, still holds: it is lifted
    on its own ladder first, by staff as well. Both are checked before anything changes; the record
    stays restorable.

    When the refusal is an unpaid balance, the request is KEPT (`restore_requested_at` on the record):
    paying restores the site automatically, before its purge date. Withdraw it with
    `cancelDeletedSiteRestoreRequest`.

    A site whose OWN plan has ended (`canceled`/`expired`) goes back on a live plan the same
    organization holds on the same product line with a free site slot (PLANREBIND): with one such plan
    it is used; with several the `422` is `package_choice_required` and its `details[0].choices` list
    them, and the client sends the chosen one as `subscription_id`; a named plan that cannot take the
    site (not this organization's, another line, ended or full) is `package_not_available`. With none,
    the refusal is `not_in_good_standing` and the request is kept: a new plan on the line restores the
    site automatically. `subscription_id` is ignored for a site whose own plan is live.

    Requires `sites.create` as well as `sites.view`: a restore *creates* a live site.

    Args:
        deleted_site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreDeletedSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSite | Error]
    """

    kwargs = _get_kwargs(
        deleted_site_id=deleted_site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    deleted_site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: RestoreDeletedSiteBody | Unset = UNSET,
) -> DeletedSite | Error | None:
    """Restore a deleted site.

     Brings a deleted site back. Answers `202` — the site is rebuilt by a workflow, and returns to
    `suspended` rather than `active` until it is actually serving again.

    ⛔ **The guard is re-evaluated on this request, never trusted from the button.** Between the list
    rendering and the click the customer may have recreated a site on the same domain, the retention
    window may have closed, or the purge may have run. A `422` carries the machine-readable reason
    (`no_backup`, `purged`, `domain_in_use`, `already_restored`, `abuse_hold`, `org_closed`,
    `not_in_good_standing`, `no_server`) so the client can say which it was. `not_in_good_standing`: the
    org may not be spent for (§2.46) — a restore re-places and re-activates the site. `abuse_hold` also
    covers a site the malware or abuse ladder, or an unpaid dev-work invoice, still holds: it is lifted
    on its own ladder first, by staff as well. Both are checked before anything changes; the record
    stays restorable.

    When the refusal is an unpaid balance, the request is KEPT (`restore_requested_at` on the record):
    paying restores the site automatically, before its purge date. Withdraw it with
    `cancelDeletedSiteRestoreRequest`.

    A site whose OWN plan has ended (`canceled`/`expired`) goes back on a live plan the same
    organization holds on the same product line with a free site slot (PLANREBIND): with one such plan
    it is used; with several the `422` is `package_choice_required` and its `details[0].choices` list
    them, and the client sends the chosen one as `subscription_id`; a named plan that cannot take the
    site (not this organization's, another line, ended or full) is `package_not_available`. With none,
    the refusal is `not_in_good_standing` and the request is kept: a new plan on the line restores the
    site automatically. `subscription_id` is ignored for a site whose own plan is live.

    Requires `sites.create` as well as `sites.view`: a restore *creates* a live site.

    Args:
        deleted_site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (RestoreDeletedSiteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSite | Error
    """

    return (
        await asyncio_detailed(
            deleted_site_id=deleted_site_id,
            client=client,
            body=body,
        )
    ).parsed
