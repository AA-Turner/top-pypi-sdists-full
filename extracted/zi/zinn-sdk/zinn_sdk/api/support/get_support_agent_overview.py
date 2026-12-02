from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.support_agent_overview import SupportAgentOverview
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/support/agent",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportAgentOverview | None:
    if response.status_code == 200:
        response_200 = SupportAgentOverview.from_dict(response.json())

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
) -> Response[Error | SupportAgentOverview]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportAgentOverview]:
    """The 24/7 ticket agent — switch, rollout scope, outcomes and cost per ticket.

     docs/946 G14. Whether the agent is on (`ZINN_TICKET_AGENT_ENABLED`), who it answers
    (`scope`: `canary` with the org ids, or `all`), what it did in the last 30 days by
    outcome (FIXED / NOT FIXED / NO FIX NEEDED / HANDED TO STAFF / STOOD DOWN), its
    measured cost per ticket in micro-USD, the 100 most recent runs, and every ticket
    waiting on a person with its SLA ladder level (docs/1001 §3). Staff only
    (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentOverview]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportAgentOverview | None:
    """The 24/7 ticket agent — switch, rollout scope, outcomes and cost per ticket.

     docs/946 G14. Whether the agent is on (`ZINN_TICKET_AGENT_ENABLED`), who it answers
    (`scope`: `canary` with the org ids, or `all`), what it did in the last 30 days by
    outcome (FIXED / NOT FIXED / NO FIX NEEDED / HANDED TO STAFF / STOOD DOWN), its
    measured cost per ticket in micro-USD, the 100 most recent runs, and every ticket
    waiting on a person with its SLA ladder level (docs/1001 §3). Staff only
    (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentOverview
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportAgentOverview]:
    """The 24/7 ticket agent — switch, rollout scope, outcomes and cost per ticket.

     docs/946 G14. Whether the agent is on (`ZINN_TICKET_AGENT_ENABLED`), who it answers
    (`scope`: `canary` with the org ids, or `all`), what it did in the last 30 days by
    outcome (FIXED / NOT FIXED / NO FIX NEEDED / HANDED TO STAFF / STOOD DOWN), its
    measured cost per ticket in micro-USD, the 100 most recent runs, and every ticket
    waiting on a person with its SLA ladder level (docs/1001 §3). Staff only
    (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentOverview]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportAgentOverview | None:
    """The 24/7 ticket agent — switch, rollout scope, outcomes and cost per ticket.

     docs/946 G14. Whether the agent is on (`ZINN_TICKET_AGENT_ENABLED`), who it answers
    (`scope`: `canary` with the org ids, or `all`), what it did in the last 30 days by
    outcome (FIXED / NOT FIXED / NO FIX NEEDED / HANDED TO STAFF / STOOD DOWN), its
    measured cost per ticket in micro-USD, the 100 most recent runs, and every ticket
    waiting on a person with its SLA ladder level (docs/1001 §3). Staff only
    (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentOverview
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
