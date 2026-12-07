from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_logs import ComputeServerLogs
from ...models.error import Error
from ...models.get_compute_server_logs_source import GetComputeServerLogsSource
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    source: GetComputeServerLogsSource,
    lines: int | Unset = 200,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_source = source.value
    params["source"] = json_source

    params["lines"] = lines

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/server-logs".format(
            server_id=quote(str(server_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerLogs | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerLogs.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerLogs | Error]:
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
    source: GetComputeServerLogsSource,
    lines: int | Unset = 200,
) -> Response[ComputeServerLogs | Error]:
    """The newest lines of one of your server's own logs.

     Asks the server, live, for the newest `lines` (1 to 1000, default 200) of one log: `web_error` (the
    web server's error log), `database` (the database service's journal), `sign_in` (SSH sign-ins) or
    `system` (system warnings and errors). `reason` is `null` on a reading, `not_managed` when the
    platform does not run this server as a site host, `log_not_present` or `log_unreadable` when that
    log is not there or cannot be opened, or `unreadable` when the server did not answer; an unread log
    is never reported as an empty one. Read only. Requires `sites.panel_access`; `404` for a server that
    is not the caller's; `422` for an unknown `source` or a `lines` out of range.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (GetComputeServerLogsSource):
        lines (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLogs | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        source=source,
        lines=lines,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    source: GetComputeServerLogsSource,
    lines: int | Unset = 200,
) -> ComputeServerLogs | Error | None:
    """The newest lines of one of your server's own logs.

     Asks the server, live, for the newest `lines` (1 to 1000, default 200) of one log: `web_error` (the
    web server's error log), `database` (the database service's journal), `sign_in` (SSH sign-ins) or
    `system` (system warnings and errors). `reason` is `null` on a reading, `not_managed` when the
    platform does not run this server as a site host, `log_not_present` or `log_unreadable` when that
    log is not there or cannot be opened, or `unreadable` when the server did not answer; an unread log
    is never reported as an empty one. Read only. Requires `sites.panel_access`; `404` for a server that
    is not the caller's; `422` for an unknown `source` or a `lines` out of range.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (GetComputeServerLogsSource):
        lines (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLogs | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        source=source,
        lines=lines,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    source: GetComputeServerLogsSource,
    lines: int | Unset = 200,
) -> Response[ComputeServerLogs | Error]:
    """The newest lines of one of your server's own logs.

     Asks the server, live, for the newest `lines` (1 to 1000, default 200) of one log: `web_error` (the
    web server's error log), `database` (the database service's journal), `sign_in` (SSH sign-ins) or
    `system` (system warnings and errors). `reason` is `null` on a reading, `not_managed` when the
    platform does not run this server as a site host, `log_not_present` or `log_unreadable` when that
    log is not there or cannot be opened, or `unreadable` when the server did not answer; an unread log
    is never reported as an empty one. Read only. Requires `sites.panel_access`; `404` for a server that
    is not the caller's; `422` for an unknown `source` or a `lines` out of range.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (GetComputeServerLogsSource):
        lines (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLogs | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        source=source,
        lines=lines,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    source: GetComputeServerLogsSource,
    lines: int | Unset = 200,
) -> ComputeServerLogs | Error | None:
    """The newest lines of one of your server's own logs.

     Asks the server, live, for the newest `lines` (1 to 1000, default 200) of one log: `web_error` (the
    web server's error log), `database` (the database service's journal), `sign_in` (SSH sign-ins) or
    `system` (system warnings and errors). `reason` is `null` on a reading, `not_managed` when the
    platform does not run this server as a site host, `log_not_present` or `log_unreadable` when that
    log is not there or cannot be opened, or `unreadable` when the server did not answer; an unread log
    is never reported as an empty one. Read only. Requires `sites.panel_access`; `404` for a server that
    is not the caller's; `422` for an unknown `source` or a `lines` out of range.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        source (GetComputeServerLogsSource):
        lines (int | Unset):  Default: 200.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLogs | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            source=source,
            lines=lines,
        )
    ).parsed
