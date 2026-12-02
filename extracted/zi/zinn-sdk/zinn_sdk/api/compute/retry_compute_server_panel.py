from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server import ComputeServer
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/panel/retry".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ComputeServer | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServer.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServer | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Retry the Zinn® panel's setup on a server.

     Start the Zinn® panel's setup again on a server ordered with the panel whose setup failed
    (`panel_state` is `failed`). Each retry is a fresh setup run; a second request while one is running
    is refused, so a double click starts one setup. A server whose setup is running or done, a bare
    server, or one whose operating system the panel cannot be installed on returns 422 and changes
    nothing. Costs nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServer | Error | None:
    """Retry the Zinn® panel's setup on a server.

     Start the Zinn® panel's setup again on a server ordered with the panel whose setup failed
    (`panel_state` is `failed`). Each retry is a fresh setup run; a second request while one is running
    is refused, so a double click starts one setup. A server whose setup is running or done, a bare
    server, or one whose operating system the panel cannot be installed on returns 422 and changes
    nothing. Costs nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServer | Error]:
    """Retry the Zinn® panel's setup on a server.

     Start the Zinn® panel's setup again on a server ordered with the panel whose setup failed
    (`panel_state` is `failed`). Each retry is a fresh setup run; a second request while one is running
    is refused, so a double click starts one setup. A server whose setup is running or done, a bare
    server, or one whose operating system the panel cannot be installed on returns 422 and changes
    nothing. Costs nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServer | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServer | Error | None:
    """Retry the Zinn® panel's setup on a server.

     Start the Zinn® panel's setup again on a server ordered with the panel whose setup failed
    (`panel_state` is `failed`). Each retry is a fresh setup run; a second request while one is running
    is refused, so a double click starts one setup. A server whose setup is running or done, a bare
    server, or one whose operating system the panel cannot be installed on returns 422 and changes
    nothing. Costs nothing. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServer | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
