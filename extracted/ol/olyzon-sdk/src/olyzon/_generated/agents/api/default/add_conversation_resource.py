from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conversation_resource import ConversationResource
from ...models.conversation_resource_add import ConversationResourceAdd
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
    *,
    body: ConversationResourceAdd,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/conversations/{id}/resources".format(
            id=quote(str(id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None
):
    if response.status_code == 200:
        response_200 = ConversationResource.from_dict(response.json())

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
) -> Response[
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationResourceAdd,
) -> Response[
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Opens a metagraph instance in the conversation, or changes its access:
    404 for an instance the caller does not see, 403 for `write` without
    `write` or `manage` access to it. Its folder, if any,
    is mounted in the conversation's sandbox session by the agent, before its
    next tool call.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ConversationResourceAdd): An instance to open in a conversation, or to open again
            with another access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationResourceAdd,
) -> (
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None
):
    """Opens a metagraph instance in the conversation, or changes its access:
    404 for an instance the caller does not see, 403 for `write` without
    `write` or `manage` access to it. Its folder, if any,
    is mounted in the conversation's sandbox session by the agent, before its
    next tool call.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ConversationResourceAdd): An instance to open in a conversation, or to open again
            with another access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationResourceAdd,
) -> Response[
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Opens a metagraph instance in the conversation, or changes its access:
    404 for an instance the caller does not see, 403 for `write` without
    `write` or `manage` access to it. Its folder, if any,
    is mounted in the conversation's sandbox session by the agent, before its
    next tool call.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ConversationResourceAdd): An instance to open in a conversation, or to open again
            with another access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
    body: ConversationResourceAdd,
) -> (
    ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None
):
    """Opens a metagraph instance in the conversation, or changes its access:
    404 for an instance the caller does not see, 403 for `write` without
    `write` or `manage` access to it. Its folder, if any,
    is mounted in the conversation's sandbox session by the agent, before its
    next tool call.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.
        body (ConversationResourceAdd): An instance to open in a conversation, or to open again
            with another access.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationResource | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
            body=body,
        )
    ).parsed
