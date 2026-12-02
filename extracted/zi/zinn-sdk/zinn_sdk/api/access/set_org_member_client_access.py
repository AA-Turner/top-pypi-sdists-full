from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.member_client_access import MemberClientAccess
from ...models.member_client_access_change import MemberClientAccessChange
from ...types import Response


def _get_kwargs(
    org_id: UUID,
    user_id: UUID,
    *,
    body: MemberClientAccessChange,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/orgs/{org_id}/members/{user_id}/client-access".format(
            org_id=quote(str(org_id), safe=""),
            user_id=quote(str(user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MemberClientAccess | None:
    if response.status_code == 200:
        response_200 = MemberClientAccess.from_dict(response.json())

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
) -> Response[Error | MemberClientAccess]:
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
    body: MemberClientAccessChange,
) -> Response[Error | MemberClientAccess]:
    """Limit a team member to named client accounts, or lift the limit.

     For a reseller or agency whose team includes contractors (ANS-147). Requires `members.role.assign`
    on the org; a limited member never holds it, so cannot lift their own limit or anyone else's.
    Refusals: **403** for your own access, **409** for an owner (an owner always reaches every client
    account), **400** for an id that is not a client account of this organisation, **404** for a non-
    member. Audit-logged as `member.client_access.changed`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberClientAccessChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MemberClientAccess]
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
    body: MemberClientAccessChange,
) -> Error | MemberClientAccess | None:
    """Limit a team member to named client accounts, or lift the limit.

     For a reseller or agency whose team includes contractors (ANS-147). Requires `members.role.assign`
    on the org; a limited member never holds it, so cannot lift their own limit or anyone else's.
    Refusals: **403** for your own access, **409** for an owner (an owner always reaches every client
    account), **400** for an id that is not a client account of this organisation, **404** for a non-
    member. Audit-logged as `member.client_access.changed`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberClientAccessChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MemberClientAccess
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
    body: MemberClientAccessChange,
) -> Response[Error | MemberClientAccess]:
    """Limit a team member to named client accounts, or lift the limit.

     For a reseller or agency whose team includes contractors (ANS-147). Requires `members.role.assign`
    on the org; a limited member never holds it, so cannot lift their own limit or anyone else's.
    Refusals: **403** for your own access, **409** for an owner (an owner always reaches every client
    account), **400** for an id that is not a client account of this organisation, **404** for a non-
    member. Audit-logged as `member.client_access.changed`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberClientAccessChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MemberClientAccess]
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
    body: MemberClientAccessChange,
) -> Error | MemberClientAccess | None:
    """Limit a team member to named client accounts, or lift the limit.

     For a reseller or agency whose team includes contractors (ANS-147). Requires `members.role.assign`
    on the org; a limited member never holds it, so cannot lift their own limit or anyone else's.
    Refusals: **403** for your own access, **409** for an owner (an owner always reaches every client
    account), **400** for an id that is not a client account of this organisation, **404** for a non-
    member. Audit-logged as `member.client_access.changed`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        user_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MemberClientAccessChange):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MemberClientAccess
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            user_id=user_id,
            client=client,
            body=body,
        )
    ).parsed
