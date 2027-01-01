from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conversation_member import ConversationMember
from ...models.conversation_member_change import ConversationMemberChange
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.precondition_failed import PreconditionFailed
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    id: str,
    user_id: str,
    *,
    body: ConversationMemberChange,
    if_match: str | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(if_match, Unset):
        headers["If-Match"] = if_match

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/conversations/{id}/members/{user_id}".format(
            id=quote(str(id), safe=""),
            user_id=quote(str(user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = ConversationMember.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 412:
        response_412 = PreconditionFailed.from_dict(response.json())

        return response_412

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationMemberChange,
    if_match: str | Unset = UNSET,
) -> Response[
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    """Makes a person of the workspace a member of the conversation at `level`,
    or changes their level (200 either way: its live event says which): its
    creator's alone, whatever their scopes. A member reads its record,
    follows it and reads its agent's todo list, nothing more. 400 for its
    creator and for anyone who is no person of the workspace. With
    `If-Match`, only if the member is still at that version (412 otherwise,
    and for no member).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        user_id (str): A person's ID: their Clerk user's, `user_…`.
        if_match (str | Unset):
        body (ConversationMemberChange): A membership to create or change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationMember | Forbidden | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        user_id=user_id,
        body=body,
        if_match=if_match,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationMemberChange,
    if_match: str | Unset = UNSET,
) -> (
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    """Makes a person of the workspace a member of the conversation at `level`,
    or changes their level (200 either way: its live event says which): its
    creator's alone, whatever their scopes. A member reads its record,
    follows it and reads its agent's todo list, nothing more. 400 for its
    creator and for anyone who is no person of the workspace. With
    `If-Match`, only if the member is still at that version (412 otherwise,
    and for no member).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        user_id (str): A person's ID: their Clerk user's, `user_…`.
        if_match (str | Unset):
        body (ConversationMemberChange): A membership to create or change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationMember | Forbidden | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        user_id=user_id,
        client=client,
        body=body,
        if_match=if_match,
    ).parsed


async def asyncio_detailed(
    id: str,
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationMemberChange,
    if_match: str | Unset = UNSET,
) -> Response[
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
]:
    """Makes a person of the workspace a member of the conversation at `level`,
    or changes their level (200 either way: its live event says which): its
    creator's alone, whatever their scopes. A member reads its record,
    follows it and reads its agent's todo list, nothing more. 400 for its
    creator and for anyone who is no person of the workspace. With
    `If-Match`, only if the member is still at that version (412 otherwise,
    and for no member).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        user_id (str): A person's ID: their Clerk user's, `user_…`.
        if_match (str | Unset):
        body (ConversationMemberChange): A membership to create or change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationMember | Forbidden | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        user_id=user_id,
        body=body,
        if_match=if_match,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationMemberChange,
    if_match: str | Unset = UNSET,
) -> (
    ConversationMember
    | Forbidden
    | InvalidRequest
    | NotFound
    | PreconditionFailed
    | ServerError
    | Unauthorized
    | None
):
    """Makes a person of the workspace a member of the conversation at `level`,
    or changes their level (200 either way: its live event says which): its
    creator's alone, whatever their scopes. A member reads its record,
    follows it and reads its agent's todo list, nothing more. 400 for its
    creator and for anyone who is no person of the workspace. With
    `If-Match`, only if the member is still at that version (412 otherwise,
    and for no member).

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        user_id (str): A person's ID: their Clerk user's, `user_…`.
        if_match (str | Unset):
        body (ConversationMemberChange): A membership to create or change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationMember | Forbidden | InvalidRequest | NotFound | PreconditionFailed | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            user_id=user_id,
            client=client,
            body=body,
            if_match=if_match,
        )
    ).parsed
