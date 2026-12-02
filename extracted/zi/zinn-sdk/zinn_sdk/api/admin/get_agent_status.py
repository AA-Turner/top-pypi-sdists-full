from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_status import AgentStatus
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/agent/status",
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AgentStatus | Error | None:
    if response.status_code == 200:
        response_200 = AgentStatus.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AgentStatus | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentStatus | Error]:
    """What the platform agent can do right now (staff).

     The agent's live capability: whether the kill switch is on, which tools its profile carries, and
    which write tools are individually enabled. Computed from the live registry and the live switches,
    never from a stored record, so it cannot disagree with what the server would permit on the next
    call. This is what stops an empty activity list being read as "nothing happened" when it means
    "access is off". Requires staff + `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentStatus | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AgentStatus | Error | None:
    """What the platform agent can do right now (staff).

     The agent's live capability: whether the kill switch is on, which tools its profile carries, and
    which write tools are individually enabled. Computed from the live registry and the live switches,
    never from a stored record, so it cannot disagree with what the server would permit on the next
    call. This is what stops an empty activity list being read as "nothing happened" when it means
    "access is off". Requires staff + `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentStatus | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentStatus | Error]:
    """What the platform agent can do right now (staff).

     The agent's live capability: whether the kill switch is on, which tools its profile carries, and
    which write tools are individually enabled. Computed from the live registry and the live switches,
    never from a stored record, so it cannot disagree with what the server would permit on the next
    call. This is what stops an empty activity list being read as "nothing happened" when it means
    "access is off". Requires staff + `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentStatus | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AgentStatus | Error | None:
    """What the platform agent can do right now (staff).

     The agent's live capability: whether the kill switch is on, which tools its profile carries, and
    which write tools are individually enabled. Computed from the live registry and the live switches,
    never from a stored record, so it cannot disagree with what the server would permit on the next
    call. This is what stops an empty activity list being read as "nothing happened" when it means
    "access is off". Requires staff + `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentStatus | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
