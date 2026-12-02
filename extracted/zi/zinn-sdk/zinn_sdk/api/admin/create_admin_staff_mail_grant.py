from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_staff_mail_grant_create import AdminStaffMailGrantCreate
from ...models.admin_staff_mail_grant_envelope import AdminStaffMailGrantEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminStaffMailGrantCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/mail-grant".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminStaffMailGrantEnvelope | Error | None:
    if response.status_code == 201:
        response_201 = AdminStaffMailGrantEnvelope.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[AdminStaffMailGrantEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffMailGrantCreate,
) -> Response[AdminStaffMailGrantEnvelope | Error]:
    """Include mail, on the house, in an account staff arranged.

     A staff-arranged mail entitlement (docs/1104 §7): for an account on a custom plan with no plan
    subscription (billed by an ad-hoc charge), staff include mail explicitly — `mailboxes_per_domain`
    (1–25, default 10) mailboxes of `box_gb` (1–50, default 10) GB on every domain of the account,
    registered or connected; forwarders and a catch-all as on any plan. It becomes the account's mail
    allowance with source `staff_arranged` (a plan that includes mail still wins), and the limits mail
    services already captured are raised to it. It never charges and nothing in billing reads it.
    Refused (`422`) without a live staff move access from the caller's staff org into the account,
    outside the bounds, or while one is already open. It outlives the move access and ends only when
    revoked. Audit-logged (`mail.staff_grant.granted`). Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffMailGrantCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffMailGrantEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffMailGrantCreate,
) -> AdminStaffMailGrantEnvelope | Error | None:
    """Include mail, on the house, in an account staff arranged.

     A staff-arranged mail entitlement (docs/1104 §7): for an account on a custom plan with no plan
    subscription (billed by an ad-hoc charge), staff include mail explicitly — `mailboxes_per_domain`
    (1–25, default 10) mailboxes of `box_gb` (1–50, default 10) GB on every domain of the account,
    registered or connected; forwarders and a catch-all as on any plan. It becomes the account's mail
    allowance with source `staff_arranged` (a plan that includes mail still wins), and the limits mail
    services already captured are raised to it. It never charges and nothing in billing reads it.
    Refused (`422`) without a live staff move access from the caller's staff org into the account,
    outside the bounds, or while one is already open. It outlives the move access and ends only when
    revoked. Audit-logged (`mail.staff_grant.granted`). Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffMailGrantCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffMailGrantEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffMailGrantCreate,
) -> Response[AdminStaffMailGrantEnvelope | Error]:
    """Include mail, on the house, in an account staff arranged.

     A staff-arranged mail entitlement (docs/1104 §7): for an account on a custom plan with no plan
    subscription (billed by an ad-hoc charge), staff include mail explicitly — `mailboxes_per_domain`
    (1–25, default 10) mailboxes of `box_gb` (1–50, default 10) GB on every domain of the account,
    registered or connected; forwarders and a catch-all as on any plan. It becomes the account's mail
    allowance with source `staff_arranged` (a plan that includes mail still wins), and the limits mail
    services already captured are raised to it. It never charges and nothing in billing reads it.
    Refused (`422`) without a live staff move access from the caller's staff org into the account,
    outside the bounds, or while one is already open. It outlives the move access and ends only when
    revoked. Audit-logged (`mail.staff_grant.granted`). Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffMailGrantCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffMailGrantEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffMailGrantCreate,
) -> AdminStaffMailGrantEnvelope | Error | None:
    """Include mail, on the house, in an account staff arranged.

     A staff-arranged mail entitlement (docs/1104 §7): for an account on a custom plan with no plan
    subscription (billed by an ad-hoc charge), staff include mail explicitly — `mailboxes_per_domain`
    (1–25, default 10) mailboxes of `box_gb` (1–50, default 10) GB on every domain of the account,
    registered or connected; forwarders and a catch-all as on any plan. It becomes the account's mail
    allowance with source `staff_arranged` (a plan that includes mail still wins), and the limits mail
    services already captured are raised to it. It never charges and nothing in billing reads it.
    Refused (`422`) without a live staff move access from the caller's staff org into the account,
    outside the bounds, or while one is already open. It outlives the move access and ends only when
    revoked. Audit-logged (`mail.staff_grant.granted`). Requires the staff key
    `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffMailGrantCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffMailGrantEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
