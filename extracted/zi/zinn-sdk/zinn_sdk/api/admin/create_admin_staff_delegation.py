from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_staff_delegation_create import AdminStaffDelegationCreate
from ...models.admin_staff_delegation_envelope import AdminStaffDelegationEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    *,
    body: AdminStaffDelegationCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/staff-delegations".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminStaffDelegationEnvelope | Error | None:
    if response.status_code == 201:
        response_201 = AdminStaffDelegationEnvelope.from_dict(response.json())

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
) -> Response[AdminStaffDelegationEnvelope | Error]:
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
    body: AdminStaffDelegationCreate,
) -> Response[AdminStaffDelegationEnvelope | Error]:
    """Give the caller's staff org move access to a member-less root account staff opened.

     A staff-arranged delegation (docs/1104 §7): while it is active, members of the caller's staff org
    may call the ordinary customer endpoints for this ONE org by sending `X-Zinn-Org: <orgId>` (and
    `org_id` where the endpoint takes it) — with a fixed move key set (`billing.entitlement.manage`,
    `billing.view`, `sites.view`, `sites.create`, `sites.restart`, `sites.delete`, `mail.view`,
    `mail.manage`, `domains.dns.manage`), each only if their own staff role holds it; never
    `billing.payment.manage`. It ends when it expires (default 30 days, max 90), when revoked, or
    automatically when the account gains its first member (the invited owner accepts). Refused (`422`)
    for an account that staff did not open, a child org, an account with members, or while one is
    already open. Every unsafe request through it is audit-logged (`staff_delegation.request`) with the
    staff actor. Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffDelegationEnvelope | Error]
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
    body: AdminStaffDelegationCreate,
) -> AdminStaffDelegationEnvelope | Error | None:
    """Give the caller's staff org move access to a member-less root account staff opened.

     A staff-arranged delegation (docs/1104 §7): while it is active, members of the caller's staff org
    may call the ordinary customer endpoints for this ONE org by sending `X-Zinn-Org: <orgId>` (and
    `org_id` where the endpoint takes it) — with a fixed move key set (`billing.entitlement.manage`,
    `billing.view`, `sites.view`, `sites.create`, `sites.restart`, `sites.delete`, `mail.view`,
    `mail.manage`, `domains.dns.manage`), each only if their own staff role holds it; never
    `billing.payment.manage`. It ends when it expires (default 30 days, max 90), when revoked, or
    automatically when the account gains its first member (the invited owner accepts). Refused (`422`)
    for an account that staff did not open, a child org, an account with members, or while one is
    already open. Every unsafe request through it is audit-logged (`staff_delegation.request`) with the
    staff actor. Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffDelegationEnvelope | Error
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
    body: AdminStaffDelegationCreate,
) -> Response[AdminStaffDelegationEnvelope | Error]:
    """Give the caller's staff org move access to a member-less root account staff opened.

     A staff-arranged delegation (docs/1104 §7): while it is active, members of the caller's staff org
    may call the ordinary customer endpoints for this ONE org by sending `X-Zinn-Org: <orgId>` (and
    `org_id` where the endpoint takes it) — with a fixed move key set (`billing.entitlement.manage`,
    `billing.view`, `sites.view`, `sites.create`, `sites.restart`, `sites.delete`, `mail.view`,
    `mail.manage`, `domains.dns.manage`), each only if their own staff role holds it; never
    `billing.payment.manage`. It ends when it expires (default 30 days, max 90), when revoked, or
    automatically when the account gains its first member (the invited owner accepts). Refused (`422`)
    for an account that staff did not open, a child org, an account with members, or while one is
    already open. Every unsafe request through it is audit-logged (`staff_delegation.request`) with the
    staff actor. Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffDelegationEnvelope | Error]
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
    body: AdminStaffDelegationCreate,
) -> AdminStaffDelegationEnvelope | Error | None:
    """Give the caller's staff org move access to a member-less root account staff opened.

     A staff-arranged delegation (docs/1104 §7): while it is active, members of the caller's staff org
    may call the ordinary customer endpoints for this ONE org by sending `X-Zinn-Org: <orgId>` (and
    `org_id` where the endpoint takes it) — with a fixed move key set (`billing.entitlement.manage`,
    `billing.view`, `sites.view`, `sites.create`, `sites.restart`, `sites.delete`, `mail.view`,
    `mail.manage`, `domains.dns.manage`), each only if their own staff role holds it; never
    `billing.payment.manage`. It ends when it expires (default 30 days, max 90), when revoked, or
    automatically when the account gains its first member (the invited owner accepts). Refused (`422`)
    for an account that staff did not open, a child org, an account with members, or while one is
    already open. Every unsafe request through it is audit-logged (`staff_delegation.request`) with the
    staff actor. Requires the staff key `billing.entitlement.manage` granted through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffDelegationEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
            body=body,
        )
    ).parsed
