from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_scheduled_task_create import ComputeServerScheduledTaskCreate
from ...models.compute_server_scheduled_tasks import ComputeServerScheduledTasks
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerScheduledTaskCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/scheduled-tasks".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerScheduledTasks | Error | None:
    if response.status_code == 201:
        response_201 = ComputeServerScheduledTasks.from_dict(response.json())

        return response_201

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerScheduledTasks | Error]:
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
    body: ComputeServerScheduledTaskCreate,
) -> Response[ComputeServerScheduledTasks | Error]:
    """Add a scheduled task to your server's login user's crontab.

     Appends one line (`schedule` and `command`) to the login user's crontab, keeping every other line as
    it is. Adding a line that is already there changes nothing. Audit-logged. Requires
    `sites.panel_access`; `404` for a server that is not the caller's or not run by the platform; `422`
    for a schedule crond would refuse or a command with a line break; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerScheduledTaskCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerScheduledTasks | Error]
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
    body: ComputeServerScheduledTaskCreate,
) -> ComputeServerScheduledTasks | Error | None:
    """Add a scheduled task to your server's login user's crontab.

     Appends one line (`schedule` and `command`) to the login user's crontab, keeping every other line as
    it is. Adding a line that is already there changes nothing. Audit-logged. Requires
    `sites.panel_access`; `404` for a server that is not the caller's or not run by the platform; `422`
    for a schedule crond would refuse or a command with a line break; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerScheduledTaskCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerScheduledTasks | Error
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
    body: ComputeServerScheduledTaskCreate,
) -> Response[ComputeServerScheduledTasks | Error]:
    """Add a scheduled task to your server's login user's crontab.

     Appends one line (`schedule` and `command`) to the login user's crontab, keeping every other line as
    it is. Adding a line that is already there changes nothing. Audit-logged. Requires
    `sites.panel_access`; `404` for a server that is not the caller's or not run by the platform; `422`
    for a schedule crond would refuse or a command with a line break; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerScheduledTaskCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerScheduledTasks | Error]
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
    body: ComputeServerScheduledTaskCreate,
) -> ComputeServerScheduledTasks | Error | None:
    """Add a scheduled task to your server's login user's crontab.

     Appends one line (`schedule` and `command`) to the login user's crontab, keeping every other line as
    it is. Adding a line that is already there changes nothing. Audit-logged. Requires
    `sites.panel_access`; `404` for a server that is not the caller's or not run by the platform; `422`
    for a schedule crond would refuse or a command with a line break; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerScheduledTaskCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerScheduledTasks | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
