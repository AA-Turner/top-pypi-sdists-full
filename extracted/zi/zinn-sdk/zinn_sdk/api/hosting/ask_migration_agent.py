from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_agent_message import MigrationAgentMessage
from ...models.migration_agent_reply import MigrationAgentReply
from ...types import Response


def _get_kwargs(
    *,
    body: MigrationAgentMessage,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/migrations/agent",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationAgentReply | None:
    if response.status_code == 200:
        response_200 = MigrationAgentReply.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MigrationAgentReply]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Response[Error | MigrationAgentReply]:
    """Ask the AI migration agent to move a site, in words.

     The conversational door onto the migration toolchain. Say what you want — *"move my site from
    oldhost.example.com"* — and the agent finds the site, works out which control panel the old host
    runs, plans the move, starts it when you say yes, watches it, and tells you what the comparison of
    the two sites found.

    Requires `sites.view` to ask. What the agent can actually **do** is decided per tool against your
    own permissions: a read-only member gets an assistant that explains a migration and cannot start
    one, and only a member with `hosting.backup.manage` is offered a rollback. The agent holds no
    identity of its own.

    `confirm` is the list of actions you have approved **for this message** — `migration_start`,
    `migration_start_new_site` (create the site here and move yours onto it, when you have none yet),
    `migration_cancel` or `migration_rollback`. The platform checks it against what you actually sent,
    so the assistant cannot start, stop or undo anything by claiming you agreed. `credentials` carries
    the login for your old host; it is used for this request and is never stored on the conversation,
    never returned, and never shown to the model.

    Args:
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentReply]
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
    body: MigrationAgentMessage,
) -> Error | MigrationAgentReply | None:
    """Ask the AI migration agent to move a site, in words.

     The conversational door onto the migration toolchain. Say what you want — *"move my site from
    oldhost.example.com"* — and the agent finds the site, works out which control panel the old host
    runs, plans the move, starts it when you say yes, watches it, and tells you what the comparison of
    the two sites found.

    Requires `sites.view` to ask. What the agent can actually **do** is decided per tool against your
    own permissions: a read-only member gets an assistant that explains a migration and cannot start
    one, and only a member with `hosting.backup.manage` is offered a rollback. The agent holds no
    identity of its own.

    `confirm` is the list of actions you have approved **for this message** — `migration_start`,
    `migration_start_new_site` (create the site here and move yours onto it, when you have none yet),
    `migration_cancel` or `migration_rollback`. The platform checks it against what you actually sent,
    so the assistant cannot start, stop or undo anything by claiming you agreed. `credentials` carries
    the login for your old host; it is used for this request and is never stored on the conversation,
    never returned, and never shown to the model.

    Args:
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentReply
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Response[Error | MigrationAgentReply]:
    """Ask the AI migration agent to move a site, in words.

     The conversational door onto the migration toolchain. Say what you want — *"move my site from
    oldhost.example.com"* — and the agent finds the site, works out which control panel the old host
    runs, plans the move, starts it when you say yes, watches it, and tells you what the comparison of
    the two sites found.

    Requires `sites.view` to ask. What the agent can actually **do** is decided per tool against your
    own permissions: a read-only member gets an assistant that explains a migration and cannot start
    one, and only a member with `hosting.backup.manage` is offered a rollback. The agent holds no
    identity of its own.

    `confirm` is the list of actions you have approved **for this message** — `migration_start`,
    `migration_start_new_site` (create the site here and move yours onto it, when you have none yet),
    `migration_cancel` or `migration_rollback`. The platform checks it against what you actually sent,
    so the assistant cannot start, stop or undo anything by claiming you agreed. `credentials` carries
    the login for your old host; it is used for this request and is never stored on the conversation,
    never returned, and never shown to the model.

    Args:
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentReply]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationAgentMessage,
) -> Error | MigrationAgentReply | None:
    """Ask the AI migration agent to move a site, in words.

     The conversational door onto the migration toolchain. Say what you want — *"move my site from
    oldhost.example.com"* — and the agent finds the site, works out which control panel the old host
    runs, plans the move, starts it when you say yes, watches it, and tells you what the comparison of
    the two sites found.

    Requires `sites.view` to ask. What the agent can actually **do** is decided per tool against your
    own permissions: a read-only member gets an assistant that explains a migration and cannot start
    one, and only a member with `hosting.backup.manage` is offered a rollback. The agent holds no
    identity of its own.

    `confirm` is the list of actions you have approved **for this message** — `migration_start`,
    `migration_start_new_site` (create the site here and move yours onto it, when you have none yet),
    `migration_cancel` or `migration_rollback`. The platform checks it against what you actually sent,
    so the assistant cannot start, stop or undo anything by claiming you agreed. `credentials` carries
    the login for your old host; it is used for this request and is never stored on the conversation,
    never returned, and never shown to the model.

    Args:
        body (MigrationAgentMessage):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentReply
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
