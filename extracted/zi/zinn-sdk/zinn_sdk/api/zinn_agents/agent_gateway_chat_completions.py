from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_gateway_chat_completions_body import AgentGatewayChatCompletionsBody
from ...models.agent_gateway_chat_completions_response_200 import AgentGatewayChatCompletionsResponse200
from ...models.agent_gateway_error import AgentGatewayError
from ...types import Response


def _get_kwargs(
    *,
    body: AgentGatewayChatCompletionsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/agent-gateway/chat/completions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentGatewayChatCompletionsResponse200 | AgentGatewayError | None:
    if response.status_code == 200:
        response_200 = AgentGatewayChatCompletionsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = AgentGatewayError.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = AgentGatewayError.from_dict(response.json())

        return response_401

    if response.status_code == 402:
        response_402 = AgentGatewayError.from_dict(response.json())

        return response_402

    if response.status_code == 403:
        response_403 = AgentGatewayError.from_dict(response.json())

        return response_403

    if response.status_code == 502:
        response_502 = AgentGatewayError.from_dict(response.json())

        return response_502

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentGatewayChatCompletionsResponse200 | AgentGatewayError]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentGatewayChatCompletionsBody,
) -> Response[AgentGatewayChatCompletionsResponse200 | AgentGatewayError]:
    """OpenAI-compatible chat completions for an agent app, metered on Zinn® AI credit.

     Called by the agent apps themselves with their per-agent key (`Authorization: Bearer zak_…`), never
    by a person. `model` = `zinn-default` resolves per call to the cheapest verified model; any model id
    from `/v1/agent-gateway/models` may be named. Refused BEFORE any spend when the agent is paused, its
    plan is not in good standing, its monthly cap is reached, or the organisation has no Zinn® AI credit
    and no own key — errors use the OpenAI error envelope with a `zinn_failure` class. `stream: true` is
    answered as server-sent events.

    Args:
        body (AgentGatewayChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentGatewayChatCompletionsResponse200 | AgentGatewayError]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: AgentGatewayChatCompletionsBody,
) -> AgentGatewayChatCompletionsResponse200 | AgentGatewayError | None:
    """OpenAI-compatible chat completions for an agent app, metered on Zinn® AI credit.

     Called by the agent apps themselves with their per-agent key (`Authorization: Bearer zak_…`), never
    by a person. `model` = `zinn-default` resolves per call to the cheapest verified model; any model id
    from `/v1/agent-gateway/models` may be named. Refused BEFORE any spend when the agent is paused, its
    plan is not in good standing, its monthly cap is reached, or the organisation has no Zinn® AI credit
    and no own key — errors use the OpenAI error envelope with a `zinn_failure` class. `stream: true` is
    answered as server-sent events.

    Args:
        body (AgentGatewayChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentGatewayChatCompletionsResponse200 | AgentGatewayError
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AgentGatewayChatCompletionsBody,
) -> Response[AgentGatewayChatCompletionsResponse200 | AgentGatewayError]:
    """OpenAI-compatible chat completions for an agent app, metered on Zinn® AI credit.

     Called by the agent apps themselves with their per-agent key (`Authorization: Bearer zak_…`), never
    by a person. `model` = `zinn-default` resolves per call to the cheapest verified model; any model id
    from `/v1/agent-gateway/models` may be named. Refused BEFORE any spend when the agent is paused, its
    plan is not in good standing, its monthly cap is reached, or the organisation has no Zinn® AI credit
    and no own key — errors use the OpenAI error envelope with a `zinn_failure` class. `stream: true` is
    answered as server-sent events.

    Args:
        body (AgentGatewayChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentGatewayChatCompletionsResponse200 | AgentGatewayError]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AgentGatewayChatCompletionsBody,
) -> AgentGatewayChatCompletionsResponse200 | AgentGatewayError | None:
    """OpenAI-compatible chat completions for an agent app, metered on Zinn® AI credit.

     Called by the agent apps themselves with their per-agent key (`Authorization: Bearer zak_…`), never
    by a person. `model` = `zinn-default` resolves per call to the cheapest verified model; any model id
    from `/v1/agent-gateway/models` may be named. Refused BEFORE any spend when the agent is paused, its
    plan is not in good standing, its monthly cap is reached, or the organisation has no Zinn® AI credit
    and no own key — errors use the OpenAI error envelope with a `zinn_failure` class. `stream: true` is
    answered as server-sent events.

    Args:
        body (AgentGatewayChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentGatewayChatCompletionsResponse200 | AgentGatewayError
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
