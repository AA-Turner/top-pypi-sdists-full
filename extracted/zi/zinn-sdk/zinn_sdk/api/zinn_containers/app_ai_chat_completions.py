from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agent_gateway_error import AgentGatewayError
from ...models.app_ai_chat_completions_body import AppAiChatCompletionsBody
from ...models.app_ai_chat_completions_response_200 import AppAiChatCompletionsResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: AppAiChatCompletionsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/app-ai/chat/completions",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgentGatewayError | AppAiChatCompletionsResponse200 | None:
    if response.status_code == 200:
        response_200 = AppAiChatCompletionsResponse200.from_dict(response.json())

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

    if response.status_code == 404:
        response_404 = AgentGatewayError.from_dict(response.json())

        return response_404

    if response.status_code == 413:
        response_413 = AgentGatewayError.from_dict(response.json())

        return response_413

    if response.status_code == 429:
        response_429 = AgentGatewayError.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = AgentGatewayError.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgentGatewayError | AppAiChatCompletionsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AppAiChatCompletionsBody,
) -> Response[AgentGatewayError | AppAiChatCompletionsResponse200]:
    """OpenAI-compatible chat completions for a container app.

     Called by the app's own server with its key (`Authorization: Bearer zai_…`), never from a visitor's
    browser. Paid from bought AI credit or account credit, up to the app's monthly limit. A failed
    answer costs nothing. `stream: true` answers as server-sent events.

    Args:
        body (AppAiChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentGatewayError | AppAiChatCompletionsResponse200]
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
    body: AppAiChatCompletionsBody,
) -> AgentGatewayError | AppAiChatCompletionsResponse200 | None:
    """OpenAI-compatible chat completions for a container app.

     Called by the app's own server with its key (`Authorization: Bearer zai_…`), never from a visitor's
    browser. Paid from bought AI credit or account credit, up to the app's monthly limit. A failed
    answer costs nothing. `stream: true` answers as server-sent events.

    Args:
        body (AppAiChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentGatewayError | AppAiChatCompletionsResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: AppAiChatCompletionsBody,
) -> Response[AgentGatewayError | AppAiChatCompletionsResponse200]:
    """OpenAI-compatible chat completions for a container app.

     Called by the app's own server with its key (`Authorization: Bearer zai_…`), never from a visitor's
    browser. Paid from bought AI credit or account credit, up to the app's monthly limit. A failed
    answer costs nothing. `stream: true` answers as server-sent events.

    Args:
        body (AppAiChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgentGatewayError | AppAiChatCompletionsResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: AppAiChatCompletionsBody,
) -> AgentGatewayError | AppAiChatCompletionsResponse200 | None:
    """OpenAI-compatible chat completions for a container app.

     Called by the app's own server with its key (`Authorization: Bearer zai_…`), never from a visitor's
    browser. Paid from bought AI credit or account credit, up to the app's monthly limit. A failed
    answer costs nothing. `stream: true` answers as server-sent events.

    Args:
        body (AppAiChatCompletionsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgentGatewayError | AppAiChatCompletionsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
