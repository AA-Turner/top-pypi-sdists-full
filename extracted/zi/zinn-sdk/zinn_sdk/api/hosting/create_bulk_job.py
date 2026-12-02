from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.bulk_job import BulkJob
from ...models.bulk_job_create import BulkJobCreate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: BulkJobCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/bulk-jobs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BulkJob | Error | None:
    if response.status_code == 202:
        response_202 = BulkJob.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BulkJob | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[BulkJob | Error]:
    """Run one operation across many sites.

     Freezes the selection into a per-site work-list and starts a durable, idempotent workflow. **The
    submit is instant and the work is not** — this returns `202` as soon as the rows are written, and
    nothing a person is watching waits on the job itself.

    Only **eligible** sites are enrolled; ineligible ones are not written as pre-failed rows, because a
    report padded with rows that never had a chance makes the failures that matter harder to find.
    `previewBulkJob` is where you see them.

    A selection that enrolls **nothing** is a `422`, not a job that completes instantly: "completed, 0
    of 0" is indistinguishable from success on every screen that renders it.

    ⛔ A typed `confirm` phrase is required when the selector is wider than an explicit list
    (`product_line`, `org`) **or** the operation changes what a live site runs (`site_delete`,
    `plugin_remove`, `plugin_deactivate`, `plugin_activate`, `plugin_update`, `core_update`,
    `blueprint_apply`, `stack_apply`, `wp_auto_updates`, `featured_image_backfill`, `force_https`,
    `canonical_www`, ...) at any size. `previewBulkJob` returns the exact phrase in
    `confirmation_phrase`. It names the act and the number of sites the job will act on (`DELETE 2
    SITES`, `UPDATE WORDPRESS ON 14 SITES`); the old constant `APPLY TO ALL MATCHING SITES` is refused
    (P3-148).

    ⛔ All the selected sites must belong to **one** organization. A mixed selection is a `422` naming
    the problem rather than a job whose owner is a guess.

    ⛔ Every operation here is a **WordPress** operation, so the selection must be WordPress. An explicit
    `sites` list holding even one non-WordPress site (static, Node, LLM) is a `422` with
    `refusal.bulk.selectionHasNonWordPress`; a wider selector (`product_line`, `org`, `group`) that
    resolves to no WordPress site at all is a `422` with `refusal.bulk.selectionNoWordPress`. A wider
    selector mixing both is accepted and only its WordPress sites are enrolled.

    ⭐ Blast-radius controls (P3-150). **No double submit:** a repeat with the same `Idempotency-Key`
    replays the first answer (the same job, `202`) and a concurrent duplicate is a `409` while the first
    is in flight; the dashboard sends one key per confirmed submit. **One change at a time per site:** a
    site another job or a single-site action is changing at that moment is left alone and reported as
    `skipped` / `site_busy` (retryable: "Try again" runs it); the single-site actions answer `409`
    `refusal.site.busyAnotherChange` the same way. **Per-org concurrency:** at most two of an
    organization's jobs run at once; a further job is accepted and waits (`waiting_for_slot: true`),
    starting by itself when one finishes. Nothing is refused or cut for size.

    Requires `sites.view` plus the operation's own key (see the tag description).

    Args:
        idempotency_key (UUID | Unset):
        body (BulkJobCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> BulkJob | Error | None:
    """Run one operation across many sites.

     Freezes the selection into a per-site work-list and starts a durable, idempotent workflow. **The
    submit is instant and the work is not** — this returns `202` as soon as the rows are written, and
    nothing a person is watching waits on the job itself.

    Only **eligible** sites are enrolled; ineligible ones are not written as pre-failed rows, because a
    report padded with rows that never had a chance makes the failures that matter harder to find.
    `previewBulkJob` is where you see them.

    A selection that enrolls **nothing** is a `422`, not a job that completes instantly: "completed, 0
    of 0" is indistinguishable from success on every screen that renders it.

    ⛔ A typed `confirm` phrase is required when the selector is wider than an explicit list
    (`product_line`, `org`) **or** the operation changes what a live site runs (`site_delete`,
    `plugin_remove`, `plugin_deactivate`, `plugin_activate`, `plugin_update`, `core_update`,
    `blueprint_apply`, `stack_apply`, `wp_auto_updates`, `featured_image_backfill`, `force_https`,
    `canonical_www`, ...) at any size. `previewBulkJob` returns the exact phrase in
    `confirmation_phrase`. It names the act and the number of sites the job will act on (`DELETE 2
    SITES`, `UPDATE WORDPRESS ON 14 SITES`); the old constant `APPLY TO ALL MATCHING SITES` is refused
    (P3-148).

    ⛔ All the selected sites must belong to **one** organization. A mixed selection is a `422` naming
    the problem rather than a job whose owner is a guess.

    ⛔ Every operation here is a **WordPress** operation, so the selection must be WordPress. An explicit
    `sites` list holding even one non-WordPress site (static, Node, LLM) is a `422` with
    `refusal.bulk.selectionHasNonWordPress`; a wider selector (`product_line`, `org`, `group`) that
    resolves to no WordPress site at all is a `422` with `refusal.bulk.selectionNoWordPress`. A wider
    selector mixing both is accepted and only its WordPress sites are enrolled.

    ⭐ Blast-radius controls (P3-150). **No double submit:** a repeat with the same `Idempotency-Key`
    replays the first answer (the same job, `202`) and a concurrent duplicate is a `409` while the first
    is in flight; the dashboard sends one key per confirmed submit. **One change at a time per site:** a
    site another job or a single-site action is changing at that moment is left alone and reported as
    `skipped` / `site_busy` (retryable: "Try again" runs it); the single-site actions answer `409`
    `refusal.site.busyAnotherChange` the same way. **Per-org concurrency:** at most two of an
    organization's jobs run at once; a further job is accepted and waits (`waiting_for_slot: true`),
    starting by itself when one finishes. Nothing is refused or cut for size.

    Requires `sites.view` plus the operation's own key (see the tag description).

    Args:
        idempotency_key (UUID | Unset):
        body (BulkJobCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[BulkJob | Error]:
    """Run one operation across many sites.

     Freezes the selection into a per-site work-list and starts a durable, idempotent workflow. **The
    submit is instant and the work is not** — this returns `202` as soon as the rows are written, and
    nothing a person is watching waits on the job itself.

    Only **eligible** sites are enrolled; ineligible ones are not written as pre-failed rows, because a
    report padded with rows that never had a chance makes the failures that matter harder to find.
    `previewBulkJob` is where you see them.

    A selection that enrolls **nothing** is a `422`, not a job that completes instantly: "completed, 0
    of 0" is indistinguishable from success on every screen that renders it.

    ⛔ A typed `confirm` phrase is required when the selector is wider than an explicit list
    (`product_line`, `org`) **or** the operation changes what a live site runs (`site_delete`,
    `plugin_remove`, `plugin_deactivate`, `plugin_activate`, `plugin_update`, `core_update`,
    `blueprint_apply`, `stack_apply`, `wp_auto_updates`, `featured_image_backfill`, `force_https`,
    `canonical_www`, ...) at any size. `previewBulkJob` returns the exact phrase in
    `confirmation_phrase`. It names the act and the number of sites the job will act on (`DELETE 2
    SITES`, `UPDATE WORDPRESS ON 14 SITES`); the old constant `APPLY TO ALL MATCHING SITES` is refused
    (P3-148).

    ⛔ All the selected sites must belong to **one** organization. A mixed selection is a `422` naming
    the problem rather than a job whose owner is a guess.

    ⛔ Every operation here is a **WordPress** operation, so the selection must be WordPress. An explicit
    `sites` list holding even one non-WordPress site (static, Node, LLM) is a `422` with
    `refusal.bulk.selectionHasNonWordPress`; a wider selector (`product_line`, `org`, `group`) that
    resolves to no WordPress site at all is a `422` with `refusal.bulk.selectionNoWordPress`. A wider
    selector mixing both is accepted and only its WordPress sites are enrolled.

    ⭐ Blast-radius controls (P3-150). **No double submit:** a repeat with the same `Idempotency-Key`
    replays the first answer (the same job, `202`) and a concurrent duplicate is a `409` while the first
    is in flight; the dashboard sends one key per confirmed submit. **One change at a time per site:** a
    site another job or a single-site action is changing at that moment is left alone and reported as
    `skipped` / `site_busy` (retryable: "Try again" runs it); the single-site actions answer `409`
    `refusal.site.busyAnotherChange` the same way. **Per-org concurrency:** at most two of an
    organization's jobs run at once; a further job is accepted and waits (`waiting_for_slot: true`),
    starting by itself when one finishes. Nothing is refused or cut for size.

    Requires `sites.view` plus the operation's own key (see the tag description).

    Args:
        idempotency_key (UUID | Unset):
        body (BulkJobCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BulkJob | Error]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: BulkJobCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> BulkJob | Error | None:
    """Run one operation across many sites.

     Freezes the selection into a per-site work-list and starts a durable, idempotent workflow. **The
    submit is instant and the work is not** — this returns `202` as soon as the rows are written, and
    nothing a person is watching waits on the job itself.

    Only **eligible** sites are enrolled; ineligible ones are not written as pre-failed rows, because a
    report padded with rows that never had a chance makes the failures that matter harder to find.
    `previewBulkJob` is where you see them.

    A selection that enrolls **nothing** is a `422`, not a job that completes instantly: "completed, 0
    of 0" is indistinguishable from success on every screen that renders it.

    ⛔ A typed `confirm` phrase is required when the selector is wider than an explicit list
    (`product_line`, `org`) **or** the operation changes what a live site runs (`site_delete`,
    `plugin_remove`, `plugin_deactivate`, `plugin_activate`, `plugin_update`, `core_update`,
    `blueprint_apply`, `stack_apply`, `wp_auto_updates`, `featured_image_backfill`, `force_https`,
    `canonical_www`, ...) at any size. `previewBulkJob` returns the exact phrase in
    `confirmation_phrase`. It names the act and the number of sites the job will act on (`DELETE 2
    SITES`, `UPDATE WORDPRESS ON 14 SITES`); the old constant `APPLY TO ALL MATCHING SITES` is refused
    (P3-148).

    ⛔ All the selected sites must belong to **one** organization. A mixed selection is a `422` naming
    the problem rather than a job whose owner is a guess.

    ⛔ Every operation here is a **WordPress** operation, so the selection must be WordPress. An explicit
    `sites` list holding even one non-WordPress site (static, Node, LLM) is a `422` with
    `refusal.bulk.selectionHasNonWordPress`; a wider selector (`product_line`, `org`, `group`) that
    resolves to no WordPress site at all is a `422` with `refusal.bulk.selectionNoWordPress`. A wider
    selector mixing both is accepted and only its WordPress sites are enrolled.

    ⭐ Blast-radius controls (P3-150). **No double submit:** a repeat with the same `Idempotency-Key`
    replays the first answer (the same job, `202`) and a concurrent duplicate is a `409` while the first
    is in flight; the dashboard sends one key per confirmed submit. **One change at a time per site:** a
    site another job or a single-site action is changing at that moment is left alone and reported as
    `skipped` / `site_busy` (retryable: "Try again" runs it); the single-site actions answer `409`
    `refusal.site.busyAnotherChange` the same way. **Per-org concurrency:** at most two of an
    organization's jobs run at once; a further job is accepted and waits (`waiting_for_slot: true`),
    starting by itself when one finishes. Nothing is refused or cut for size.

    Requires `sites.view` plus the operation's own key (see the tag description).

    Args:
        idempotency_key (UUID | Unset):
        body (BulkJobCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BulkJob | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
