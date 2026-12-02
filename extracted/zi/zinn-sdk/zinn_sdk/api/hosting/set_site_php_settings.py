from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_settings import SitePhpSettings
from ...models.site_php_settings_update import SitePhpSettingsUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePhpSettingsUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/php-settings".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePhpSettings | None:
    if response.status_code == 200:
        response_200 = SitePhpSettings.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SitePhpSettings]:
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
    body: SitePhpSettingsUpdate,
) -> Response[Error | SitePhpSettings]:
    """Set a site's PHP extensions and php.ini settings.

     Applies the **complete** desired state. An omitted name is cleared — deliberately not a PATCH,
    because "return this to the platform default" and "pin it to the value that default happens to have
    today" are different intentions and only a whole-set write can express the first.

    The change is **pushed to the machine as part of this call and read back**, so a `200` means the
    interpreter a visitor's request runs has actually loaded it. A value the box quietly declined is a
    failure here, never a success the customer discovers is untrue later.

    A value above the plan's ceiling is a `422` **naming the plan and the tier that would allow it**, so
    the panel can offer the upgrade rather than showing a dead end. A staff-only directive is also a
    `422` and not a `403`: the caller is entitled to change PHP settings, and this particular one is not
    among them — a `403` reads as "you need a different key" and sends them to support to ask for one
    that does not exist. Requires `sites.view` + `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpSettingsUpdate): The **complete** desired state. An omitted key is left
            alone; an omitted *member* of a key that IS present is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpSettings]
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
    body: SitePhpSettingsUpdate,
) -> Error | SitePhpSettings | None:
    """Set a site's PHP extensions and php.ini settings.

     Applies the **complete** desired state. An omitted name is cleared — deliberately not a PATCH,
    because "return this to the platform default" and "pin it to the value that default happens to have
    today" are different intentions and only a whole-set write can express the first.

    The change is **pushed to the machine as part of this call and read back**, so a `200` means the
    interpreter a visitor's request runs has actually loaded it. A value the box quietly declined is a
    failure here, never a success the customer discovers is untrue later.

    A value above the plan's ceiling is a `422` **naming the plan and the tier that would allow it**, so
    the panel can offer the upgrade rather than showing a dead end. A staff-only directive is also a
    `422` and not a `403`: the caller is entitled to change PHP settings, and this particular one is not
    among them — a `403` reads as "you need a different key" and sends them to support to ask for one
    that does not exist. Requires `sites.view` + `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpSettingsUpdate): The **complete** desired state. An omitted key is left
            alone; an omitted *member* of a key that IS present is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpSettings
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
    body: SitePhpSettingsUpdate,
) -> Response[Error | SitePhpSettings]:
    """Set a site's PHP extensions and php.ini settings.

     Applies the **complete** desired state. An omitted name is cleared — deliberately not a PATCH,
    because "return this to the platform default" and "pin it to the value that default happens to have
    today" are different intentions and only a whole-set write can express the first.

    The change is **pushed to the machine as part of this call and read back**, so a `200` means the
    interpreter a visitor's request runs has actually loaded it. A value the box quietly declined is a
    failure here, never a success the customer discovers is untrue later.

    A value above the plan's ceiling is a `422` **naming the plan and the tier that would allow it**, so
    the panel can offer the upgrade rather than showing a dead end. A staff-only directive is also a
    `422` and not a `403`: the caller is entitled to change PHP settings, and this particular one is not
    among them — a `403` reads as "you need a different key" and sends them to support to ask for one
    that does not exist. Requires `sites.view` + `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpSettingsUpdate): The **complete** desired state. An omitted key is left
            alone; an omitted *member* of a key that IS present is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpSettings]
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
    body: SitePhpSettingsUpdate,
) -> Error | SitePhpSettings | None:
    """Set a site's PHP extensions and php.ini settings.

     Applies the **complete** desired state. An omitted name is cleared — deliberately not a PATCH,
    because "return this to the platform default" and "pin it to the value that default happens to have
    today" are different intentions and only a whole-set write can express the first.

    The change is **pushed to the machine as part of this call and read back**, so a `200` means the
    interpreter a visitor's request runs has actually loaded it. A value the box quietly declined is a
    failure here, never a success the customer discovers is untrue later.

    A value above the plan's ceiling is a `422` **naming the plan and the tier that would allow it**, so
    the panel can offer the upgrade rather than showing a dead end. A staff-only directive is also a
    `422` and not a `403`: the caller is entitled to change PHP settings, and this particular one is not
    among them — a `403` reads as "you need a different key" and sends them to support to ask for one
    that does not exist. Requires `sites.view` + `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpSettingsUpdate): The **complete** desired state. An omitted key is left
            alone; an omitted *member* of a key that IS present is cleared.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpSettings
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
