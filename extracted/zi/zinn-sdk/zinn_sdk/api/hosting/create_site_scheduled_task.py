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
    *,
    body: SiteScheduledTaskWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/scheduled-tasks".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteScheduledTask | None:
    if response.status_code == 201:
        response_201 = SiteScheduledTask.from_dict(response.json())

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
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Response[Error | SiteScheduledTask]:
    """Create a scheduled task on a site.

     Adds a task and writes it to the site's server in the same request; if the server refuses, nothing
    is kept. Refused with a `422` naming the fix for: a schedule more often than every 5 minutes
    (checked across the whole day, including :55 to :00), a multi-line or over-long command, a PHP path
    outside the site folder, an address that is not http(s), a kind the site cannot run, 20 tasks on the
    site or 500 on the account, or a plan without scheduled tasks. A `*/N` minute field is moved to a
    fixed offset inside its window (`schedule` in the answer is what runs).

    The old body (`schedule` + `command` only) still works and creates a `command` task. Audited as
    `site.cron.created`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
    body: SiteScheduledTaskWrite,
) -> Error | SiteScheduledTask | None:
    """Create a scheduled task on a site.

     Adds a task and writes it to the site's server in the same request; if the server refuses, nothing
    is kept. Refused with a `422` naming the fix for: a schedule more often than every 5 minutes
    (checked across the whole day, including :55 to :00), a multi-line or over-long command, a PHP path
    outside the site folder, an address that is not http(s), a kind the site cannot run, 20 tasks on the
    site or 500 on the account, or a plan without scheduled tasks. A `*/N` minute field is moved to a
    fixed offset inside its window (`schedule` in the answer is what runs).

    The old body (`schedule` + `command` only) still works and creates a `command` task. Audited as
    `site.cron.created`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Response[Error | SiteScheduledTask]:
    """Create a scheduled task on a site.

     Adds a task and writes it to the site's server in the same request; if the server refuses, nothing
    is kept. Refused with a `422` naming the fix for: a schedule more often than every 5 minutes
    (checked across the whole day, including :55 to :00), a multi-line or over-long command, a PHP path
    outside the site folder, an address that is not http(s), a kind the site cannot run, 20 tasks on the
    site or 500 on the account, or a plan without scheduled tasks. A `*/N` minute field is moved to a
    fixed offset inside its window (`schedule` in the answer is what runs).

    The old body (`schedule` + `command` only) still works and creates a `command` task. Audited as
    `site.cron.created`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteScheduledTaskWrite,
) -> Error | SiteScheduledTask | None:
    """Create a scheduled task on a site.

     Adds a task and writes it to the site's server in the same request; if the server refuses, nothing
    is kept. Refused with a `422` naming the fix for: a schedule more often than every 5 minutes
    (checked across the whole day, including :55 to :00), a multi-line or over-long command, a PHP path
    outside the site folder, an address that is not http(s), a kind the site cannot run, 20 tasks on the
    site or 500 on the account, or a plan without scheduled tasks. A `*/N` minute field is moved to a
    fixed offset inside its window (`schedule` in the answer is what runs).

    The old body (`schedule` + `command` only) still works and creates a `command` task. Audited as
    `site.cron.created`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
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
            client=client,
            body=body,
        )
    ).parsed
