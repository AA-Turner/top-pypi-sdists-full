from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote

import httpx2

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.forbidden import Forbidden
from ...models.invalid_request import InvalidRequest
from ...models.not_found import NotFound
from ...models.server_error import ServerError
from ...models.tool_execution import ToolExecution
from ...models.tool_execution_result import ToolExecutionResult
from ...models.unauthorized import Unauthorized
from ...types import UNSET, Response


def _get_kwargs(
    *,
    body: ToolExecution,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/integrations/composio/execute",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> (
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized | None
):
    if response.status_code == 200:
        response_200 = ToolExecutionResult.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = InvalidRequest.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Unauthorized.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Forbidden.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = NotFound.from_dict(response.json())

        return response_404

    if response.status_code == 500:
        response_500 = ServerError.from_dict(response.json())

        return response_500

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx2.Response
) -> Response[
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized
]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ToolExecution,
) -> Response[
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized
]:
    """Runs tools of the session's person's integrations, in order, as that
    person, and answers each one's outcome: a tool that fails doesn't stop the
    others. Nothing is retried: a tool that may have run is never run twice.
    Composio's own meta tools (`COMPOSIO_*`) are refused.

    Args:
        body (ToolExecution): The tools to run, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized]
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
    body: ToolExecution,
) -> (
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized | None
):
    """Runs tools of the session's person's integrations, in order, as that
    person, and answers each one's outcome: a tool that fails doesn't stop the
    others. Nothing is retried: a tool that may have run is never run twice.
    Composio's own meta tools (`COMPOSIO_*`) are refused.

    Args:
        body (ToolExecution): The tools to run, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ToolExecution,
) -> Response[
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized
]:
    """Runs tools of the session's person's integrations, in order, as that
    person, and answers each one's outcome: a tool that fails doesn't stop the
    others. Nothing is retried: a tool that may have run is never run twice.
    Composio's own meta tools (`COMPOSIO_*`) are refused.

    Args:
        body (ToolExecution): The tools to run, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ToolExecution,
) -> (
    Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized | None
):
    """Runs tools of the session's person's integrations, in order, as that
    person, and answers each one's outcome: a tool that fails doesn't stop the
    others. Nothing is retried: a tool that may have run is never run twice.
    Composio's own meta tools (`COMPOSIO_*`) are refused.

    Args:
        body (ToolExecution): The tools to run, in order.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx2.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Forbidden | InvalidRequest | NotFound | ServerError | ToolExecutionResult | Unauthorized
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
