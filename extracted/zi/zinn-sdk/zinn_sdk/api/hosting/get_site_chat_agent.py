from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.chat_agent import ChatAgent
from ...models.error import Error
from ...models.get_site_chat_agent_absent import GetSiteChatAgentAbsent
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    absent: GetSiteChatAgentAbsent | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_absent: str | Unset = UNSET
    if not isinstance(absent, Unset):
        json_absent = absent.value

    params["absent"] = json_absent

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/chat-agent".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ChatAgent | Error | None:
    if response.status_code == 200:
        response_200 = ChatAgent.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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
) -> Response[Any | ChatAgent | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    absent: GetSiteChatAgentAbsent | Unset = UNSET,
) -> Response[Any | ChatAgent | Error]:
    """The AI chat agent on this site — how it is configured and what it knows.

     The agent's name, personality, colours, the domains it may be embedded on, what it has read, how
    many messages it has answered this month, and the snippet to paste into a site we do not host.

    404 when this site has no agent. Buying `ai_chat_agent` from the add-on store creates one; so does
    `POST` to this path once the product is owned.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        absent (GetSiteChatAgentAbsent | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ChatAgent | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        absent=absent,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    absent: GetSiteChatAgentAbsent | Unset = UNSET,
) -> Any | ChatAgent | Error | None:
    """The AI chat agent on this site — how it is configured and what it knows.

     The agent's name, personality, colours, the domains it may be embedded on, what it has read, how
    many messages it has answered this month, and the snippet to paste into a site we do not host.

    404 when this site has no agent. Buying `ai_chat_agent` from the add-on store creates one; so does
    `POST` to this path once the product is owned.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        absent (GetSiteChatAgentAbsent | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ChatAgent | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        absent=absent,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    absent: GetSiteChatAgentAbsent | Unset = UNSET,
) -> Response[Any | ChatAgent | Error]:
    """The AI chat agent on this site — how it is configured and what it knows.

     The agent's name, personality, colours, the domains it may be embedded on, what it has read, how
    many messages it has answered this month, and the snippet to paste into a site we do not host.

    404 when this site has no agent. Buying `ai_chat_agent` from the add-on store creates one; so does
    `POST` to this path once the product is owned.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        absent (GetSiteChatAgentAbsent | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ChatAgent | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        absent=absent,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    absent: GetSiteChatAgentAbsent | Unset = UNSET,
) -> Any | ChatAgent | Error | None:
    """The AI chat agent on this site — how it is configured and what it knows.

     The agent's name, personality, colours, the domains it may be embedded on, what it has read, how
    many messages it has answered this month, and the snippet to paste into a site we do not host.

    404 when this site has no agent. Buying `ai_chat_agent` from the add-on store creates one; so does
    `POST` to this path once the product is owned.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        absent (GetSiteChatAgentAbsent | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ChatAgent | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            absent=absent,
        )
    ).parsed
