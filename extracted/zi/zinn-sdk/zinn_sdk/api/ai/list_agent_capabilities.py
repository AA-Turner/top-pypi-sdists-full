from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_capability_list import AgentCapabilityList
from ...models.error import Error
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/ai/capabilities",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentCapabilityList | Error | None:
    if response.status_code == 200:
        response_200 = AgentCapabilityList.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentCapabilityList | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentCapabilityList | Error]:
    """What the AI agent may do unattended, per action.

     Every catalogue action with its earned rung (1 propose / 2 canary / 3 fleet) and **what each higher
    rung still needs**. The blockers are computed by the same module that refuses the promotion, so the
    console, the API and the gate cannot disagree about what is missing. Requires
    `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentCapabilityList | Error]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> AgentCapabilityList | Error | None:
    """What the AI agent may do unattended, per action.

     Every catalogue action with its earned rung (1 propose / 2 canary / 3 fleet) and **what each higher
    rung still needs**. The blockers are computed by the same module that refuses the promotion, so the
    console, the API and the gate cannot disagree about what is missing. Requires
    `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentCapabilityList | Error
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[AgentCapabilityList | Error]:
    """What the AI agent may do unattended, per action.

     Every catalogue action with its earned rung (1 propose / 2 canary / 3 fleet) and **what each higher
    rung still needs**. The blockers are computed by the same module that refuses the promotion, so the
    console, the API and the gate cannot disagree about what is missing. Requires
    `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentCapabilityList | Error]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> AgentCapabilityList | Error | None:
    """What the AI agent may do unattended, per action.

     Every catalogue action with its earned rung (1 propose / 2 canary / 3 fleet) and **what each higher
    rung still needs**. The blockers are computed by the same module that refuses the promotion, so the
    console, the API and the gate cannot disagree about what is missing. Requires
    `platform.observability.read`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentCapabilityList | Error
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
