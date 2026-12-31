from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.invitation import Invitation
from ...models.invitation_create import InvitationCreate
from ...types import Response


def _get_kwargs(
    *,
    body: InvitationCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/members/invitations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Invitation | None:
    if response.status_code == 201:
        response_201 = Invitation.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | Invitation]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InvitationCreate,
) -> Response[Error | Invitation]:
    """Invite an email to join an organization with a role.

     Invites an **email** (the person need not exist yet — users are Keycloak subjects) to join with a
    role. The role is validated to be one the inviter is themselves permitted to grant: a role holding
    any permission the inviter lacks in that organization is refused (422), so `members.invite` is not a
    ladder to owner. An API key gives a role only while the person who made it still holds every
    permission in that role, and some roles are given only by a signed-in person (403). A re-invite of
    the same email refreshes the pending invite. Emits `member.invited` so the invitation email is sent.
    Requires `members.invite` in the target org. An address on a domain that never receives mail — the
    RFC 2606 / RFC 6761 reserved `example.com`, `example.net`, `example.org` (and their subdomains), any
    `.test`, `.invalid`, `.localhost` or `.example` name, or a single-label domain — is refused with
    `400` `INVITE_EMAIL_UNDELIVERABLE` before anything is written: no invitation, no invitation email
    and no sign-in identity are created for it.

    Args:
        body (InvitationCreate): Invite an email to a role. The role must be one the inviter may
            grant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Invitation]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: InvitationCreate,
) -> Error | Invitation | None:
    """Invite an email to join an organization with a role.

     Invites an **email** (the person need not exist yet — users are Keycloak subjects) to join with a
    role. The role is validated to be one the inviter is themselves permitted to grant: a role holding
    any permission the inviter lacks in that organization is refused (422), so `members.invite` is not a
    ladder to owner. An API key gives a role only while the person who made it still holds every
    permission in that role, and some roles are given only by a signed-in person (403). A re-invite of
    the same email refreshes the pending invite. Emits `member.invited` so the invitation email is sent.
    Requires `members.invite` in the target org. An address on a domain that never receives mail — the
    RFC 2606 / RFC 6761 reserved `example.com`, `example.net`, `example.org` (and their subdomains), any
    `.test`, `.invalid`, `.localhost` or `.example` name, or a single-label domain — is refused with
    `400` `INVITE_EMAIL_UNDELIVERABLE` before anything is written: no invitation, no invitation email
    and no sign-in identity are created for it.

    Args:
        body (InvitationCreate): Invite an email to a role. The role must be one the inviter may
            grant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Invitation
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InvitationCreate,
) -> Response[Error | Invitation]:
    """Invite an email to join an organization with a role.

     Invites an **email** (the person need not exist yet — users are Keycloak subjects) to join with a
    role. The role is validated to be one the inviter is themselves permitted to grant: a role holding
    any permission the inviter lacks in that organization is refused (422), so `members.invite` is not a
    ladder to owner. An API key gives a role only while the person who made it still holds every
    permission in that role, and some roles are given only by a signed-in person (403). A re-invite of
    the same email refreshes the pending invite. Emits `member.invited` so the invitation email is sent.
    Requires `members.invite` in the target org. An address on a domain that never receives mail — the
    RFC 2606 / RFC 6761 reserved `example.com`, `example.net`, `example.org` (and their subdomains), any
    `.test`, `.invalid`, `.localhost` or `.example` name, or a single-label domain — is refused with
    `400` `INVITE_EMAIL_UNDELIVERABLE` before anything is written: no invitation, no invitation email
    and no sign-in identity are created for it.

    Args:
        body (InvitationCreate): Invite an email to a role. The role must be one the inviter may
            grant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Invitation]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: InvitationCreate,
) -> Error | Invitation | None:
    """Invite an email to join an organization with a role.

     Invites an **email** (the person need not exist yet — users are Keycloak subjects) to join with a
    role. The role is validated to be one the inviter is themselves permitted to grant: a role holding
    any permission the inviter lacks in that organization is refused (422), so `members.invite` is not a
    ladder to owner. An API key gives a role only while the person who made it still holds every
    permission in that role, and some roles are given only by a signed-in person (403). A re-invite of
    the same email refreshes the pending invite. Emits `member.invited` so the invitation email is sent.
    Requires `members.invite` in the target org. An address on a domain that never receives mail — the
    RFC 2606 / RFC 6761 reserved `example.com`, `example.net`, `example.org` (and their subdomains), any
    `.test`, `.invalid`, `.localhost` or `.example` name, or a single-label domain — is refused with
    `400` `INVITE_EMAIL_UNDELIVERABLE` before anything is written: no invitation, no invitation email
    and no sign-in identity are created for it.

    Args:
        body (InvitationCreate): Invite an email to a role. The role must be one the inviter may
            grant.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Invitation
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
