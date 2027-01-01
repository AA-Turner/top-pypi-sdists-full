from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.conversation_page import ConversationPage
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.list_conversations_view import ListConversationsView
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    view: ListConversationsView | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["cursor"] = cursor

    json_view: str | Unset = UNSET
    if not isinstance(view, Unset):
        json_view = view.value

    params["view"] = json_view

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/conversations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    if response.status_code == 200:
        response_200 = ConversationPage.from_dict(response.json())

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
    ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    view: ListConversationsView | Unset = UNSET,
) -> Response[
    ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Lists the conversations the caller created or is a member of, newest
    first, a page at a time: ask for the next one with `nextCursor`, until it
    is absent. `view=mine`: those it created; `view=shared`: those it is a
    member of (none for an org key).

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        view (ListConversationsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        view=view,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    view: ListConversationsView | Unset = UNSET,
) -> ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Lists the conversations the caller created or is a member of, newest
    first, a page at a time: ask for the next one with `nextCursor`, until it
    is absent. `view=mine`: those it created; `view=shared`: those it is a
    member of (none for an org key).

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        view (ListConversationsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return sync_detailed(
        client=client,
        limit=limit,
        cursor=cursor,
        view=view,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    view: ListConversationsView | Unset = UNSET,
) -> Response[
    ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
]:
    """Lists the conversations the caller created or is a member of, newest
    first, a page at a time: ask for the next one with `nextCursor`, until it
    is absent. `view=mine`: those it created; `view=shared`: those it is a
    member of (none for an org key).

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        view (ListConversationsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized]
    """

    kwargs = _get_kwargs(
        limit=limit,
        cursor=cursor,
        view=view,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 50,
    cursor: str | Unset = UNSET,
    view: ListConversationsView | Unset = UNSET,
) -> ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized | None:
    """Lists the conversations the caller created or is a member of, newest
    first, a page at a time: ask for the next one with `nextCursor`, until it
    is absent. `view=mine`: those it created; `view=shared`: those it is a
    member of (none for an org key).

    Args:
        limit (int | Unset):  Default: 50.
        cursor (str | Unset):
        view (ListConversationsView | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ConversationPage | Forbidden | InvalidRequest | NotFound | ServerError | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            limit=limit,
            cursor=cursor,
            view=view,
        )
    ).parsed
