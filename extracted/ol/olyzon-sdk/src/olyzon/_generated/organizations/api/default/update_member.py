from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conflict import Conflict
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.member import Member
from ...models.member_changes import MemberChanges
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    user_id: str,
    *,
    body: MemberChanges,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/workspace/members/{user_id}".format(
            user_id=quote(str(user_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = Member.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Conflict.from_dict(response.json())

        return response_409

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
    Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberChanges,
) -> Response[
    Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized
]:
    """Changes a member's role. Demoting the workspace's only admin is refused
    (`409 last_admin`); an admin may demote themselves while another remains.
    What the role allows changes at the member's next exchange: sessions
    already exchanged keep the old one until they expire.

    Args:
        user_id (str): A person's ID: Clerk's user ID.
        body (MemberChanges): A member's new role.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberChanges,
) -> Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized | None:
    """Changes a member's role. Demoting the workspace's only admin is refused
    (`409 last_admin`); an admin may demote themselves while another remains.
    What the role allows changes at the member's next exchange: sessions
    already exchanged keep the old one until they expire.

    Args:
        user_id (str): A person's ID: Clerk's user ID.
        body (MemberChanges): A member's new role.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        user_id=user_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberChanges,
) -> Response[
    Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized
]:
    """Changes a member's role. Demoting the workspace's only admin is refused
    (`409 last_admin`); an admin may demote themselves while another remains.
    What the role allows changes at the member's next exchange: sessions
    already exchanged keep the old one until they expire.

    Args:
        user_id (str): A person's ID: Clerk's user ID.
        body (MemberChanges): A member's new role.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        user_id=user_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    user_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: MemberChanges,
) -> Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized | None:
    """Changes a member's role. Demoting the workspace's only admin is refused
    (`409 last_admin`); an admin may demote themselves while another remains.
    What the role allows changes at the member's next exchange: sessions
    already exchanged keep the old one until they expire.

    Args:
        user_id (str): A person's ID: Clerk's user ID.
        body (MemberChanges): A member's new role.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Conflict | Forbidden | InvalidRequest | Member | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            user_id=user_id,
            client=client,
            body=body,
        )
    ).parsed
