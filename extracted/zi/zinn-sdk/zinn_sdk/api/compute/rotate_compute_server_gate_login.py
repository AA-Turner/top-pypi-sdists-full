from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_gate_login import ComputeServerGateLogin
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/gate-login/rotate".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerGateLogin | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServerGateLogin.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[ComputeServerGateLogin | Error]:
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
) -> Response[ComputeServerGateLogin | Error]:
    """Rotate a managed server's monitoring login.

     Gives the server a new monitoring login, keeps the old one working beside it and asks the server to
    pick the new one up. The old login is retired as soon as the server has sent data with the new one,
    or after 24 hours (then the server needs a re-enrol and our team is alerted). Idempotent while a
    rotate is in progress. Requires `sites.restart`; nothing restarts. Audited as
    `compute.server.gate_login_rotated`, without any password.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerGateLogin | Error]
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
) -> ComputeServerGateLogin | Error | None:
    """Rotate a managed server's monitoring login.

     Gives the server a new monitoring login, keeps the old one working beside it and asks the server to
    pick the new one up. The old login is retired as soon as the server has sent data with the new one,
    or after 24 hours (then the server needs a re-enrol and our team is alerted). Idempotent while a
    rotate is in progress. Requires `sites.restart`; nothing restarts. Audited as
    `compute.server.gate_login_rotated`, without any password.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerGateLogin | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerGateLogin | Error]:
    """Rotate a managed server's monitoring login.

     Gives the server a new monitoring login, keeps the old one working beside it and asks the server to
    pick the new one up. The old login is retired as soon as the server has sent data with the new one,
    or after 24 hours (then the server needs a re-enrol and our team is alerted). Idempotent while a
    rotate is in progress. Requires `sites.restart`; nothing restarts. Audited as
    `compute.server.gate_login_rotated`, without any password.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerGateLogin | Error]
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
) -> ComputeServerGateLogin | Error | None:
    """Rotate a managed server's monitoring login.

     Gives the server a new monitoring login, keeps the old one working beside it and asks the server to
    pick the new one up. The old login is retired as soon as the server has sent data with the new one,
    or after 24 hours (then the server needs a re-enrol and our team is alerted). Idempotent while a
    rotate is in progress. Requires `sites.restart`; nothing restarts. Audited as
    `compute.server.gate_login_rotated`, without any password.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerGateLogin | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
