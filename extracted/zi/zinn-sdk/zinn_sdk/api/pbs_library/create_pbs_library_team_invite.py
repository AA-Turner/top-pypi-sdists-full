from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_pbs_library_team_invite_body import CreatePbsLibraryTeamInviteBody
from ...models.create_pbs_library_team_invite_response_201 import CreatePbsLibraryTeamInviteResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    team_id: UUID,
    *,
    body: CreatePbsLibraryTeamInviteBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/pbs-library/teams/{team_id}/invites".format(
            team_id=quote(str(team_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreatePbsLibraryTeamInviteResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreatePbsLibraryTeamInviteResponse201.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CreatePbsLibraryTeamInviteResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    team_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CreatePbsLibraryTeamInviteBody | Unset = UNSET,
) -> Response[CreatePbsLibraryTeamInviteResponse201 | Error]:
    """Create a single-use invite code for a team member or client site.

     The code is returned once and stored only as a SHA-256 hash.

    Args:
        team_id (UUID):
        body (CreatePbsLibraryTeamInviteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatePbsLibraryTeamInviteResponse201 | Error]
    """

    kwargs = _get_kwargs(
        team_id=team_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    team_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CreatePbsLibraryTeamInviteBody | Unset = UNSET,
) -> CreatePbsLibraryTeamInviteResponse201 | Error | None:
    """Create a single-use invite code for a team member or client site.

     The code is returned once and stored only as a SHA-256 hash.

    Args:
        team_id (UUID):
        body (CreatePbsLibraryTeamInviteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatePbsLibraryTeamInviteResponse201 | Error
    """

    return sync_detailed(
        team_id=team_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    team_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CreatePbsLibraryTeamInviteBody | Unset = UNSET,
) -> Response[CreatePbsLibraryTeamInviteResponse201 | Error]:
    """Create a single-use invite code for a team member or client site.

     The code is returned once and stored only as a SHA-256 hash.

    Args:
        team_id (UUID):
        body (CreatePbsLibraryTeamInviteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreatePbsLibraryTeamInviteResponse201 | Error]
    """

    kwargs = _get_kwargs(
        team_id=team_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    team_id: UUID,
    *,
    client: AuthenticatedClient,
    body: CreatePbsLibraryTeamInviteBody | Unset = UNSET,
) -> CreatePbsLibraryTeamInviteResponse201 | Error | None:
    """Create a single-use invite code for a team member or client site.

     The code is returned once and stored only as a SHA-256 hash.

    Args:
        team_id (UUID):
        body (CreatePbsLibraryTeamInviteBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreatePbsLibraryTeamInviteResponse201 | Error
    """

    return (
        await asyncio_detailed(
            team_id=team_id,
            client=client,
            body=body,
        )
    ).parsed
