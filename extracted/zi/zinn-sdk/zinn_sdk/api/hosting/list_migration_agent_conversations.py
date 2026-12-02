from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_agent_conversation_list import MigrationAgentConversationList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/migrations/agent/conversations",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationAgentConversationList | None:
    if response.status_code == 200:
        response_200 = MigrationAgentConversationList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | MigrationAgentConversationList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationAgentConversationList]:
    """Your migration assistant conversations, most recently used first.

     Each thread carries who opened it. A thread whose `opened_by` is `staff` was started by Zinn® on
    your behalf — so a migration you did not ask for always has a record of where it came from. Requires
    `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentConversationList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationAgentConversationList | None:
    """Your migration assistant conversations, most recently used first.

     Each thread carries who opened it. A thread whose `opened_by` is `staff` was started by Zinn® on
    your behalf — so a migration you did not ask for always has a record of where it came from. Requires
    `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentConversationList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationAgentConversationList]:
    """Your migration assistant conversations, most recently used first.

     Each thread carries who opened it. A thread whose `opened_by` is `staff` was started by Zinn® on
    your behalf — so a migration you did not ask for always has a record of where it came from. Requires
    `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationAgentConversationList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationAgentConversationList | None:
    """Your migration assistant conversations, most recently used first.

     Each thread carries who opened it. A thread whose `opened_by` is `staff` was started by Zinn® on
    your behalf — so a migration you did not ask for always has a record of where it came from. Requires
    `sites.view`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationAgentConversationList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
