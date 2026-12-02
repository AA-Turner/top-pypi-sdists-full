from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.deleted_site_page import DeletedSitePage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    within_days: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["within_days"] = within_days

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/deleted",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DeletedSitePage | Error | None:
    if response.status_code == 200:
        response_200 = DeletedSitePage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[DeletedSitePage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    within_days: int | Unset = UNSET,
) -> Response[DeletedSitePage | Error]:
    """List my deleted sites, and when each stops being recoverable.

     Sites deleted from the principal's orgs **in the last 90 days**, newest first, with **an unambiguous
    date for when its backup is purged and the site becomes permanently unrecoverable**
    (`purge_due_at`).

    ⚖️ **Only rows that still have an action (owner ruling 2026-09-15, D26270).** A record deleted more
    than 90 days ago, a record already **purged** (the data is gone) and a record already **restored**
    (the site is back in `GET /v1/sites`) are never returned. The bound is enforced here rather than by
    a client, because a client filter over a cursor-paginated list is a claim about one page. The staff
    list, `GET /v1/admin/deleted-sites`, is not bounded.

    ⛔ **`purge_due_at` is computed by the engine from the live retention policy and must never be
    recomputed by a client.** It comes from the same function the purge sweep selects on, so the date
    shown and the date acted on cannot drift. A client adding `deleted_at + 30` would be a second
    hardcoded number, and it would be wrong the moment an operator edits the policy (D-W15-10b).

    ⛔ **`restorable` is a measurement, not a status.** It reflects a real check that the backup object
    exists in storage, so it is `false` — with `reason_code: no_backup` — for a site whose backup row
    claims success over bytes that were never written. A restore button over a backup that does not
    exist is worse than no button.

    Requires `sites.view` only: knowing which of your own sites were deleted, and by when they become
    unrecoverable, is not a privileged fact.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        within_days (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        within_days=within_days,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    within_days: int | Unset = UNSET,
) -> DeletedSitePage | Error | None:
    """List my deleted sites, and when each stops being recoverable.

     Sites deleted from the principal's orgs **in the last 90 days**, newest first, with **an unambiguous
    date for when its backup is purged and the site becomes permanently unrecoverable**
    (`purge_due_at`).

    ⚖️ **Only rows that still have an action (owner ruling 2026-09-15, D26270).** A record deleted more
    than 90 days ago, a record already **purged** (the data is gone) and a record already **restored**
    (the site is back in `GET /v1/sites`) are never returned. The bound is enforced here rather than by
    a client, because a client filter over a cursor-paginated list is a claim about one page. The staff
    list, `GET /v1/admin/deleted-sites`, is not bounded.

    ⛔ **`purge_due_at` is computed by the engine from the live retention policy and must never be
    recomputed by a client.** It comes from the same function the purge sweep selects on, so the date
    shown and the date acted on cannot drift. A client adding `deleted_at + 30` would be a second
    hardcoded number, and it would be wrong the moment an operator edits the policy (D-W15-10b).

    ⛔ **`restorable` is a measurement, not a status.** It reflects a real check that the backup object
    exists in storage, so it is `false` — with `reason_code: no_backup` — for a site whose backup row
    claims success over bytes that were never written. A restore button over a backup that does not
    exist is worse than no button.

    Requires `sites.view` only: knowing which of your own sites were deleted, and by when they become
    unrecoverable, is not a privileged fact.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        within_days (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSitePage | Error
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        within_days=within_days,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    within_days: int | Unset = UNSET,
) -> Response[DeletedSitePage | Error]:
    """List my deleted sites, and when each stops being recoverable.

     Sites deleted from the principal's orgs **in the last 90 days**, newest first, with **an unambiguous
    date for when its backup is purged and the site becomes permanently unrecoverable**
    (`purge_due_at`).

    ⚖️ **Only rows that still have an action (owner ruling 2026-09-15, D26270).** A record deleted more
    than 90 days ago, a record already **purged** (the data is gone) and a record already **restored**
    (the site is back in `GET /v1/sites`) are never returned. The bound is enforced here rather than by
    a client, because a client filter over a cursor-paginated list is a claim about one page. The staff
    list, `GET /v1/admin/deleted-sites`, is not bounded.

    ⛔ **`purge_due_at` is computed by the engine from the live retention policy and must never be
    recomputed by a client.** It comes from the same function the purge sweep selects on, so the date
    shown and the date acted on cannot drift. A client adding `deleted_at + 30` would be a second
    hardcoded number, and it would be wrong the moment an operator edits the policy (D-W15-10b).

    ⛔ **`restorable` is a measurement, not a status.** It reflects a real check that the backup object
    exists in storage, so it is `false` — with `reason_code: no_backup` — for a site whose backup row
    claims success over bytes that were never written. A restore button over a backup that does not
    exist is worse than no button.

    Requires `sites.view` only: knowing which of your own sites were deleted, and by when they become
    unrecoverable, is not a privileged fact.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        within_days (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DeletedSitePage | Error]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        org_id=org_id,
        within_days=within_days,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    org_id: UUID | Unset = UNSET,
    within_days: int | Unset = UNSET,
) -> DeletedSitePage | Error | None:
    """List my deleted sites, and when each stops being recoverable.

     Sites deleted from the principal's orgs **in the last 90 days**, newest first, with **an unambiguous
    date for when its backup is purged and the site becomes permanently unrecoverable**
    (`purge_due_at`).

    ⚖️ **Only rows that still have an action (owner ruling 2026-09-15, D26270).** A record deleted more
    than 90 days ago, a record already **purged** (the data is gone) and a record already **restored**
    (the site is back in `GET /v1/sites`) are never returned. The bound is enforced here rather than by
    a client, because a client filter over a cursor-paginated list is a claim about one page. The staff
    list, `GET /v1/admin/deleted-sites`, is not bounded.

    ⛔ **`purge_due_at` is computed by the engine from the live retention policy and must never be
    recomputed by a client.** It comes from the same function the purge sweep selects on, so the date
    shown and the date acted on cannot drift. A client adding `deleted_at + 30` would be a second
    hardcoded number, and it would be wrong the moment an operator edits the policy (D-W15-10b).

    ⛔ **`restorable` is a measurement, not a status.** It reflects a real check that the backup object
    exists in storage, so it is `false` — with `reason_code: no_backup` — for a site whose backup row
    claims success over bytes that were never written. A restore button over a backup that does not
    exist is worse than no button.

    Requires `sites.view` only: knowing which of your own sites were deleted, and by when they become
    unrecoverable, is not a privileged fact.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        within_days (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DeletedSitePage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            org_id=org_id,
            within_days=within_days,
        )
    ).parsed
