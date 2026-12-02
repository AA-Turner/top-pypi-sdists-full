from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_remove_agent_memory_body import AdminRemoveAgentMemoryBody
from ...models.agent_memory import AgentMemory
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    body: AdminRemoveAgentMemoryBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/agents/{agent_id}/memory/{purchase_id}/remove".format(
            agent_id=quote(str(agent_id), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentMemory | Error | None:
    if response.status_code == 200:
        response_200 = AgentMemory.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AgentMemory | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminRemoveAgentMemoryBody,
) -> Response[AgentMemory | Error]:
    """End one memory add-on NOW (no further renewal); the agent shrinks to its plan.

    Args:
        agent_id (UUID):
        purchase_id (UUID):
        body (AdminRemoveAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemory | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        purchase_id=purchase_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminRemoveAgentMemoryBody,
) -> AgentMemory | Error | None:
    """End one memory add-on NOW (no further renewal); the agent shrinks to its plan.

    Args:
        agent_id (UUID):
        purchase_id (UUID):
        body (AdminRemoveAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemory | Error
    """

    return sync_detailed(
        agent_id=agent_id,
        purchase_id=purchase_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminRemoveAgentMemoryBody,
) -> Response[AgentMemory | Error]:
    """End one memory add-on NOW (no further renewal); the agent shrinks to its plan.

    Args:
        agent_id (UUID):
        purchase_id (UUID):
        body (AdminRemoveAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemory | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        purchase_id=purchase_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AdminRemoveAgentMemoryBody,
) -> AgentMemory | Error | None:
    """End one memory add-on NOW (no further renewal); the agent shrinks to its plan.

    Args:
        agent_id (UUID):
        purchase_id (UUID):
        body (AdminRemoveAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemory | Error
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            purchase_id=purchase_id,
            client=client,
            body=body,
        )
    ).parsed
