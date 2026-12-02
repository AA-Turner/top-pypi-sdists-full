from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_site_word_press_maintenance_body import SetSiteWordPressMaintenanceBody
from ...models.site_word_press_maintenance import SiteWordPressMaintenance
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SetSiteWordPressMaintenanceBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/wordpress/maintenance".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressMaintenance | None:
    if response.status_code == 200:
        response_200 = SiteWordPressMaintenance.from_dict(response.json())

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
) -> Response[Error | SiteWordPressMaintenance]:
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
    body: SetSiteWordPressMaintenanceBody,
) -> Response[Error | SiteWordPressMaintenance]:
    """Turn maintenance mode on or off.

     Hides the site behind WordPress's maintenance page, or brings it back.

    ⛔ **Confirmed by re-reading the flag**, never by acknowledging our own request. The flag is a file
    in the document root, and a write that failed on a full disk or a read-only mount exits cleanly on
    some hosts — so acknowledging would tell a customer their shop is hidden while it is serving orders,
    or the reverse.

    ⛔ `{"enabled": bool}` both ways, rather than two paths or a bare boolean body, so a client cannot
    turn maintenance mode **on** by sending a body it meant as "off".

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressMaintenanceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressMaintenance]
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
    body: SetSiteWordPressMaintenanceBody,
) -> Error | SiteWordPressMaintenance | None:
    """Turn maintenance mode on or off.

     Hides the site behind WordPress's maintenance page, or brings it back.

    ⛔ **Confirmed by re-reading the flag**, never by acknowledging our own request. The flag is a file
    in the document root, and a write that failed on a full disk or a read-only mount exits cleanly on
    some hosts — so acknowledging would tell a customer their shop is hidden while it is serving orders,
    or the reverse.

    ⛔ `{"enabled": bool}` both ways, rather than two paths or a bare boolean body, so a client cannot
    turn maintenance mode **on** by sending a body it meant as "off".

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressMaintenanceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressMaintenance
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
    body: SetSiteWordPressMaintenanceBody,
) -> Response[Error | SiteWordPressMaintenance]:
    """Turn maintenance mode on or off.

     Hides the site behind WordPress's maintenance page, or brings it back.

    ⛔ **Confirmed by re-reading the flag**, never by acknowledging our own request. The flag is a file
    in the document root, and a write that failed on a full disk or a read-only mount exits cleanly on
    some hosts — so acknowledging would tell a customer their shop is hidden while it is serving orders,
    or the reverse.

    ⛔ `{"enabled": bool}` both ways, rather than two paths or a bare boolean body, so a client cannot
    turn maintenance mode **on** by sending a body it meant as "off".

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressMaintenanceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressMaintenance]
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
    body: SetSiteWordPressMaintenanceBody,
) -> Error | SiteWordPressMaintenance | None:
    """Turn maintenance mode on or off.

     Hides the site behind WordPress's maintenance page, or brings it back.

    ⛔ **Confirmed by re-reading the flag**, never by acknowledging our own request. The flag is a file
    in the document root, and a write that failed on a full disk or a read-only mount exits cleanly on
    some hosts — so acknowledging would tell a customer their shop is hidden while it is serving orders,
    or the reverse.

    ⛔ `{"enabled": bool}` both ways, rather than two paths or a bare boolean body, so a client cannot
    turn maintenance mode **on** by sending a body it meant as "off".

    ⛔ **Fleet only** — refused where `wp_maintenance` is `false`. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetSiteWordPressMaintenanceBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressMaintenance
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
