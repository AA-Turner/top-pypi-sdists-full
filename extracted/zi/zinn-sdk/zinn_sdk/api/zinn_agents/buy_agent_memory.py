from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_memory_purchase import AgentMemoryPurchase
from ...models.buy_agent_memory_body import BuyAgentMemoryBody
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    agent_id: UUID,
    *,
    body: BuyAgentMemoryBody,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agents/{agent_id}/memory".format(
            agent_id=quote(str(agent_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentMemoryPurchase | Error | None:
    if response.status_code == 200:
        response_200 = AgentMemoryPurchase.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = AgentMemoryPurchase.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentMemoryPurchase | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyAgentMemoryBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[AgentMemoryPurchase | Error]:
    """Buy N GB of extra memory for this agent, billed monthly per GB.

     Needs `agents.manage` and `billing.payment.manage`. Priced unit × `gb` in the chosen currency,
    taxed, and renewed monthly like every add-on; the agent restarts with the new memory within minutes.
    With no stored payment method nothing is charged: the purchase waits and `422
    PAYMENT_METHOD_REQUIRED` carries `payment` (the order to pay in place). Refused BEFORE any charge
    with `403 MEMORY_NOT_OPEN` (not on sale yet), `409 MEMORY_NOT_RUNNING` (paused agent or unpaid
    plan), `409 MEMORY_CEILING` (one agent uses at most 8 GB), `409 MEMORY_POOL_FULL`, `400
    MEMORY_QUANTITY`. Never bought twice by a repeat: an `Idempotency-Key` retry replays the first
    answer, and the same caller asking for the same GB on the same agent within 60 seconds (a double
    click, a retry with a fresh key) gets `200` naming the purchase already made — nothing is charged
    again.

    Args:
        agent_id (UUID):
        idempotency_key (UUID | Unset):
        body (BuyAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemoryPurchase | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyAgentMemoryBody,
    idempotency_key: UUID | Unset = UNSET,
) -> AgentMemoryPurchase | Error | None:
    """Buy N GB of extra memory for this agent, billed monthly per GB.

     Needs `agents.manage` and `billing.payment.manage`. Priced unit × `gb` in the chosen currency,
    taxed, and renewed monthly like every add-on; the agent restarts with the new memory within minutes.
    With no stored payment method nothing is charged: the purchase waits and `422
    PAYMENT_METHOD_REQUIRED` carries `payment` (the order to pay in place). Refused BEFORE any charge
    with `403 MEMORY_NOT_OPEN` (not on sale yet), `409 MEMORY_NOT_RUNNING` (paused agent or unpaid
    plan), `409 MEMORY_CEILING` (one agent uses at most 8 GB), `409 MEMORY_POOL_FULL`, `400
    MEMORY_QUANTITY`. Never bought twice by a repeat: an `Idempotency-Key` retry replays the first
    answer, and the same caller asking for the same GB on the same agent within 60 seconds (a double
    click, a retry with a fresh key) gets `200` naming the purchase already made — nothing is charged
    again.

    Args:
        agent_id (UUID):
        idempotency_key (UUID | Unset):
        body (BuyAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemoryPurchase | Error
    """

    return sync_detailed(
        agent_id=agent_id,
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyAgentMemoryBody,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[AgentMemoryPurchase | Error]:
    """Buy N GB of extra memory for this agent, billed monthly per GB.

     Needs `agents.manage` and `billing.payment.manage`. Priced unit × `gb` in the chosen currency,
    taxed, and renewed monthly like every add-on; the agent restarts with the new memory within minutes.
    With no stored payment method nothing is charged: the purchase waits and `422
    PAYMENT_METHOD_REQUIRED` carries `payment` (the order to pay in place). Refused BEFORE any charge
    with `403 MEMORY_NOT_OPEN` (not on sale yet), `409 MEMORY_NOT_RUNNING` (paused agent or unpaid
    plan), `409 MEMORY_CEILING` (one agent uses at most 8 GB), `409 MEMORY_POOL_FULL`, `400
    MEMORY_QUANTITY`. Never bought twice by a repeat: an `Idempotency-Key` retry replays the first
    answer, and the same caller asking for the same GB on the same agent within 60 seconds (a double
    click, a retry with a fresh key) gets `200` naming the purchase already made — nothing is charged
    again.

    Args:
        agent_id (UUID):
        idempotency_key (UUID | Unset):
        body (BuyAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemoryPurchase | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: BuyAgentMemoryBody,
    idempotency_key: UUID | Unset = UNSET,
) -> AgentMemoryPurchase | Error | None:
    """Buy N GB of extra memory for this agent, billed monthly per GB.

     Needs `agents.manage` and `billing.payment.manage`. Priced unit × `gb` in the chosen currency,
    taxed, and renewed monthly like every add-on; the agent restarts with the new memory within minutes.
    With no stored payment method nothing is charged: the purchase waits and `422
    PAYMENT_METHOD_REQUIRED` carries `payment` (the order to pay in place). Refused BEFORE any charge
    with `403 MEMORY_NOT_OPEN` (not on sale yet), `409 MEMORY_NOT_RUNNING` (paused agent or unpaid
    plan), `409 MEMORY_CEILING` (one agent uses at most 8 GB), `409 MEMORY_POOL_FULL`, `400
    MEMORY_QUANTITY`. Never bought twice by a repeat: an `Idempotency-Key` retry replays the first
    answer, and the same caller asking for the same GB on the same agent within 60 seconds (a double
    click, a retry with a fresh key) gets `200` naming the purchase already made — nothing is charged
    again.

    Args:
        agent_id (UUID):
        idempotency_key (UUID | Unset):
        body (BuyAgentMemoryBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemoryPurchase | Error
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
