from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conversation_resource_list import ConversationResourceList
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/conversations/{id}/resources".format(
            id=quote(str(id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    ConversationResourceList
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    if response.status_code == 200:
        response_200 = ConversationResourceList.from_dict(response.json())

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
    ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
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
) -> Response[
    ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Lists the conversation's open resources, each read again from the
    metagraph as the caller: one the caller no longer sees is closed, one
    opened `write` whose access dropped to `read` becomes `read`; each such
    change is in `changes`, once. A metagraph that refuses the read itself
    fails the list (403) and changes nothing.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    ConversationResourceList
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Lists the conversation's open resources, each read again from the
    metagraph as the caller: one the caller no longer sees is closed, one
    opened `write` whose access dropped to `read` becomes `read`; each such
    change is in `changes`, once. A metagraph that refuses the read itself
    fails the list (403) and changes nothing.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        id=id,
        client=client,
    ).parsed


async def asyncio_detailed(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[
    ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Lists the conversation's open resources, each read again from the
    metagraph as the caller: one the caller no longer sees is closed, one
    opened `write` whose access dropped to `read` becomes `read`; each such
    change is in `changes`, once. A metagraph that refuses the read itself
    fails the list (403) and changes nothing.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        id=id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    id: str,
    *,
    client: AuthenticatedClient | Client,
) -> (
    ConversationResourceList
    | Forbidden
    | InvalidRequest
    | NotFound
    | ServerError
    | Unauthorized
    | None
):
    """Lists the conversation's open resources, each read again from the
    metagraph as the caller: one the caller no longer sees is closed, one
    opened `write` whose access dropped to `read` becomes `read`; each such
    change is in `changes`, once. A metagraph that refuses the read itself
    fails the list (403) and changes nothing.

    Args:
        id (str): A conversation's ID: `cnv_` and a UUIDv7, which orders IDs by creation.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationResourceList | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            id=id,
            client=client,
        )
    ).parsed
