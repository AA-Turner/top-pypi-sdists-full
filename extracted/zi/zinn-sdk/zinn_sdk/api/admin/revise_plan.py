from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_plan_detail import AdminPlanDetail
from ...models.admin_plan_revision_request import AdminPlanRevisionRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    code: str,
    *,
    body: AdminPlanRevisionRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plans/{code}/versions".format(
            code=quote(str(code), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPlanDetail | Error | None:
    if response.status_code == 201:
        response_201 = AdminPlanDetail.from_dict(response.json())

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
) -> Response[AdminPlanDetail | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanRevisionRequest,
) -> Response[AdminPlanDetail | Error]:
    """Change what a package allows — mints a new plan version (staff, audit-logged).

     Creates the plan's next version carrying the edited `limits` (and optionally a new USD
    `price_minor`), copies every existing price forward, and retires the current version. **Existing
    subscribers are unaffected** — they hold entitlements snapshotted at purchase and stay pinned to the
    version they bought. New purchases and new staff comps get the new numbers immediately. Requires
    staff + `plans.edit`.

    Args:
        code (str):
        body (AdminPlanRevisionRequest): Change what a package allows, or what it costs, or both.
            `limits` is a PARTIAL map of QUOTA entitlement code to a whole number, where **-1 means
            unlimited**. An omitted key is left as it is; there is no way to REMOVE a limit, because
            an absent `max_sites` is read as a cap of zero by the quota gate (it fails closed,
            deliberately), so "no limit" must be said out loud as -1 rather than by deletion.

            **At least one of `limits`, `allow_lists` or `price_minor` is required** — a revision that
            changes nothing is refused, because it would mint a new version, retire the old one and
            return 201 while the catalogue was untouched, and the version ordinal is exactly what
            staff read to confirm an edit took effect. Note the distinction that makes this precise:
            `allow_lists: {"included_domain_tlds": []}` IS a change (it withdraws the free domain from
            every TLD), while `allow_lists: {}` is not.

            ⛔ `limits` is optional, which it was NOT before #1739: it was required and non-empty, so
            changing only a price was impossible even though that is the owner's standing ruling for
            this console. Worse, the workaround corrupted the plan — restating an unrelated quota
            MATERIALISES it onto the new version as an override, severing the plan's inheritance from
            its product line's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPlanDetail | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanRevisionRequest,
) -> AdminPlanDetail | Error | None:
    """Change what a package allows — mints a new plan version (staff, audit-logged).

     Creates the plan's next version carrying the edited `limits` (and optionally a new USD
    `price_minor`), copies every existing price forward, and retires the current version. **Existing
    subscribers are unaffected** — they hold entitlements snapshotted at purchase and stay pinned to the
    version they bought. New purchases and new staff comps get the new numbers immediately. Requires
    staff + `plans.edit`.

    Args:
        code (str):
        body (AdminPlanRevisionRequest): Change what a package allows, or what it costs, or both.
            `limits` is a PARTIAL map of QUOTA entitlement code to a whole number, where **-1 means
            unlimited**. An omitted key is left as it is; there is no way to REMOVE a limit, because
            an absent `max_sites` is read as a cap of zero by the quota gate (it fails closed,
            deliberately), so "no limit" must be said out loud as -1 rather than by deletion.

            **At least one of `limits`, `allow_lists` or `price_minor` is required** — a revision that
            changes nothing is refused, because it would mint a new version, retire the old one and
            return 201 while the catalogue was untouched, and the version ordinal is exactly what
            staff read to confirm an edit took effect. Note the distinction that makes this precise:
            `allow_lists: {"included_domain_tlds": []}` IS a change (it withdraws the free domain from
            every TLD), while `allow_lists: {}` is not.

            ⛔ `limits` is optional, which it was NOT before #1739: it was required and non-empty, so
            changing only a price was impossible even though that is the owner's standing ruling for
            this console. Worse, the workaround corrupted the plan — restating an unrelated quota
            MATERIALISES it onto the new version as an override, severing the plan's inheritance from
            its product line's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPlanDetail | Error
    """

    return sync_detailed(
        code=code,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanRevisionRequest,
) -> Response[AdminPlanDetail | Error]:
    """Change what a package allows — mints a new plan version (staff, audit-logged).

     Creates the plan's next version carrying the edited `limits` (and optionally a new USD
    `price_minor`), copies every existing price forward, and retires the current version. **Existing
    subscribers are unaffected** — they hold entitlements snapshotted at purchase and stay pinned to the
    version they bought. New purchases and new staff comps get the new numbers immediately. Requires
    staff + `plans.edit`.

    Args:
        code (str):
        body (AdminPlanRevisionRequest): Change what a package allows, or what it costs, or both.
            `limits` is a PARTIAL map of QUOTA entitlement code to a whole number, where **-1 means
            unlimited**. An omitted key is left as it is; there is no way to REMOVE a limit, because
            an absent `max_sites` is read as a cap of zero by the quota gate (it fails closed,
            deliberately), so "no limit" must be said out loud as -1 rather than by deletion.

            **At least one of `limits`, `allow_lists` or `price_minor` is required** — a revision that
            changes nothing is refused, because it would mint a new version, retire the old one and
            return 201 while the catalogue was untouched, and the version ordinal is exactly what
            staff read to confirm an edit took effect. Note the distinction that makes this precise:
            `allow_lists: {"included_domain_tlds": []}` IS a change (it withdraws the free domain from
            every TLD), while `allow_lists: {}` is not.

            ⛔ `limits` is optional, which it was NOT before #1739: it was required and non-empty, so
            changing only a price was impossible even though that is the owner's standing ruling for
            this console. Worse, the workaround corrupted the plan — restating an unrelated quota
            MATERIALISES it onto the new version as an override, severing the plan's inheritance from
            its product line's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPlanDetail | Error]
    """

    kwargs = _get_kwargs(
        code=code,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    code: str,
    *,
    client: AuthenticatedClient | Client,
    body: AdminPlanRevisionRequest,
) -> AdminPlanDetail | Error | None:
    """Change what a package allows — mints a new plan version (staff, audit-logged).

     Creates the plan's next version carrying the edited `limits` (and optionally a new USD
    `price_minor`), copies every existing price forward, and retires the current version. **Existing
    subscribers are unaffected** — they hold entitlements snapshotted at purchase and stay pinned to the
    version they bought. New purchases and new staff comps get the new numbers immediately. Requires
    staff + `plans.edit`.

    Args:
        code (str):
        body (AdminPlanRevisionRequest): Change what a package allows, or what it costs, or both.
            `limits` is a PARTIAL map of QUOTA entitlement code to a whole number, where **-1 means
            unlimited**. An omitted key is left as it is; there is no way to REMOVE a limit, because
            an absent `max_sites` is read as a cap of zero by the quota gate (it fails closed,
            deliberately), so "no limit" must be said out loud as -1 rather than by deletion.

            **At least one of `limits`, `allow_lists` or `price_minor` is required** — a revision that
            changes nothing is refused, because it would mint a new version, retire the old one and
            return 201 while the catalogue was untouched, and the version ordinal is exactly what
            staff read to confirm an edit took effect. Note the distinction that makes this precise:
            `allow_lists: {"included_domain_tlds": []}` IS a change (it withdraws the free domain from
            every TLD), while `allow_lists: {}` is not.

            ⛔ `limits` is optional, which it was NOT before #1739: it was required and non-empty, so
            changing only a price was impossible even though that is the owner's standing ruling for
            this console. Worse, the workaround corrupted the plan — restating an unrelated quota
            MATERIALISES it onto the new version as an override, severing the plan's inheritance from
            its product line's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPlanDetail | Error
    """

    return (
        await asyncio_detailed(
            code=code,
            client=client,
            body=body,
        )
    ).parsed
