from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_scheduled_task import SiteScheduledTask
from ...models.site_scheduled_task_write import SiteScheduledTaskWrite
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    task_id: str,
    *,
    body: SiteScheduledTaskWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/scheduled-tasks/{task_id}".format(
            site_id=quote(str(site_id), safe=""),
            task_id=quote(str(task_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteScheduledTask | None:
    if response.status_code == 200:
        response_200 = SiteScheduledTask.from_dict(response.json())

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
) -> Response[Error | SiteScheduledTask]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    task_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Response[Error | SiteScheduledTask]:
    """Change a site's scheduled task.

     Changes the fields given and keeps the others (a full body, as older clients send, therefore behaves
    as before). `enabled: false` switches the task off on the server and keeps it listed; a task our
    team paused (`paused_reason: staff`) cannot be switched back on here. The same validation as
    `createSiteScheduledTask`. Only tasks managed here (`source: panel`) can be changed. Audited as
    `site.cron.updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        body (SiteScheduledTaskWrite): The fields of a task. On create, `name`, `kind` and
            `schedule` are expected (`kind` defaults to `command` and `name` to "Scheduled task" for
            older clients that send only `schedule` + `command`). On update, only the fields given
            change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteScheduledTask]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        task_id=task_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    task_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Error | SiteScheduledTask | None:
    """Change a site's scheduled task.

     Changes the fields given and keeps the others (a full body, as older clients send, therefore behaves
    as before). `enabled: false` switches the task off on the server and keeps it listed; a task our
    team paused (`paused_reason: staff`) cannot be switched back on here. The same validation as
    `createSiteScheduledTask`. Only tasks managed here (`source: panel`) can be changed. Audited as
    `site.cron.updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        body (SiteScheduledTaskWrite): The fields of a task. On create, `name`, `kind` and
            `schedule` are expected (`kind` defaults to `command` and `name` to "Scheduled task" for
            older clients that send only `schedule` + `command`). On update, only the fields given
            change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteScheduledTask
    """

    return sync_detailed(
        site_id=site_id,
        task_id=task_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    task_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Response[Error | SiteScheduledTask]:
    """Change a site's scheduled task.

     Changes the fields given and keeps the others (a full body, as older clients send, therefore behaves
    as before). `enabled: false` switches the task off on the server and keeps it listed; a task our
    team paused (`paused_reason: staff`) cannot be switched back on here. The same validation as
    `createSiteScheduledTask`. Only tasks managed here (`source: panel`) can be changed. Audited as
    `site.cron.updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        body (SiteScheduledTaskWrite): The fields of a task. On create, `name`, `kind` and
            `schedule` are expected (`kind` defaults to `command` and `name` to "Scheduled task" for
            older clients that send only `schedule` + `command`). On update, only the fields given
            change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteScheduledTask]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        task_id=task_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    task_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Error | SiteScheduledTask | None:
    """Change a site's scheduled task.

     Changes the fields given and keeps the others (a full body, as older clients send, therefore behaves
    as before). `enabled: false` switches the task off on the server and keeps it listed; a task our
    team paused (`paused_reason: staff`) cannot be switched back on here. The same validation as
    `createSiteScheduledTask`. Only tasks managed here (`source: panel`) can be changed. Audited as
    `site.cron.updated`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        task_id (str):
        body (SiteScheduledTaskWrite): The fields of a task. On create, `name`, `kind` and
            `schedule` are expected (`kind` defaults to `command` and `name` to "Scheduled task" for
            older clients that send only `schedule` + `command`). On update, only the fields given
            change.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteScheduledTask
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            task_id=task_id,
            client=client,
            body=body,
        )
    ).parsed
