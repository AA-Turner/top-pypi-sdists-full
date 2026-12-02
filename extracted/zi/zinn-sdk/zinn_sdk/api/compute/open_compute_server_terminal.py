from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_terminal_ticket import ComputeTerminalTicket
from ...models.error import Error
from ...models.open_compute_server_terminal_body import OpenComputeServerTerminalBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    body: OpenComputeServerTerminalBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/terminal".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeTerminalTicket | Error | None:
    if response.status_code == 200:
        response_200 = ComputeTerminalTicket.from_dict(response.json())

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
) -> Response[ComputeTerminalTicket | Error]:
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
    body: OpenComputeServerTerminalBody | Unset = UNSET,
) -> Response[ComputeTerminalTicket | Error]:
    """Mint a single-use ticket for one web terminal session on a server.

     ⛔⛔ **The ticket is a credential: one use, sixty seconds.** Open `wss://<this API's host><path>` and
    send it as the FIRST message — `{"type":"auth","ticket":"…","cols":N,"rows":N}` — never in the URL,
    which access logs keep. After that, binary frames are keystrokes and terminal output; text frames
    are `{"type":"resize",…}` from the client and `{"type":"status","state","code","message"}` from the
    gateway.

    The gateway logs in over SSH with the organisation's terminal key and pins the machine's host key on
    first use; a changed key is refused (`code: host_key_changed`). Every ticket, connection, failure
    and close is audit-logged — who, when, how long and how many bytes, never what was typed. `422` when
    the terminal is off, the login name is not one a server accepts, or the machine has no public
    address. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenComputeServerTerminalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTerminalTicket | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenComputeServerTerminalBody | Unset = UNSET,
) -> ComputeTerminalTicket | Error | None:
    """Mint a single-use ticket for one web terminal session on a server.

     ⛔⛔ **The ticket is a credential: one use, sixty seconds.** Open `wss://<this API's host><path>` and
    send it as the FIRST message — `{"type":"auth","ticket":"…","cols":N,"rows":N}` — never in the URL,
    which access logs keep. After that, binary frames are keystrokes and terminal output; text frames
    are `{"type":"resize",…}` from the client and `{"type":"status","state","code","message"}` from the
    gateway.

    The gateway logs in over SSH with the organisation's terminal key and pins the machine's host key on
    first use; a changed key is refused (`code: host_key_changed`). Every ticket, connection, failure
    and close is audit-logged — who, when, how long and how many bytes, never what was typed. `422` when
    the terminal is off, the login name is not one a server accepts, or the machine has no public
    address. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenComputeServerTerminalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTerminalTicket | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenComputeServerTerminalBody | Unset = UNSET,
) -> Response[ComputeTerminalTicket | Error]:
    """Mint a single-use ticket for one web terminal session on a server.

     ⛔⛔ **The ticket is a credential: one use, sixty seconds.** Open `wss://<this API's host><path>` and
    send it as the FIRST message — `{"type":"auth","ticket":"…","cols":N,"rows":N}` — never in the URL,
    which access logs keep. After that, binary frames are keystrokes and terminal output; text frames
    are `{"type":"resize",…}` from the client and `{"type":"status","state","code","message"}` from the
    gateway.

    The gateway logs in over SSH with the organisation's terminal key and pins the machine's host key on
    first use; a changed key is refused (`code: host_key_changed`). Every ticket, connection, failure
    and close is audit-logged — who, when, how long and how many bytes, never what was typed. `422` when
    the terminal is off, the login name is not one a server accepts, or the machine has no public
    address. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenComputeServerTerminalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeTerminalTicket | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OpenComputeServerTerminalBody | Unset = UNSET,
) -> ComputeTerminalTicket | Error | None:
    """Mint a single-use ticket for one web terminal session on a server.

     ⛔⛔ **The ticket is a credential: one use, sixty seconds.** Open `wss://<this API's host><path>` and
    send it as the FIRST message — `{"type":"auth","ticket":"…","cols":N,"rows":N}` — never in the URL,
    which access logs keep. After that, binary frames are keystrokes and terminal output; text frames
    are `{"type":"resize",…}` from the client and `{"type":"status","state","code","message"}` from the
    gateway.

    The gateway logs in over SSH with the organisation's terminal key and pins the machine's host key on
    first use; a changed key is refused (`code: host_key_changed`). Every ticket, connection, failure
    and close is audit-logged — who, when, how long and how many bytes, never what was typed. `422` when
    the terminal is off, the login name is not one a server accepts, or the machine has no public
    address. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (OpenComputeServerTerminalBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeTerminalTicket | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
