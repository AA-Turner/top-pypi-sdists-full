from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_extra_comp_end_update import AdminExtraCompEndUpdate
from ...models.error import Error
from ...models.staff_extra_purchase import StaffExtraPurchase
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    purchase_id: UUID,
    *,
    body: AdminExtraCompEndUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/customers/{org_id}/extras/{purchase_id}/comp-end".format(
            org_id=quote(str(org_id), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StaffExtraPurchase | None:
    if response.status_code == 200:
        response_200 = StaffExtraPurchase.from_dict(response.json())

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
) -> Response[Error | StaffExtraPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminExtraCompEndUpdate,
) -> Response[Error | StaffExtraPurchase]:
    """Set when a staff comp stops granting (staff, audit-logged).

     A free add-on granted by staff (`grantExtra`) has no renewal charge, so nothing in billing ends it.
    This sets — or clears, with `null` — the moment it stops granting: after `ends_at` the add-on
    unlocks nothing and every sweep that spends vendor money for it skips the account, with no refund or
    manual step. Refused with 409 for a bought purchase (it ends through its renewal) and for a date not
    in the future (ending a comp now is a refund). Audit-logged as `extra.comp_end_set` with the old and
    new dates and the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID):
        body (AdminExtraCompEndUpdate): Set or clear when an existing staff comp stops granting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        purchase_id=purchase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminExtraCompEndUpdate,
) -> Error | StaffExtraPurchase | None:
    """Set when a staff comp stops granting (staff, audit-logged).

     A free add-on granted by staff (`grantExtra`) has no renewal charge, so nothing in billing ends it.
    This sets — or clears, with `null` — the moment it stops granting: after `ends_at` the add-on
    unlocks nothing and every sweep that spends vendor money for it skips the account, with no refund or
    manual step. Refused with 409 for a bought purchase (it ends through its renewal) and for a date not
    in the future (ending a comp now is a refund). Audit-logged as `extra.comp_end_set` with the old and
    new dates and the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID):
        body (AdminExtraCompEndUpdate): Set or clear when an existing staff comp stops granting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return sync_detailed(
        org_id=org_id,
        purchase_id=purchase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminExtraCompEndUpdate,
) -> Response[Error | StaffExtraPurchase]:
    """Set when a staff comp stops granting (staff, audit-logged).

     A free add-on granted by staff (`grantExtra`) has no renewal charge, so nothing in billing ends it.
    This sets — or clears, with `null` — the moment it stops granting: after `ends_at` the add-on
    unlocks nothing and every sweep that spends vendor money for it skips the account, with no refund or
    manual step. Refused with 409 for a bought purchase (it ends through its renewal) and for a date not
    in the future (ending a comp now is a refund). Audit-logged as `extra.comp_end_set` with the old and
    new dates and the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID):
        body (AdminExtraCompEndUpdate): Set or clear when an existing staff comp stops granting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StaffExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        purchase_id=purchase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminExtraCompEndUpdate,
) -> Error | StaffExtraPurchase | None:
    """Set when a staff comp stops granting (staff, audit-logged).

     A free add-on granted by staff (`grantExtra`) has no renewal charge, so nothing in billing ends it.
    This sets — or clears, with `null` — the moment it stops granting: after `ends_at` the add-on
    unlocks nothing and every sweep that spends vendor money for it skips the account, with no refund or
    manual step. Refused with 409 for a bought purchase (it ends through its renewal) and for a date not
    in the future (ending a comp now is a refund). Audit-logged as `extra.comp_end_set` with the old and
    new dates and the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID):
        body (AdminExtraCompEndUpdate): Set or clear when an existing staff comp stops granting.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StaffExtraPurchase
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            purchase_id=purchase_id,
            client=client,
            body=body,
        )
    ).parsed
