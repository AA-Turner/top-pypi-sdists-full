from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_allowance_override_request import SiteAllowanceOverrideRequest
from ...models.site_allowances import SiteAllowances
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteAllowanceOverrideRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/sites/{site_id}/allowances".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteAllowances | None:
    if response.status_code == 200:
        response_200 = SiteAllowances.from_dict(response.json())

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
) -> Response[Error | SiteAllowances]:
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
    body: SiteAllowanceOverrideRequest,
) -> Response[Error | SiteAllowances]:
    """Override one site's allowances (staff, free, audit-logged).

     ⚖️ **Free, with a mandatory reason** (owner decision D4) — the same shape as the existing staff
    comp. An override that quietly changed what is charged at renewal is how a support gesture becomes
    an invoice dispute; a chargeable variant would be an add-on, which is a different product.

    ⛔ **An absent key and an explicit `null` are different states and both are meaningful.** Absent
    means *"leave that allowance as it is"*; `null` means *"stop overriding it"*. Collapsing them would
    let a staff member raising disk silently clear a file allowance they never mentioned — and because
    the same resolution feeds the `setquota` the box is given, the kernel would then be told to drop a
    ceiling by an edit that never referred to it.

    The new ceiling is pushed to the box on success. If that push fails the override still stands and
    the customer's Storage card reports the difference, because a staff member must not be told their
    change failed when it has already happened.

    `422` on a site whose platform cannot enforce one — refused at the write as well as hidden on the
    screen, so it is a rule rather than a convention a second client could ignore. Audit-logged with the
    value **before** and after. Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAllowanceOverrideRequest): ⛔ **An absent key and an explicit `null` are
            different states and both are meaningful**: absent means *leave that allowance as it is*,
            `null` means *stop overriding it*. At least one allowance must be named — to remove the
            override entirely, `DELETE` the resource instead.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAllowances]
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
    body: SiteAllowanceOverrideRequest,
) -> Error | SiteAllowances | None:
    """Override one site's allowances (staff, free, audit-logged).

     ⚖️ **Free, with a mandatory reason** (owner decision D4) — the same shape as the existing staff
    comp. An override that quietly changed what is charged at renewal is how a support gesture becomes
    an invoice dispute; a chargeable variant would be an add-on, which is a different product.

    ⛔ **An absent key and an explicit `null` are different states and both are meaningful.** Absent
    means *"leave that allowance as it is"*; `null` means *"stop overriding it"*. Collapsing them would
    let a staff member raising disk silently clear a file allowance they never mentioned — and because
    the same resolution feeds the `setquota` the box is given, the kernel would then be told to drop a
    ceiling by an edit that never referred to it.

    The new ceiling is pushed to the box on success. If that push fails the override still stands and
    the customer's Storage card reports the difference, because a staff member must not be told their
    change failed when it has already happened.

    `422` on a site whose platform cannot enforce one — refused at the write as well as hidden on the
    screen, so it is a rule rather than a convention a second client could ignore. Audit-logged with the
    value **before** and after. Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAllowanceOverrideRequest): ⛔ **An absent key and an explicit `null` are
            different states and both are meaningful**: absent means *leave that allowance as it is*,
            `null` means *stop overriding it*. At least one allowance must be named — to remove the
            override entirely, `DELETE` the resource instead.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAllowances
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
    body: SiteAllowanceOverrideRequest,
) -> Response[Error | SiteAllowances]:
    """Override one site's allowances (staff, free, audit-logged).

     ⚖️ **Free, with a mandatory reason** (owner decision D4) — the same shape as the existing staff
    comp. An override that quietly changed what is charged at renewal is how a support gesture becomes
    an invoice dispute; a chargeable variant would be an add-on, which is a different product.

    ⛔ **An absent key and an explicit `null` are different states and both are meaningful.** Absent
    means *"leave that allowance as it is"*; `null` means *"stop overriding it"*. Collapsing them would
    let a staff member raising disk silently clear a file allowance they never mentioned — and because
    the same resolution feeds the `setquota` the box is given, the kernel would then be told to drop a
    ceiling by an edit that never referred to it.

    The new ceiling is pushed to the box on success. If that push fails the override still stands and
    the customer's Storage card reports the difference, because a staff member must not be told their
    change failed when it has already happened.

    `422` on a site whose platform cannot enforce one — refused at the write as well as hidden on the
    screen, so it is a rule rather than a convention a second client could ignore. Audit-logged with the
    value **before** and after. Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAllowanceOverrideRequest): ⛔ **An absent key and an explicit `null` are
            different states and both are meaningful**: absent means *leave that allowance as it is*,
            `null` means *stop overriding it*. At least one allowance must be named — to remove the
            override entirely, `DELETE` the resource instead.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAllowances]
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
    body: SiteAllowanceOverrideRequest,
) -> Error | SiteAllowances | None:
    """Override one site's allowances (staff, free, audit-logged).

     ⚖️ **Free, with a mandatory reason** (owner decision D4) — the same shape as the existing staff
    comp. An override that quietly changed what is charged at renewal is how a support gesture becomes
    an invoice dispute; a chargeable variant would be an add-on, which is a different product.

    ⛔ **An absent key and an explicit `null` are different states and both are meaningful.** Absent
    means *"leave that allowance as it is"*; `null` means *"stop overriding it"*. Collapsing them would
    let a staff member raising disk silently clear a file allowance they never mentioned — and because
    the same resolution feeds the `setquota` the box is given, the kernel would then be told to drop a
    ceiling by an edit that never referred to it.

    The new ceiling is pushed to the box on success. If that push fails the override still stands and
    the customer's Storage card reports the difference, because a staff member must not be told their
    change failed when it has already happened.

    `422` on a site whose platform cannot enforce one — refused at the write as well as hidden on the
    screen, so it is a rule rather than a convention a second client could ignore. Audit-logged with the
    value **before** and after. Requires staff + `billing.entitlement.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteAllowanceOverrideRequest): ⛔ **An absent key and an explicit `null` are
            different states and both are meaningful**: absent means *leave that allowance as it is*,
            `null` means *stop overriding it*. At least one allowance must be named — to remove the
            override entirely, `DELETE` the resource instead.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAllowances
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
