from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.member_role_change import MemberRoleChange
from ...models.org_member import OrgMember
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    user_id: UUID,
    *,
    body: MemberRoleChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/orgs/{org_id}/members/{user_id}".format(
            org_id=quote(str(org_id), safe=""),
            user_id=quote(str(user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | OrgMember | None:
    if response.status_code == 200:
        response_200 = OrgMember.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | OrgMember]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    user_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MemberRoleChange,
) -> Response[Error | OrgMember]:
    """Change a member's role.

     Sets this member's role in the organization. Requires `members.role.assign` **on that org**.

    ⛔ **Replaces** the member's roles with the one given rather than adding to them — a person may hold
    several `Membership` rows, and collapsing them can only ever reduce what they hold, so no path
    through this endpoint escalates by accident.

    Three refusals, and they are the same rules an invitation is held to: **403** if the member holds a
    permission the caller does not (`more_privileged`), **403** if the *role being granted* holds one
    (`role_not_grantable` — this is what stops any holder of the key promoting themselves to `owner`),
    and **409** for the org's last owner (`last_owner`). An unknown role is a **422**, never a 403, so a
    typo is distinguishable from a permission you lack. An API key gives a role only while the person
    who made it still holds every permission in that role, and some roles are given only by a signed-in
    person (403).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberRoleChange): The new role for a member. Replaces every role they hold in this
            org — see `PATCH /v1/orgs/{orgId}/members/{userId}`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMember]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        user_id=user_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    user_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MemberRoleChange,
) -> Error | OrgMember | None:
    """Change a member's role.

     Sets this member's role in the organization. Requires `members.role.assign` **on that org**.

    ⛔ **Replaces** the member's roles with the one given rather than adding to them — a person may hold
    several `Membership` rows, and collapsing them can only ever reduce what they hold, so no path
    through this endpoint escalates by accident.

    Three refusals, and they are the same rules an invitation is held to: **403** if the member holds a
    permission the caller does not (`more_privileged`), **403** if the *role being granted* holds one
    (`role_not_grantable` — this is what stops any holder of the key promoting themselves to `owner`),
    and **409** for the org's last owner (`last_owner`). An unknown role is a **422**, never a 403, so a
    typo is distinguishable from a permission you lack. An API key gives a role only while the person
    who made it still holds every permission in that role, and some roles are given only by a signed-in
    person (403).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberRoleChange): The new role for a member. Replaces every role they hold in this
            org — see `PATCH /v1/orgs/{orgId}/members/{userId}`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMember
    """

    return sync_detailed(
        org_id=org_id,
        user_id=user_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    user_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MemberRoleChange,
) -> Response[Error | OrgMember]:
    """Change a member's role.

     Sets this member's role in the organization. Requires `members.role.assign` **on that org**.

    ⛔ **Replaces** the member's roles with the one given rather than adding to them — a person may hold
    several `Membership` rows, and collapsing them can only ever reduce what they hold, so no path
    through this endpoint escalates by accident.

    Three refusals, and they are the same rules an invitation is held to: **403** if the member holds a
    permission the caller does not (`more_privileged`), **403** if the *role being granted* holds one
    (`role_not_grantable` — this is what stops any holder of the key promoting themselves to `owner`),
    and **409** for the org's last owner (`last_owner`). An unknown role is a **422**, never a 403, so a
    typo is distinguishable from a permission you lack. An API key gives a role only while the person
    who made it still holds every permission in that role, and some roles are given only by a signed-in
    person (403).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberRoleChange): The new role for a member. Replaces every role they hold in this
            org — see `PATCH /v1/orgs/{orgId}/members/{userId}`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrgMember]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        user_id=user_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    user_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MemberRoleChange,
) -> Error | OrgMember | None:
    """Change a member's role.

     Sets this member's role in the organization. Requires `members.role.assign` **on that org**.

    ⛔ **Replaces** the member's roles with the one given rather than adding to them — a person may hold
    several `Membership` rows, and collapsing them can only ever reduce what they hold, so no path
    through this endpoint escalates by accident.

    Three refusals, and they are the same rules an invitation is held to: **403** if the member holds a
    permission the caller does not (`more_privileged`), **403** if the *role being granted* holds one
    (`role_not_grantable` — this is what stops any holder of the key promoting themselves to `owner`),
    and **409** for the org's last owner (`last_owner`). An unknown role is a **422**, never a 403, so a
    typo is distinguishable from a permission you lack. An API key gives a role only while the person
    who made it still holds every permission in that role, and some roles are given only by a signed-in
    person (403).

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberRoleChange): The new role for a member. Replaces every role they hold in this
            org — see `PATCH /v1/orgs/{orgId}/members/{userId}`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrgMember
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            user_id=user_id,
            client=client,
            body=body,
        )
    ).parsed
