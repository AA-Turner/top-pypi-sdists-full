from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.recipient_list import RecipientList
from ...models.scope_level import ScopeLevel
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    service: str | Unset = UNSET,
    level: ScopeLevel | Unset = UNSET,
    users: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["service"] = service

    json_level: str | Unset = UNSET
    if not isinstance(level, Unset):
        json_level = level.value

    params["level"] = json_level

    params["users"] = users

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/workspace/recipients",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = RecipientList.from_dict(response.json())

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

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    level: ScopeLevel | Unset = UNSET,
    users: str | Unset = UNSET,
) -> Response[Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized]:
    """The recipients of a notification in the session's workspace, for
    notifications' machines only, each on its own in the workspace its
    session names (`machine-notifications.cedar`), never for a person, a key
    or another service. Exactly one of: `service`, the members holding any
    scope of that service (a workspace-wide audience), or only its `level`;
    `users`, those of the people named who are members (a user-specific one).
    Answered whole
    (docs/adr/0001); notifications keeps it an hour.

    Args:
        service (str | Unset): A registered service's name: `campaigns`.
        level (ScopeLevel | Unset): What a scope lets do with a service: `<service>:<level>`.
        users (str | Unset): People's IDs, separated by commas: at most 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        service=service,
        level=level,
        users=users,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    level: ScopeLevel | Unset = UNSET,
    users: str | Unset = UNSET,
) -> Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized | None:
    """The recipients of a notification in the session's workspace, for
    notifications' machines only, each on its own in the workspace its
    session names (`machine-notifications.cedar`), never for a person, a key
    or another service. Exactly one of: `service`, the members holding any
    scope of that service (a workspace-wide audience), or only its `level`;
    `users`, those of the people named who are members (a user-specific one).
    Answered whole
    (docs/adr/0001); notifications keeps it an hour.

    Args:
        service (str | Unset): A registered service's name: `campaigns`.
        level (ScopeLevel | Unset): What a scope lets do with a service: `<service>:<level>`.
        users (str | Unset): People's IDs, separated by commas: at most 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        service=service,
        level=level,
        users=users,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    level: ScopeLevel | Unset = UNSET,
    users: str | Unset = UNSET,
) -> Response[Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized]:
    """The recipients of a notification in the session's workspace, for
    notifications' machines only, each on its own in the workspace its
    session names (`machine-notifications.cedar`), never for a person, a key
    or another service. Exactly one of: `service`, the members holding any
    scope of that service (a workspace-wide audience), or only its `level`;
    `users`, those of the people named who are members (a user-specific one).
    Answered whole
    (docs/adr/0001); notifications keeps it an hour.

    Args:
        service (str | Unset): A registered service's name: `campaigns`.
        level (ScopeLevel | Unset): What a scope lets do with a service: `<service>:<level>`.
        users (str | Unset): People's IDs, separated by commas: at most 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        service=service,
        level=level,
        users=users,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    service: str | Unset = UNSET,
    level: ScopeLevel | Unset = UNSET,
    users: str | Unset = UNSET,
) -> Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized | None:
    """The recipients of a notification in the session's workspace, for
    notifications' machines only, each on its own in the workspace its
    session names (`machine-notifications.cedar`), never for a person, a key
    or another service. Exactly one of: `service`, the members holding any
    scope of that service (a workspace-wide audience), or only its `level`;
    `users`, those of the people named who are members (a user-specific one).
    Answered whole
    (docs/adr/0001); notifications keeps it an hour.

    Args:
        service (str | Unset): A registered service's name: `campaigns`.
        level (ScopeLevel | Unset): What a scope lets do with a service: `<service>:<level>`.
        users (str | Unset): People's IDs, separated by commas: at most 100.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | RecipientList | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            service=service,
            level=level,
            users=users,
        )
    ).parsed
