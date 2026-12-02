from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_capability import AgentCapability
from ...models.agent_rehearsal import AgentRehearsal
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    action: str,
    *,
    body: AgentRehearsal,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/ai/capabilities/{action}/rehearsal".format(
            action=quote(str(action), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentCapability | Error | None:
    if response.status_code == 200:
        response_200 = AgentCapability.from_dict(response.json())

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
) -> Response[AgentCapability | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    action: str,
    *,
    client: AuthenticatedClient | Client,
    body: AgentRehearsal,
) -> Response[AgentCapability | Error]:
    """Record a rehearsed rollback — rung 3's precondition.

     `note` is required and must say what was deliberately broken and what happened. A rehearsal with no
    account of it is indistinguishable from a tick in a box, and rung 3 is the rung where nobody is
    watching. Requires `platform.agent.authority`.

    Args:
        action (str):
        body (AgentRehearsal):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentCapability | Error]
    """

    kwargs = _get_kwargs(
        action=action,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    action: str,
    *,
    client: AuthenticatedClient | Client,
    body: AgentRehearsal,
) -> AgentCapability | Error | None:
    """Record a rehearsed rollback — rung 3's precondition.

     `note` is required and must say what was deliberately broken and what happened. A rehearsal with no
    account of it is indistinguishable from a tick in a box, and rung 3 is the rung where nobody is
    watching. Requires `platform.agent.authority`.

    Args:
        action (str):
        body (AgentRehearsal):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentCapability | Error
    """

    return sync_detailed(
        action=action,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    action: str,
    *,
    client: AuthenticatedClient | Client,
    body: AgentRehearsal,
) -> Response[AgentCapability | Error]:
    """Record a rehearsed rollback — rung 3's precondition.

     `note` is required and must say what was deliberately broken and what happened. A rehearsal with no
    account of it is indistinguishable from a tick in a box, and rung 3 is the rung where nobody is
    watching. Requires `platform.agent.authority`.

    Args:
        action (str):
        body (AgentRehearsal):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentCapability | Error]
    """

    kwargs = _get_kwargs(
        action=action,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    action: str,
    *,
    client: AuthenticatedClient | Client,
    body: AgentRehearsal,
) -> AgentCapability | Error | None:
    """Record a rehearsed rollback — rung 3's precondition.

     `note` is required and must say what was deliberately broken and what happened. A rehearsal with no
    account of it is indistinguishable from a tick in a box, and rung 3 is the rung where nobody is
    watching. Requires `platform.agent.authority`.

    Args:
        action (str):
        body (AgentRehearsal):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentCapability | Error
    """

    return (
        await asyncio_detailed(
            action=action,
            client=client,
            body=body,
        )
    ).parsed
