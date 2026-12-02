from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.release_site_plugin_update_hold_response_200 import ReleaseSitePluginUpdateHoldResponse200
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    hold_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/plugin-guard/holds/{hold_id}/release".format(
            site_id=quote(str(site_id), safe=""),
            hold_id=quote(str(hold_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReleaseSitePluginUpdateHoldResponse200 | None:
    if response.status_code == 200:
        response_200 = ReleaseSitePluginUpdateHoldResponse200.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReleaseSitePluginUpdateHoldResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    hold_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReleaseSitePluginUpdateHoldResponse200]:
    """Release an update hold on your site so the held version can be applied again.

     L06 s1014 (docs/1027 §4). Only this site's own holds (a hold on every site is our team's to
    release). Requires `sites.panel_access`: releasing lets a version that broke this site be applied
    again. Audit-logged as `site.plugin_guard.hold_released`.

    Args:
        site_id (UUID):
        hold_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseSitePluginUpdateHoldResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hold_id=hold_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    hold_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReleaseSitePluginUpdateHoldResponse200 | None:
    """Release an update hold on your site so the held version can be applied again.

     L06 s1014 (docs/1027 §4). Only this site's own holds (a hold on every site is our team's to
    release). Requires `sites.panel_access`: releasing lets a version that broke this site be applied
    again. Audit-logged as `site.plugin_guard.hold_released`.

    Args:
        site_id (UUID):
        hold_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseSitePluginUpdateHoldResponse200
    """

    return sync_detailed(
        site_id=site_id,
        hold_id=hold_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    hold_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ReleaseSitePluginUpdateHoldResponse200]:
    """Release an update hold on your site so the held version can be applied again.

     L06 s1014 (docs/1027 §4). Only this site's own holds (a hold on every site is our team's to
    release). Requires `sites.panel_access`: releasing lets a version that broke this site be applied
    again. Audit-logged as `site.plugin_guard.hold_released`.

    Args:
        site_id (UUID):
        hold_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReleaseSitePluginUpdateHoldResponse200]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        hold_id=hold_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    hold_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | ReleaseSitePluginUpdateHoldResponse200 | None:
    """Release an update hold on your site so the held version can be applied again.

     L06 s1014 (docs/1027 §4). Only this site's own holds (a hold on every site is our team's to
    release). Requires `sites.panel_access`: releasing lets a version that broke this site be applied
    again. Audit-logged as `site.plugin_guard.hold_released`.

    Args:
        site_id (UUID):
        hold_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReleaseSitePluginUpdateHoldResponse200
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            hold_id=hold_id,
            client=client,
        )
    ).parsed
