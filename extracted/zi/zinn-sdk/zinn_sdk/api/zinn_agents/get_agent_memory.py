from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_memory import AgentMemory
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    agent_id: UUID,
    *,
    currency: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["currency"] = currency

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agents/{agent_id}/memory".format(
            agent_id=quote(str(agent_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentMemory | Error | None:
    if response.status_code == 200:
        response_200 = AgentMemory.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[AgentMemory | Error]:
    """The agent's "+1 GB memory" add-on — what counts now, the price per GB, how many more.

     `plan_mb` is the plan's memory; `addon_gb` the add-on GB that count today (an add-on counts while it
    is paid: a refunded, stopped-and-expired or unpaid-renewal-paused one does not); `effective_mb` =
    plan + add-on (the pod's guaranteed REQUEST) and `limit_mb` twice it (the burst limit);
    `applied_addon_mb` what the running pod was last started with. `unit_price` is ONE GB per month in
    the caller's currency (integer minor units). `offered` is false while the add-on's launch switch is
    off for this organisation. docs/1047 §13.

    Args:
        agent_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemory | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        currency=currency,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> AgentMemory | Error | None:
    """The agent's "+1 GB memory" add-on — what counts now, the price per GB, how many more.

     `plan_mb` is the plan's memory; `addon_gb` the add-on GB that count today (an add-on counts while it
    is paid: a refunded, stopped-and-expired or unpaid-renewal-paused one does not); `effective_mb` =
    plan + add-on (the pod's guaranteed REQUEST) and `limit_mb` twice it (the burst limit);
    `applied_addon_mb` what the running pod was last started with. `unit_price` is ONE GB per month in
    the caller's currency (integer minor units). `offered` is false while the add-on's launch switch is
    off for this organisation. docs/1047 §13.

    Args:
        agent_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemory | Error
    """

    return sync_detailed(
        agent_id=agent_id,
        client=client,
        currency=currency,
    ).parsed


async def asyncio_detailed(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> Response[AgentMemory | Error]:
    """The agent's "+1 GB memory" add-on — what counts now, the price per GB, how many more.

     `plan_mb` is the plan's memory; `addon_gb` the add-on GB that count today (an add-on counts while it
    is paid: a refunded, stopped-and-expired or unpaid-renewal-paused one does not); `effective_mb` =
    plan + add-on (the pod's guaranteed REQUEST) and `limit_mb` twice it (the burst limit);
    `applied_addon_mb` what the running pod was last started with. `unit_price` is ONE GB per month in
    the caller's currency (integer minor units). `offered` is false while the add-on's launch switch is
    off for this organisation. docs/1047 §13.

    Args:
        agent_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentMemory | Error]
    """

    kwargs = _get_kwargs(
        agent_id=agent_id,
        currency=currency,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    agent_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    currency: str | Unset = UNSET,
) -> AgentMemory | Error | None:
    """The agent's "+1 GB memory" add-on — what counts now, the price per GB, how many more.

     `plan_mb` is the plan's memory; `addon_gb` the add-on GB that count today (an add-on counts while it
    is paid: a refunded, stopped-and-expired or unpaid-renewal-paused one does not); `effective_mb` =
    plan + add-on (the pod's guaranteed REQUEST) and `limit_mb` twice it (the burst limit);
    `applied_addon_mb` what the running pod was last started with. `unit_price` is ONE GB per month in
    the caller's currency (integer minor units). `offered` is false while the add-on's launch switch is
    off for this organisation. docs/1047 §13.

    Args:
        agent_id (UUID):
        currency (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentMemory | Error
    """

    return (
        await asyncio_detailed(
            agent_id=agent_id,
            client=client,
            currency=currency,
        )
    ).parsed
