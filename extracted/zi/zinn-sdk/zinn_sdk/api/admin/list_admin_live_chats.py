from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_live_chat_inbox import AdminLiveChatInbox
from ...models.error import Error
from ...models.list_admin_live_chats_state import ListAdminLiveChatsState
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    state: ListAdminLiveChatsState | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_state: str | Unset = UNSET
    if not isinstance(state, Unset):
        json_state = state.value

    params["state"] = json_state

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/live-chat/conversations",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminLiveChatInbox | Error | None:
    if response.status_code == 200:
        response_200 = AdminLiveChatInbox.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdminLiveChatInbox | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminLiveChatsState | Unset = UNSET,
) -> Response[AdminLiveChatInbox | Error]:
    """The live chats on our own websites (zinndigital.com and the product sites).

     Staff only (`tickets.view` through a staff org). Lists the conversations of OUR OWN chat widget —
    the one owned by the platform org — never a customer's: those are gated on `livechat.*`, which no
    staff role holds (docs/595 §7). Every call also marks the caller as present, which is what the
    widget tells a visitor as "a person is here" (`staff_online`). `state=closed` lists recently closed
    conversations instead; `state=ticket` every chat that filed a support ticket, live or closed (L38 —
    the chat-and-ticket inbox).

    Args:
        state (ListAdminLiveChatsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLiveChatInbox | Error]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminLiveChatsState | Unset = UNSET,
) -> AdminLiveChatInbox | Error | None:
    """The live chats on our own websites (zinndigital.com and the product sites).

     Staff only (`tickets.view` through a staff org). Lists the conversations of OUR OWN chat widget —
    the one owned by the platform org — never a customer's: those are gated on `livechat.*`, which no
    staff role holds (docs/595 §7). Every call also marks the caller as present, which is what the
    widget tells a visitor as "a person is here" (`staff_online`). `state=closed` lists recently closed
    conversations instead; `state=ticket` every chat that filed a support ticket, live or closed (L38 —
    the chat-and-ticket inbox).

    Args:
        state (ListAdminLiveChatsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLiveChatInbox | Error
    """

    return sync_detailed(
        client=client,
        state=state,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminLiveChatsState | Unset = UNSET,
) -> Response[AdminLiveChatInbox | Error]:
    """The live chats on our own websites (zinndigital.com and the product sites).

     Staff only (`tickets.view` through a staff org). Lists the conversations of OUR OWN chat widget —
    the one owned by the platform org — never a customer's: those are gated on `livechat.*`, which no
    staff role holds (docs/595 §7). Every call also marks the caller as present, which is what the
    widget tells a visitor as "a person is here" (`staff_online`). `state=closed` lists recently closed
    conversations instead; `state=ticket` every chat that filed a support ticket, live or closed (L38 —
    the chat-and-ticket inbox).

    Args:
        state (ListAdminLiveChatsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminLiveChatInbox | Error]
    """

    kwargs = _get_kwargs(
        state=state,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    state: ListAdminLiveChatsState | Unset = UNSET,
) -> AdminLiveChatInbox | Error | None:
    """The live chats on our own websites (zinndigital.com and the product sites).

     Staff only (`tickets.view` through a staff org). Lists the conversations of OUR OWN chat widget —
    the one owned by the platform org — never a customer's: those are gated on `livechat.*`, which no
    staff role holds (docs/595 §7). Every call also marks the caller as present, which is what the
    widget tells a visitor as "a person is here" (`staff_online`). `state=closed` lists recently closed
    conversations instead; `state=ticket` every chat that filed a support ticket, live or closed (L38 —
    the chat-and-ticket inbox).

    Args:
        state (ListAdminLiveChatsState | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminLiveChatInbox | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            state=state,
        )
    ).parsed
