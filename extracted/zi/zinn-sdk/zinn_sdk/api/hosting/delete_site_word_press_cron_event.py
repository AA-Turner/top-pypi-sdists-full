from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.delete_site_word_press_cron_event_body import DeleteSiteWordPressCronEventBody
from ...models.error import Error
from ...models.site_word_press_cron_event_list import SiteWordPressCronEventList
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: DeleteSiteWordPressCronEventBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/cron/delete".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressCronEventList | None:
    if response.status_code == 200:
        response_200 = SiteWordPressCronEventList.from_dict(response.json())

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
) -> Response[Error | SiteWordPressCronEventList]:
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
    body: DeleteSiteWordPressCronEventBody,
) -> Response[Error | SiteWordPressCronEventList]:
    """Delete one scheduled WordPress task.

     Removes every scheduled event of one named hook, each with its own arguments, and returns the queue
    as it then reads. A plugin that needs the task may schedule it again the next time it loads; that is
    WordPress working as designed.

    ⚖️ Locked on a trial ([A265]/[A070]): the tasks WordPress already has keep running, changing them is
    a paid feature — `422 refusal.cron.paidOnly` (or `refusal.cron.planExcludes`) before the site is
    touched; the GET's `edit_unavailable_reason` says so in advance. A hook that has gone is named back.
    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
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
    body: DeleteSiteWordPressCronEventBody,
) -> Error | SiteWordPressCronEventList | None:
    """Delete one scheduled WordPress task.

     Removes every scheduled event of one named hook, each with its own arguments, and returns the queue
    as it then reads. A plugin that needs the task may schedule it again the next time it loads; that is
    WordPress working as designed.

    ⚖️ Locked on a trial ([A265]/[A070]): the tasks WordPress already has keep running, changing them is
    a paid feature — `422 refusal.cron.paidOnly` (or `refusal.cron.planExcludes`) before the site is
    touched; the GET's `edit_unavailable_reason` says so in advance. A hook that has gone is named back.
    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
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
    body: DeleteSiteWordPressCronEventBody,
) -> Response[Error | SiteWordPressCronEventList]:
    """Delete one scheduled WordPress task.

     Removes every scheduled event of one named hook, each with its own arguments, and returns the queue
    as it then reads. A plugin that needs the task may schedule it again the next time it loads; that is
    WordPress working as designed.

    ⚖️ Locked on a trial ([A265]/[A070]): the tasks WordPress already has keep running, changing them is
    a paid feature — `422 refusal.cron.paidOnly` (or `refusal.cron.planExcludes`) before the site is
    touched; the GET's `edit_unavailable_reason` says so in advance. A hook that has gone is named back.
    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressCronEventList]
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
    body: DeleteSiteWordPressCronEventBody,
) -> Error | SiteWordPressCronEventList | None:
    """Delete one scheduled WordPress task.

     Removes every scheduled event of one named hook, each with its own arguments, and returns the queue
    as it then reads. A plugin that needs the task may schedule it again the next time it loads; that is
    WordPress working as designed.

    ⚖️ Locked on a trial ([A265]/[A070]): the tasks WordPress already has keep running, changing them is
    a paid feature — `422 refusal.cron.paidOnly` (or `refusal.cron.planExcludes`) before the site is
    touched; the GET's `edit_unavailable_reason` says so in advance. A hook that has gone is named back.
    Refused where `wp_cron` is `false`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (DeleteSiteWordPressCronEventBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressCronEventList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
