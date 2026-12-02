from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_seo_settings import SiteSeoSettings
from ...models.site_seo_settings_update import SiteSeoSettingsUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteSeoSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/seo-settings".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | SiteSeoSettings | None:
    if response.status_code == 200:
        response_200 = SiteSeoSettings.from_dict(response.json())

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
        response_422 = cast(Any, None)
        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | SiteSeoSettings]:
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
    body: SiteSeoSettingsUpdate,
) -> Response[Any | Error | SiteSeoSettings]:
    """Choose the schedule, providers and visible metrics for this site.

     Sets how often this site is checked, which of your connected providers to ask, and which metrics to
    display.

    Checks may not be scheduled more often than every 12 hours. Hiding a metric changes only what is
    rendered — the reading is still taken and its history is kept, so turning it back on shows the full
    series rather than starting from today.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteSeoSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteSeoSettings]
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
    body: SiteSeoSettingsUpdate,
) -> Any | Error | SiteSeoSettings | None:
    """Choose the schedule, providers and visible metrics for this site.

     Sets how often this site is checked, which of your connected providers to ask, and which metrics to
    display.

    Checks may not be scheduled more often than every 12 hours. Hiding a metric changes only what is
    rendered — the reading is still taken and its history is kept, so turning it back on shows the full
    series rather than starting from today.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteSeoSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteSeoSettings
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
    body: SiteSeoSettingsUpdate,
) -> Response[Any | Error | SiteSeoSettings]:
    """Choose the schedule, providers and visible metrics for this site.

     Sets how often this site is checked, which of your connected providers to ask, and which metrics to
    display.

    Checks may not be scheduled more often than every 12 hours. Hiding a metric changes only what is
    rendered — the reading is still taken and its history is kept, so turning it back on shows the full
    series rather than starting from today.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteSeoSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | SiteSeoSettings]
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
    body: SiteSeoSettingsUpdate,
) -> Any | Error | SiteSeoSettings | None:
    """Choose the schedule, providers and visible metrics for this site.

     Sets how often this site is checked, which of your connected providers to ask, and which metrics to
    display.

    Checks may not be scheduled more often than every 12 hours. Hiding a metric changes only what is
    rendered — the reading is still taken and its history is kept, so turning it back on shows the full
    series rather than starting from today.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteSeoSettingsUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | SiteSeoSettings
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
