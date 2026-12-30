from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.invitation import Invitation
from ...types import Response


def _get_kwargs(
    invitation_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/members/invitations/{invitation_id}/accept".format(
            invitation_id=quote(str(invitation_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Invitation | None:
    if response.status_code == 200:
        response_200 = Invitation.from_dict(response.json())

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
    invitation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Invitation]:
    """Accept an invitation addressed to your email.

     Accepts an invitation whose email matches the **caller's verified email**, joining the organization
    with the invited role. The email match is the authorization — there is no secret token. Refuses an
    expired, revoked, already-accepted, or wrong-email invitation (422). Idempotent on the resulting
    membership. With a sign-in from a reseller's panel, only that panel's own invitations can be
    accepted, and a person who is not a member there yet needs a sign-in from the last 15 minutes (`403
    STEP_UP_REQUIRED` otherwise).

    Args:
        invitation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Invitation]
    """

    kwargs = _get_kwargs(
        invitation_id=invitation_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    invitation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Invitation | None:
    """Accept an invitation addressed to your email.

     Accepts an invitation whose email matches the **caller's verified email**, joining the organization
    with the invited role. The email match is the authorization — there is no secret token. Refuses an
    expired, revoked, already-accepted, or wrong-email invitation (422). Idempotent on the resulting
    membership. With a sign-in from a reseller's panel, only that panel's own invitations can be
    accepted, and a person who is not a member there yet needs a sign-in from the last 15 minutes (`403
    STEP_UP_REQUIRED` otherwise).

    Args:
        invitation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Invitation
    """

    return sync_detailed(
        invitation_id=invitation_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    invitation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | Invitation]:
    """Accept an invitation addressed to your email.

     Accepts an invitation whose email matches the **caller's verified email**, joining the organization
    with the invited role. The email match is the authorization — there is no secret token. Refuses an
    expired, revoked, already-accepted, or wrong-email invitation (422). Idempotent on the resulting
    membership. With a sign-in from a reseller's panel, only that panel's own invitations can be
    accepted, and a person who is not a member there yet needs a sign-in from the last 15 minutes (`403
    STEP_UP_REQUIRED` otherwise).

    Args:
        invitation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Invitation]
    """

    kwargs = _get_kwargs(
        invitation_id=invitation_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    invitation_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | Invitation | None:
    """Accept an invitation addressed to your email.

     Accepts an invitation whose email matches the **caller's verified email**, joining the organization
    with the invited role. The email match is the authorization — there is no secret token. Refuses an
    expired, revoked, already-accepted, or wrong-email invitation (422). Idempotent on the resulting
    membership. With a sign-in from a reseller's panel, only that panel's own invitations can be
    accepted, and a person who is not a member there yet needs a sign-in from the last 15 minutes (`403
    STEP_UP_REQUIRED` otherwise).

    Args:
        invitation_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Invitation
    """

    return (
        await asyncio_detailed(
            invitation_id=invitation_id,
            client=client,
        )
    ).parsed
