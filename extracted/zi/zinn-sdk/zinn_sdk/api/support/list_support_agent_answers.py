from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.support_agent_answers import SupportAgentAnswers
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/support/agent/answers",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SupportAgentAnswers | None:
    if response.status_code == 200:
        response_200 = SupportAgentAnswers.from_dict(response.json())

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
) -> Response[Error | SupportAgentAnswers]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportAgentAnswers]:
    """The approved-answer library the ticket agent keeps the meaning of.

     Every approved answer (holding reply, needs-staff reply, usage limits, suspended /
    unpaid, pricing, upsell lines…), the default wording merged with staff edits, plus the
    signature the agent signs with. English: the agent's reply is translated into the
    customer's language when it is posted. Staff only (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentAnswers]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportAgentAnswers | None:
    """The approved-answer library the ticket agent keeps the meaning of.

     Every approved answer (holding reply, needs-staff reply, usage limits, suspended /
    unpaid, pricing, upsell lines…), the default wording merged with staff edits, plus the
    signature the agent signs with. English: the agent's reply is translated into the
    customer's language when it is posted. Staff only (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentAnswers
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SupportAgentAnswers]:
    """The approved-answer library the ticket agent keeps the meaning of.

     Every approved answer (holding reply, needs-staff reply, usage limits, suspended /
    unpaid, pricing, upsell lines…), the default wording merged with staff edits, plus the
    signature the agent signs with. English: the agent's reply is translated into the
    customer's language when it is posted. Staff only (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SupportAgentAnswers]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | SupportAgentAnswers | None:
    """The approved-answer library the ticket agent keeps the meaning of.

     Every approved answer (holding reply, needs-staff reply, usage limits, suspended /
    unpaid, pricing, upsell lines…), the default wording merged with staff edits, plus the
    signature the agent signs with. English: the agent's reply is translated into the
    customer's language when it is posted. Staff only (`tickets.view`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SupportAgentAnswers
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
