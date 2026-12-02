from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_staff_delegation_envelope import AdminStaffDelegationEnvelope
from ...models.admin_staff_delegation_renew import AdminStaffDelegationRenew
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id: UUID,
    delegation_id: UUID,
    *,
    body: AdminStaffDelegationRenew | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/customers/{org_id}/staff-delegations/{delegation_id}/renew".format(
            org_id=quote(str(org_id), safe=""),
            delegation_id=quote(str(delegation_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminStaffDelegationEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminStaffDelegationEnvelope.from_dict(response.json())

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
) -> Response[AdminStaffDelegationEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    delegation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffDelegationRenew | Unset = UNSET,
) -> Response[AdminStaffDelegationEnvelope | Error]:
    """Extend open move access to `days` from now (max 90).

     Works on an active or expired delegation; refused (`422`) once it was revoked or ended, or when the
    account now has members. Audit-logged. Requires the staff key `billing.entitlement.manage` granted
    through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delegation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationRenew | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffDelegationEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        delegation_id=delegation_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    delegation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffDelegationRenew | Unset = UNSET,
) -> AdminStaffDelegationEnvelope | Error | None:
    """Extend open move access to `days` from now (max 90).

     Works on an active or expired delegation; refused (`422`) once it was revoked or ended, or when the
    account now has members. Audit-logged. Requires the staff key `billing.entitlement.manage` granted
    through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delegation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationRenew | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffDelegationEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        delegation_id=delegation_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    delegation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffDelegationRenew | Unset = UNSET,
) -> Response[AdminStaffDelegationEnvelope | Error]:
    """Extend open move access to `days` from now (max 90).

     Works on an active or expired delegation; refused (`422`) once it was revoked or ended, or when the
    account now has members. Audit-logged. Requires the staff key `billing.entitlement.manage` granted
    through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delegation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationRenew | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminStaffDelegationEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        delegation_id=delegation_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    delegation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminStaffDelegationRenew | Unset = UNSET,
) -> AdminStaffDelegationEnvelope | Error | None:
    """Extend open move access to `days` from now (max 90).

     Works on an active or expired delegation; refused (`422`) once it was revoked or ended, or when the
    account now has members. Audit-logged. Requires the staff key `billing.entitlement.manage` granted
    through a staff org.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        delegation_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdminStaffDelegationRenew | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminStaffDelegationEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            delegation_id=delegation_id,
            client=client,
            body=body,
        )
    ).parsed
