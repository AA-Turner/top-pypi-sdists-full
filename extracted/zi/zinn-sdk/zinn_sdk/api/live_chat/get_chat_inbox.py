from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_inbox import ChatInbox
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
    cursors: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["cursors"] = cursors

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/chat/inbox",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ChatInbox | Error | None:
    if response.status_code == 200:
        response_200 = ChatInbox.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ChatInbox | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursors: str | Unset = UNSET,
) -> Response[ChatInbox | Error]:
    """Every live conversation, and what is new in each.

     Requires `livechat.view`. **One request serves the whole inbox**: pass what this browser already has
    as `cursors`, and the response carries only what it does not. An operator with eleven conversations
    open costs one poll, not eleven.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursors (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatInbox | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursors=cursors,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursors: str | Unset = UNSET,
) -> ChatInbox | Error | None:
    """Every live conversation, and what is new in each.

     Requires `livechat.view`. **One request serves the whole inbox**: pass what this browser already has
    as `cursors`, and the response carries only what it does not. An operator with eleven conversations
    open costs one poll, not eleven.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursors (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatInbox | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
        cursors=cursors,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursors: str | Unset = UNSET,
) -> Response[ChatInbox | Error]:
    """Every live conversation, and what is new in each.

     Requires `livechat.view`. **One request serves the whole inbox**: pass what this browser already has
    as `cursors`, and the response carries only what it does not. An operator with eleven conversations
    open costs one poll, not eleven.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursors (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ChatInbox | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
        cursors=cursors,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    cursors: str | Unset = UNSET,
) -> ChatInbox | Error | None:
    """Every live conversation, and what is new in each.

     Requires `livechat.view`. **One request serves the whole inbox**: pass what this browser already has
    as `cursors`, and the response carries only what it does not. An operator with eleven conversations
    open costs one poll, not eleven.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        cursors (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ChatInbox | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
            cursors=cursors,
        )
    ).parsed
