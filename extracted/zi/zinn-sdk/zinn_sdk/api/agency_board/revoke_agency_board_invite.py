from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_board_invite_revoked import AgencyBoardInviteRevoked
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    board_id: UUID,
    invite_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/agency/boards/{board_id}/invites/{invite_id}".format(
            board_id=quote(str(board_id), safe=""),
            invite_id=quote(str(invite_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyBoardInviteRevoked | Error | None:
    if response.status_code == 200:
        response_200 = AgencyBoardInviteRevoked.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyBoardInviteRevoked | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    board_id: UUID,
    invite_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgencyBoardInviteRevoked | Error]:
    """Revoke a share link, and everybody who joined through it.

     ⛔⛔ **This cascades.** Revoking a link also removes the board seats that link created, and the
    response says how many. That is deliberate and it is what separates revocation from expiry: expiry
    is a door closing, and nobody already inside is turned out; revocation is *"that link went somewhere
    it should not have"*, which a closed door does not answer.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invite_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInviteRevoked | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        invite_id=invite_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    board_id: UUID,
    invite_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgencyBoardInviteRevoked | Error | None:
    """Revoke a share link, and everybody who joined through it.

     ⛔⛔ **This cascades.** Revoking a link also removes the board seats that link created, and the
    response says how many. That is deliberate and it is what separates revocation from expiry: expiry
    is a door closing, and nobody already inside is turned out; revocation is *"that link went somewhere
    it should not have"*, which a closed door does not answer.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invite_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInviteRevoked | Error
    """

    return sync_detailed(
        board_id=board_id,
        invite_id=invite_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    board_id: UUID,
    invite_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgencyBoardInviteRevoked | Error]:
    """Revoke a share link, and everybody who joined through it.

     ⛔⛔ **This cascades.** Revoking a link also removes the board seats that link created, and the
    response says how many. That is deliberate and it is what separates revocation from expiry: expiry
    is a door closing, and nobody already inside is turned out; revocation is *"that link went somewhere
    it should not have"*, which a closed door does not answer.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invite_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyBoardInviteRevoked | Error]
    """

    kwargs = _get_kwargs(
        board_id=board_id,
        invite_id=invite_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    board_id: UUID,
    invite_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AgencyBoardInviteRevoked | Error | None:
    """Revoke a share link, and everybody who joined through it.

     ⛔⛔ **This cascades.** Revoking a link also removes the board seats that link created, and the
    response says how many. That is deliberate and it is what separates revocation from expiry: expiry
    is a door closing, and nobody already inside is turned out; revocation is *"that link went somewhere
    it should not have"*, which a closed door does not answer.

    Args:
        board_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        invite_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyBoardInviteRevoked | Error
    """

    return (
        await asyncio_detailed(
            board_id=board_id,
            invite_id=invite_id,
            client=client,
        )
    ).parsed
