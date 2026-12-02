from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.json_rpc_request import JsonRpcRequest
from ...models.json_rpc_response import JsonRpcResponse
from ...types import Response


def _get_kwargs(
    *,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/mcp/ads",
    }

    if isinstance(body, JsonRpcRequest):
        _kwargs["json"] = body.to_dict()
    else:
        _kwargs["json"] = []
        for body_type_1_item_data in body:
            body_type_1_item = body_type_1_item_data.to_dict()
            _kwargs["json"].append(body_type_1_item)

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | JsonRpcResponse | list[JsonRpcResponse] | None:
    if response.status_code == 200:

        def _parse_response_200(data: object) -> JsonRpcResponse | list[JsonRpcResponse]:
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                response_200_type_0 = JsonRpcResponse.from_dict(data)

                return response_200_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            if not isinstance(data, list):
                raise TypeError()
            response_200_type_1 = []
            _response_200_type_1 = data
            for response_200_type_1_item_data in _response_200_type_1:
                response_200_type_1_item = JsonRpcResponse.from_dict(response_200_type_1_item_data)

                response_200_type_1.append(response_200_type_1_item)

            return response_200_type_1

        response_200 = _parse_response_200(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = cast(Any, None)
        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]:
    """The Zinn® Ads MCP endpoint — the same protocol, serving only the Zinn® Ads tools.

     The "Zinn® Ads" listing in the Claude and ChatGPT directories (docs/925 §1b). Same JSON-RPC 2.0
    protocol as `/v1/mcp`, but `tools/list` and `tools/call` cover only the `ads_*` tools (any other
    tool answers *unknown tool*), and `resources/list` and `prompts/list` are empty. Authenticated
    **only** by an OAuth access token issued for this URL (RFC 8707 `resource`): a token issued for
    `/v1/mcp`, or a pasted `zmcp_…` token, is refused with `401`, and a token issued here is refused at
    `/v1/mcp`. The consent screen for this resource offers only the Zinn® Ads permissions.

    Args:
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]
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
    client: AuthenticatedClient,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Any | Error | JsonRpcResponse | list[JsonRpcResponse] | None:
    """The Zinn® Ads MCP endpoint — the same protocol, serving only the Zinn® Ads tools.

     The "Zinn® Ads" listing in the Claude and ChatGPT directories (docs/925 §1b). Same JSON-RPC 2.0
    protocol as `/v1/mcp`, but `tools/list` and `tools/call` cover only the `ads_*` tools (any other
    tool answers *unknown tool*), and `resources/list` and `prompts/list` are empty. Authenticated
    **only** by an OAuth access token issued for this URL (RFC 8707 `resource`): a token issued for
    `/v1/mcp`, or a pasted `zmcp_…` token, is refused with `401`, and a token issued here is refused at
    `/v1/mcp`. The consent screen for this resource offers only the Zinn® Ads permissions.

    Args:
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | JsonRpcResponse | list[JsonRpcResponse]
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]:
    """The Zinn® Ads MCP endpoint — the same protocol, serving only the Zinn® Ads tools.

     The "Zinn® Ads" listing in the Claude and ChatGPT directories (docs/925 §1b). Same JSON-RPC 2.0
    protocol as `/v1/mcp`, but `tools/list` and `tools/call` cover only the `ads_*` tools (any other
    tool answers *unknown tool*), and `resources/list` and `prompts/list` are empty. Authenticated
    **only** by an OAuth access token issued for this URL (RFC 8707 `resource`): a token issued for
    `/v1/mcp`, or a pasted `zmcp_…` token, is refused with `401`, and a token issued here is refused at
    `/v1/mcp`. The consent screen for this resource offers only the Zinn® Ads permissions.

    Args:
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Any | Error | JsonRpcResponse | list[JsonRpcResponse] | None:
    """The Zinn® Ads MCP endpoint — the same protocol, serving only the Zinn® Ads tools.

     The "Zinn® Ads" listing in the Claude and ChatGPT directories (docs/925 §1b). Same JSON-RPC 2.0
    protocol as `/v1/mcp`, but `tools/list` and `tools/call` cover only the `ads_*` tools (any other
    tool answers *unknown tool*), and `resources/list` and `prompts/list` are empty. Authenticated
    **only** by an OAuth access token issued for this URL (RFC 8707 `resource`): a token issued for
    `/v1/mcp`, or a pasted `zmcp_…` token, is refused with `401`, and a token issued here is refused at
    `/v1/mcp`. The consent screen for this resource offers only the Zinn® Ads permissions.

    Args:
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | JsonRpcResponse | list[JsonRpcResponse]
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
