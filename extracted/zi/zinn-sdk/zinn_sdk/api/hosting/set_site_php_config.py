from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_php_config import SitePhpConfig
from ...models.site_php_config_update import SitePhpConfigUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SitePhpConfigUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/php-config".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SitePhpConfig | None:
    if response.status_code == 200:
        response_200 = SitePhpConfig.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SitePhpConfig]:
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
    body: SitePhpConfigUpdate,
) -> Response[Error | SitePhpConfig]:
    """Set a site's PHP settings.

     Applies the **complete** set of overrides. An omitted name is cleared, and `{}` resets every setting
    to the machine's defaults — deliberately not a PATCH, because *"return this to the platform
    default"* and *"pin it to the value that default happens to have today"* are different intentions
    and only a whole-set write can express the first.

    Values are validated against the **machine's own published range** before the vendor sees them, so a
    bad value is refused in our words rather than failing later as an unexplained vendor error. The
    write is then **read back off the machine** and a value it quietly declined is a failure here, never
    a success the customer discovers is untrue.

    `409` when the site has no machine to hold the setting. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpConfigUpdate): The **complete** set of overrides to apply. An omitted name is
            cleared; `{}` resets every setting to the machine's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpConfig]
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
    body: SitePhpConfigUpdate,
) -> Error | SitePhpConfig | None:
    """Set a site's PHP settings.

     Applies the **complete** set of overrides. An omitted name is cleared, and `{}` resets every setting
    to the machine's defaults — deliberately not a PATCH, because *"return this to the platform
    default"* and *"pin it to the value that default happens to have today"* are different intentions
    and only a whole-set write can express the first.

    Values are validated against the **machine's own published range** before the vendor sees them, so a
    bad value is refused in our words rather than failing later as an unexplained vendor error. The
    write is then **read back off the machine** and a value it quietly declined is a failure here, never
    a success the customer discovers is untrue.

    `409` when the site has no machine to hold the setting. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpConfigUpdate): The **complete** set of overrides to apply. An omitted name is
            cleared; `{}` resets every setting to the machine's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpConfig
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
    body: SitePhpConfigUpdate,
) -> Response[Error | SitePhpConfig]:
    """Set a site's PHP settings.

     Applies the **complete** set of overrides. An omitted name is cleared, and `{}` resets every setting
    to the machine's defaults — deliberately not a PATCH, because *"return this to the platform
    default"* and *"pin it to the value that default happens to have today"* are different intentions
    and only a whole-set write can express the first.

    Values are validated against the **machine's own published range** before the vendor sees them, so a
    bad value is refused in our words rather than failing later as an unexplained vendor error. The
    write is then **read back off the machine** and a value it quietly declined is a failure here, never
    a success the customer discovers is untrue.

    `409` when the site has no machine to hold the setting. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpConfigUpdate): The **complete** set of overrides to apply. An omitted name is
            cleared; `{}` resets every setting to the machine's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePhpConfig]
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
    body: SitePhpConfigUpdate,
) -> Error | SitePhpConfig | None:
    """Set a site's PHP settings.

     Applies the **complete** set of overrides. An omitted name is cleared, and `{}` resets every setting
    to the machine's defaults — deliberately not a PATCH, because *"return this to the platform
    default"* and *"pin it to the value that default happens to have today"* are different intentions
    and only a whole-set write can express the first.

    Values are validated against the **machine's own published range** before the vendor sees them, so a
    bad value is refused in our words rather than failing later as an unexplained vendor error. The
    write is then **read back off the machine** and a value it quietly declined is a failure here, never
    a success the customer discovers is untrue.

    `409` when the site has no machine to hold the setting. Requires `sites.view` +
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SitePhpConfigUpdate): The **complete** set of overrides to apply. An omitted name is
            cleared; `{}` resets every setting to the machine's defaults.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePhpConfig
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
