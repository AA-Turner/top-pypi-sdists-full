from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.json_rpc_request import JsonRpcRequest
from ...models.json_rpc_response import JsonRpcResponse
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/ide-mcp".format(
            site_id=quote(str(site_id), safe=""),
        ),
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

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]:
    """The platform MCP server, reached from inside the site's web editor.

     A JSON-RPC 2.0 MCP endpoint — the **same** server, registry, write gate, confirmation guard, audit
    trail and spend caps as `/v1/mcp`, reached through a different door. What differs is only the
    credential: this one accepts the editor's own signed grant, so the editor can be shipped with our
    MCP server already connected without a customer's hosting jail ever holding an `McpConnection`
    token.

    The editor's own MCP client is seeded to point at the session gate on the hosting box; the gate
    attaches the grant and relays here. One request, one response — a notification (no `id`) answers
    `202` with no body, and a JSON array is accepted as a batch.

    **Deliberately narrower than a connection a customer mints themselves.** An MCP token can never out-
    scope the human who created it, and an editor grant carries that person's name rather than their
    permissions — so this connection is scoped to what the editor already is: the customer's sites,
    their control panels and their cache. Opening an editor is not a privilege escalation.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Any | Error | JsonRpcResponse | list[JsonRpcResponse] | None:
    """The platform MCP server, reached from inside the site's web editor.

     A JSON-RPC 2.0 MCP endpoint — the **same** server, registry, write gate, confirmation guard, audit
    trail and spend caps as `/v1/mcp`, reached through a different door. What differs is only the
    credential: this one accepts the editor's own signed grant, so the editor can be shipped with our
    MCP server already connected without a customer's hosting jail ever holding an `McpConnection`
    token.

    The editor's own MCP client is seeded to point at the session gate on the hosting box; the gate
    attaches the grant and relays here. One request, one response — a notification (no `id`) answers
    `202` with no body, and a JSON array is accepted as a batch.

    **Deliberately narrower than a connection a customer mints themselves.** An MCP token can never out-
    scope the human who created it, and an editor grant carries that person's name rather than their
    permissions — so this connection is scoped to what the editor already is: the customer's sites,
    their control panels and their cache. Opening an editor is not a privilege escalation.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | JsonRpcResponse | list[JsonRpcResponse]
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]:
    """The platform MCP server, reached from inside the site's web editor.

     A JSON-RPC 2.0 MCP endpoint — the **same** server, registry, write gate, confirmation guard, audit
    trail and spend caps as `/v1/mcp`, reached through a different door. What differs is only the
    credential: this one accepts the editor's own signed grant, so the editor can be shipped with our
    MCP server already connected without a customer's hosting jail ever holding an `McpConnection`
    token.

    The editor's own MCP client is seeded to point at the session gate on the hosting box; the gate
    attaches the grant and relays here. One request, one response — a notification (no `id`) answers
    `202` with no body, and a JSON array is accepted as a batch.

    **Deliberately narrower than a connection a customer mints themselves.** An MCP token can never out-
    scope the human who created it, and an editor grant carries that person's name rather than their
    permissions — so this connection is scoped to what the editor already is: the customer's sites,
    their control panels and their cache. Opening an editor is not a privilege escalation.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | JsonRpcResponse | list[JsonRpcResponse]]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: JsonRpcRequest | list[JsonRpcRequest],
) -> Any | Error | JsonRpcResponse | list[JsonRpcResponse] | None:
    """The platform MCP server, reached from inside the site's web editor.

     A JSON-RPC 2.0 MCP endpoint — the **same** server, registry, write gate, confirmation guard, audit
    trail and spend caps as `/v1/mcp`, reached through a different door. What differs is only the
    credential: this one accepts the editor's own signed grant, so the editor can be shipped with our
    MCP server already connected without a customer's hosting jail ever holding an `McpConnection`
    token.

    The editor's own MCP client is seeded to point at the session gate on the hosting box; the gate
    attaches the grant and relays here. One request, one response — a notification (no `id`) answers
    `202` with no body, and a JSON array is accepted as a batch.

    **Deliberately narrower than a connection a customer mints themselves.** An MCP token can never out-
    scope the human who created it, and an editor grant carries that person's name rather than their
    permissions — so this connection is scoped to what the editor already is: the customer's sites,
    their control panels and their cache. Opening an editor is not a privilege escalation.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (JsonRpcRequest | list[JsonRpcRequest]):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | JsonRpcResponse | list[JsonRpcResponse]
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
