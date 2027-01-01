from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.grant import Grant
from ...models.invalid_request import InvalidRequest
from ...models.new_grant import NewGrant
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: NewGrant,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/grants",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 201:
        response_201 = Grant.from_dict(response.json())

        return response_201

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
) -> Response[Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: NewGrant,
) -> Response[Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Creates a grant from the caller to the service calling for them: only a registered service does,
    with its caller's forwarded credentials (spec §6.1). The caller is the subject, the service (or
    the agent it runs) the actor. A direct call is refused.

    When the caller's session came from a grant, the new one is narrower: its actions, audience and
    end are within that grant's (`parent`), and it must list actions when that grant does. It lasts at
    most an hour, its actor is the service itself, and its own sessions create none.

    Args:
        body (NewGrant): A grant to create. Its subject and org come from the forwarded
            credentials; its actor is the
            calling service unless it names an agent it runs.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized]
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
    body: NewGrant,
) -> Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Creates a grant from the caller to the service calling for them: only a registered service does,
    with its caller's forwarded credentials (spec §6.1). The caller is the subject, the service (or
    the agent it runs) the actor. A direct call is refused.

    When the caller's session came from a grant, the new one is narrower: its actions, audience and
    end are within that grant's (`parent`), and it must list actions when that grant does. It lasts at
    most an hour, its actor is the service itself, and its own sessions create none.

    Args:
        body (NewGrant): A grant to create. Its subject and org come from the forwarded
            credentials; its actor is the
            calling service unless it names an agent it runs.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: NewGrant,
) -> Response[Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized]:
    """Creates a grant from the caller to the service calling for them: only a registered service does,
    with its caller's forwarded credentials (spec §6.1). The caller is the subject, the service (or
    the agent it runs) the actor. A direct call is refused.

    When the caller's session came from a grant, the new one is narrower: its actions, audience and
    end are within that grant's (`parent`), and it must list actions when that grant does. It lasts at
    most an hour, its actor is the service itself, and its own sessions create none.

    Args:
        body (NewGrant): A grant to create. Its subject and org come from the forwarded
            credentials; its actor is the
            calling service unless it names an agent it runs.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: NewGrant,
) -> Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Creates a grant from the caller to the service calling for them: only a registered service does,
    with its caller's forwarded credentials (spec §6.1). The caller is the subject, the service (or
    the agent it runs) the actor. A direct call is refused.

    When the caller's session came from a grant, the new one is narrower: its actions, audience and
    end are within that grant's (`parent`), and it must list actions when that grant does. It lasts at
    most an hour, its actor is the service itself, and its own sessions create none.

    Args:
        body (NewGrant): A grant to create. Its subject and org come from the forwarded
            credentials; its actor is the
            calling service unless it names an agent it runs.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | Grant | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
