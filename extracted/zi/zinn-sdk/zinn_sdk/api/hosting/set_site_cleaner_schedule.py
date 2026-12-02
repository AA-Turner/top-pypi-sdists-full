from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_cleaner_schedule_body import SetSiteCleanerScheduleBody
from ...models.site_cleaner import SiteCleaner
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteCleanerScheduleBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cleaner/schedule".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteCleaner | None:
    if response.status_code == 200:
        response_200 = SiteCleaner.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteCleaner]:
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
    body: SetSiteCleanerScheduleBody,
) -> Response[Error | SiteCleaner]:
    """Set a site's scheduled clean.

     Turns the scheduled clean `off`, or on `daily`, `weekly` or `monthly`. A scheduled clean removes
    every default-ticked item except the ids in `skip`, with the same backup first and roll-back as a
    manual clean. Turning a schedule on needs the add-on; `off` always works. Requires `sites.view` and
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCleanerScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
    body: SetSiteCleanerScheduleBody,
) -> Error | SiteCleaner | None:
    """Set a site's scheduled clean.

     Turns the scheduled clean `off`, or on `daily`, `weekly` or `monthly`. A scheduled clean removes
    every default-ticked item except the ids in `skip`, with the same backup first and roll-back as a
    manual clean. Turning a schedule on needs the add-on; `off` always works. Requires `sites.view` and
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCleanerScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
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
    body: SetSiteCleanerScheduleBody,
) -> Response[Error | SiteCleaner]:
    """Set a site's scheduled clean.

     Turns the scheduled clean `off`, or on `daily`, `weekly` or `monthly`. A scheduled clean removes
    every default-ticked item except the ids in `skip`, with the same backup first and roll-back as a
    manual clean. Turning a schedule on needs the add-on; `off` always works. Requires `sites.view` and
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCleanerScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCleaner]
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
    body: SetSiteCleanerScheduleBody,
) -> Error | SiteCleaner | None:
    """Set a site's scheduled clean.

     Turns the scheduled clean `off`, or on `daily`, `weekly` or `monthly`. A scheduled clean removes
    every default-ticked item except the ids in `skip`, with the same backup first and roll-back as a
    manual clean. Turning a schedule on needs the add-on; `off` always works. Requires `sites.view` and
    `hosting.backup.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteCleanerScheduleBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCleaner
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
