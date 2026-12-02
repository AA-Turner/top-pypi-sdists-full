from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_scheduled_task_list import SiteScheduledTaskList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/scheduled-tasks".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteScheduledTaskList | None:
    if response.status_code == 200:
        response_200 = SiteScheduledTaskList.from_dict(response.json())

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
) -> Response[Error | SiteScheduledTaskList]:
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
) -> Response[Error | SiteScheduledTaskList]:
    """List a site's scheduled tasks.

     The site's scheduled tasks (cron jobs): name, kind, what it runs, the schedule (UTC), whether it is
    on, and why it is paused if it is. Tasks managed here come first (`source: panel`); lines added to
    the crontab over SSH follow (`source: crontab`, read-only — they can be deleted here but are never
    rewritten by us).

    `kinds` lists what this site may run (`wpcron` only on WordPress, `php` not on a static site).
    `limit_per_site`/`limit_per_org` and `used`/`used_in_org` are the counts behind `can_create`;
    `permitted` is whether the plan includes scheduled tasks at all — "your plan does not include this"
    is not "you have used them all".

    Available on every hosting line whose site runs on our own servers. A task runs as the site's own
    user, inside its CageFS, from the site folder, and is stopped after 15 minutes. While the site is
    suspended its tasks are switched off on the server and come back when it is active again. Requires
    `sites.view` **and** `sites.panel_access`; `404` for a site not on our own servers.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteScheduledTaskList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteScheduledTaskList | None:
    """List a site's scheduled tasks.

     The site's scheduled tasks (cron jobs): name, kind, what it runs, the schedule (UTC), whether it is
    on, and why it is paused if it is. Tasks managed here come first (`source: panel`); lines added to
    the crontab over SSH follow (`source: crontab`, read-only — they can be deleted here but are never
    rewritten by us).

    `kinds` lists what this site may run (`wpcron` only on WordPress, `php` not on a static site).
    `limit_per_site`/`limit_per_org` and `used`/`used_in_org` are the counts behind `can_create`;
    `permitted` is whether the plan includes scheduled tasks at all — "your plan does not include this"
    is not "you have used them all".

    Available on every hosting line whose site runs on our own servers. A task runs as the site's own
    user, inside its CageFS, from the site folder, and is stopped after 15 minutes. While the site is
    suspended its tasks are switched off on the server and come back when it is active again. Requires
    `sites.view` **and** `sites.panel_access`; `404` for a site not on our own servers.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteScheduledTaskList
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteScheduledTaskList]:
    """List a site's scheduled tasks.

     The site's scheduled tasks (cron jobs): name, kind, what it runs, the schedule (UTC), whether it is
    on, and why it is paused if it is. Tasks managed here come first (`source: panel`); lines added to
    the crontab over SSH follow (`source: crontab`, read-only — they can be deleted here but are never
    rewritten by us).

    `kinds` lists what this site may run (`wpcron` only on WordPress, `php` not on a static site).
    `limit_per_site`/`limit_per_org` and `used`/`used_in_org` are the counts behind `can_create`;
    `permitted` is whether the plan includes scheduled tasks at all — "your plan does not include this"
    is not "you have used them all".

    Available on every hosting line whose site runs on our own servers. A task runs as the site's own
    user, inside its CageFS, from the site folder, and is stopped after 15 minutes. While the site is
    suspended its tasks are switched off on the server and come back when it is active again. Requires
    `sites.view` **and** `sites.panel_access`; `404` for a site not on our own servers.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteScheduledTaskList]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteScheduledTaskList | None:
    """List a site's scheduled tasks.

     The site's scheduled tasks (cron jobs): name, kind, what it runs, the schedule (UTC), whether it is
    on, and why it is paused if it is. Tasks managed here come first (`source: panel`); lines added to
    the crontab over SSH follow (`source: crontab`, read-only — they can be deleted here but are never
    rewritten by us).

    `kinds` lists what this site may run (`wpcron` only on WordPress, `php` not on a static site).
    `limit_per_site`/`limit_per_org` and `used`/`used_in_org` are the counts behind `can_create`;
    `permitted` is whether the plan includes scheduled tasks at all — "your plan does not include this"
    is not "you have used them all".

    Available on every hosting line whose site runs on our own servers. A task runs as the site's own
    user, inside its CageFS, from the site folder, and is stopped after 15 minutes. While the site is
    suspended its tasks are switched off on the server and come back when it is active again. Requires
    `sites.view` **and** `sites.panel_access`; `404` for a site not on our own servers.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteScheduledTaskList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
