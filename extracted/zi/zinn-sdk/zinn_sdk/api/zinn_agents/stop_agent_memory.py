from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.stop_agent_memory_response_200 import StopAgentMemoryResponse200
from ...types import Response


def _get_kwargs(
    agent_id: UUID,
    purchase_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agents/{agent_id}/memory/{purchase_id}/stop".format(
            agent_id=quote(str(agent_id), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StopAgentMemoryResponse200 | None:
    if response.status_code == 200:
        response_200 = StopAgentMemoryResponse200.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StopAgentMemoryResponse200]:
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
) -> Response[Error | StopAgentMemoryResponse200]:
    """Stop one memory add-on renewing; it keeps working to the end of the paid month.

     No refund; `ends_on` is the last day it counts (null for a comp or one already stopped). After it
    the agent restarts with its plan's memory. Needs `agents.manage` and `billing.payment.manage`.

    Args:
        agent_id (UUID):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StopAgentMemoryResponse200]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        purchase_id=purchase_id,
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
) -> Error | StopAgentMemoryResponse200 | None:
    """Stop one memory add-on renewing; it keeps working to the end of the paid month.

     No refund; `ends_on` is the last day it counts (null for a comp or one already stopped). After it
    the agent restarts with its plan's memory. Needs `agents.manage` and `billing.payment.manage`.

    Args:
        agent_id (UUID):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StopAgentMemoryResponse200
    """

    return sync_detailed(
        agent_id=agent_id,
        purchase_id=purchase_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StopAgentMemoryResponse200]:
    """Stop one memory add-on renewing; it keeps working to the end of the paid month.

     No refund; `ends_on` is the last day it counts (null for a comp or one already stopped). After it
    the agent restarts with its plan's memory. Needs `agents.manage` and `billing.payment.manage`.

    Args:
        agent_id (UUID):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StopAgentMemoryResponse200]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        purchase_id=purchase_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    agent_id: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StopAgentMemoryResponse200 | None:
    """Stop one memory add-on renewing; it keeps working to the end of the paid month.

     No refund; `ends_on` is the last day it counts (null for a comp or one already stopped). After it
    the agent restarts with its plan's memory. Needs `agents.manage` and `billing.payment.manage`.

    Args:
        agent_id (UUID):
        purchase_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StopAgentMemoryResponse200
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            purchase_id=purchase_id,
            client=client,
        )
    ).parsed
