from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_invitation_accepted import AgencyBoardInvitationAccepted
from ...models.agency_board_member import AgencyBoardMember
from ...models.agency_board_member_create import AgencyBoardMemberCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: AgencyBoardMemberCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/members".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardInvitationAccepted | AgencyBoardMember | Error | None:
    if response.status_code == 201:
        response_201 = AgencyBoardMember.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = AgencyBoardInvitationAccepted.from_dict(response.json())

        return response_202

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardInvitationAccepted | AgencyBoardMember | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardMemberCreate,
) -> Response[AgencyBoardInvitationAccepted | AgencyBoardMember | Error]:
    """Put somebody on a board, or invite them by email.

     Give `user_id` for somebody who already has an account, or `email` to invite somebody who does not —
    the invitation goes through `tenancy.Invitation` and the person joins on acceptance, authenticated
    by Keycloak with no secret token in the flow.

    ⛔ A `client` seat may only be given to a member of the board's own client organisation, and **no
    seat is written for a pending invite**: a client's authorisation is a live membership of that
    organisation, re-read on every request, so a seat created before acceptance would look like access
    and confer none.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardMemberCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInvitationAccepted | AgencyBoardMember | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardMemberCreate,
) -> AgencyBoardInvitationAccepted | AgencyBoardMember | Error | None:
    """Put somebody on a board, or invite them by email.

     Give `user_id` for somebody who already has an account, or `email` to invite somebody who does not —
    the invitation goes through `tenancy.Invitation` and the person joins on acceptance, authenticated
    by Keycloak with no secret token in the flow.

    ⛔ A `client` seat may only be given to a member of the board's own client organisation, and **no
    seat is written for a pending invite**: a client's authorisation is a live membership of that
    organisation, re-read on every request, so a seat created before acceptance would look like access
    and confer none.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardMemberCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInvitationAccepted | AgencyBoardMember | Error
    """

    return sync_detailed(
        board_id=board_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardMemberCreate,
) -> Response[AgencyBoardInvitationAccepted | AgencyBoardMember | Error]:
    """Put somebody on a board, or invite them by email.

     Give `user_id` for somebody who already has an account, or `email` to invite somebody who does not —
    the invitation goes through `tenancy.Invitation` and the person joins on acceptance, authenticated
    by Keycloak with no secret token in the flow.

    ⛔ A `client` seat may only be given to a member of the board's own client organisation, and **no
    seat is written for a pending invite**: a client's authorisation is a live membership of that
    organisation, re-read on every request, so a seat created before acceptance would look like access
    and confer none.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardMemberCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInvitationAccepted | AgencyBoardMember | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AgencyBoardMemberCreate,
) -> AgencyBoardInvitationAccepted | AgencyBoardMember | Error | None:
    """Put somebody on a board, or invite them by email.

     Give `user_id` for somebody who already has an account, or `email` to invite somebody who does not —
    the invitation goes through `tenancy.Invitation` and the person joins on acceptance, authenticated
    by Keycloak with no secret token in the flow.

    ⛔ A `client` seat may only be given to a member of the board's own client organisation, and **no
    seat is written for a pending invite**: a client's authorisation is a live membership of that
    organisation, re-read on every request, so a seat created before acceptance would look like access
    and confer none.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardMemberCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInvitationAccepted | AgencyBoardMember | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
