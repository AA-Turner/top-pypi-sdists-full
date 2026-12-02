from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_invite import AgencyBoardInvite
from ...models.agency_board_invite_create import AgencyBoardInviteCreate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    *,
    body: AgencyBoardInviteCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agency/boards/{board_id}/invites".format(
            board_id=quote(str(board_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardInvite | Error | None:
    if response.status_code == 201:
        response_201 = AgencyBoardInvite.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardInvite | Error]:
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
    body: AgencyBoardInviteCreate,
) -> Response[AgencyBoardInvite | Error]:
    """Mint a copy-paste link to this board.

     Returns a link you can paste into anything — a chat, an email you write yourself, a document. **No
    email is sent by us**, which is the point.

    A `viewer` link is read-only and needs **no Zinn® account**: whoever opens it sees exactly what the
    client sees, and can write nothing. Any other role seats the person on the board and therefore
    requires them to sign in first.

    ⛔ `token` appears in **this response only**. It cannot be read back later.

    ⛔ For a seat-bearing role this refuses unless the caller could grant that seat's organisation role
    themselves. The check has to happen here rather than at redemption, because by then the person
    redeeming is a stranger and there is no principal whose privileges could bound the grant.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardInviteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInvite | Error]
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
    body: AgencyBoardInviteCreate,
) -> AgencyBoardInvite | Error | None:
    """Mint a copy-paste link to this board.

     Returns a link you can paste into anything — a chat, an email you write yourself, a document. **No
    email is sent by us**, which is the point.

    A `viewer` link is read-only and needs **no Zinn® account**: whoever opens it sees exactly what the
    client sees, and can write nothing. Any other role seats the person on the board and therefore
    requires them to sign in first.

    ⛔ `token` appears in **this response only**. It cannot be read back later.

    ⛔ For a seat-bearing role this refuses unless the caller could grant that seat's organisation role
    themselves. The check has to happen here rather than at redemption, because by then the person
    redeeming is a stranger and there is no principal whose privileges could bound the grant.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardInviteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInvite | Error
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
    body: AgencyBoardInviteCreate,
) -> Response[AgencyBoardInvite | Error]:
    """Mint a copy-paste link to this board.

     Returns a link you can paste into anything — a chat, an email you write yourself, a document. **No
    email is sent by us**, which is the point.

    A `viewer` link is read-only and needs **no Zinn® account**: whoever opens it sees exactly what the
    client sees, and can write nothing. Any other role seats the person on the board and therefore
    requires them to sign in first.

    ⛔ `token` appears in **this response only**. It cannot be read back later.

    ⛔ For a seat-bearing role this refuses unless the caller could grant that seat's organisation role
    themselves. The check has to happen here rather than at redemption, because by then the person
    redeeming is a stranger and there is no principal whose privileges could bound the grant.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardInviteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInvite | Error]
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
    body: AgencyBoardInviteCreate,
) -> AgencyBoardInvite | Error | None:
    """Mint a copy-paste link to this board.

     Returns a link you can paste into anything — a chat, an email you write yourself, a document. **No
    email is sent by us**, which is the point.

    A `viewer` link is read-only and needs **no Zinn® account**: whoever opens it sees exactly what the
    client sees, and can write nothing. Any other role seats the person on the board and therefore
    requires them to sign in first.

    ⛔ `token` appears in **this response only**. It cannot be read back later.

    ⛔ For a seat-bearing role this refuses unless the caller could grant that seat's organisation role
    themselves. The check has to happen here rather than at redemption, because by then the person
    redeeming is a stranger and there is no principal whose privileges could bound the grant.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AgencyBoardInviteCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInvite | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            client=client,
            body=body,
        )
    ).parsed
