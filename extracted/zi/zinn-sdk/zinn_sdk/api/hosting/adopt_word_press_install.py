from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.adopt_word_press_install_request import AdoptWordPressInstallRequest
from ...models.adopted_word_press_install import AdoptedWordPressInstall
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: AdoptWordPressInstallRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/installs".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdoptedWordPressInstall | Error | None:
    if response.status_code == 201:
        response_201 = AdoptedWordPressInstall.from_dict(response.json())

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
) -> Response[AdoptedWordPressInstall | Error]:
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
    body: AdoptWordPressInstallRequest,
) -> Response[AdoptedWordPressInstall | Error]:
    """Manage a sub-folder WordPress copy here.

     Adds the panel's management plugin (a must-use plugin) to the WordPress copy in `path` and records
    it, so it is listed with the site's WordPress. The copy's files, plugins, themes and database are
    otherwise left exactly as they are. `consent` must be `true`: it writes into a WordPress the
    platform did not install. Adopting a copy that is already managed refreshes its version and address.

    `422` when consent is missing, the path is not a folder below the document root, there is no
    WordPress in that folder, or the platform does not offer this. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptWordPressInstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptedWordPressInstall | Error]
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
    body: AdoptWordPressInstallRequest,
) -> AdoptedWordPressInstall | Error | None:
    """Manage a sub-folder WordPress copy here.

     Adds the panel's management plugin (a must-use plugin) to the WordPress copy in `path` and records
    it, so it is listed with the site's WordPress. The copy's files, plugins, themes and database are
    otherwise left exactly as they are. `consent` must be `true`: it writes into a WordPress the
    platform did not install. Adopting a copy that is already managed refreshes its version and address.

    `422` when consent is missing, the path is not a folder below the document root, there is no
    WordPress in that folder, or the platform does not offer this. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptWordPressInstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptedWordPressInstall | Error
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
    body: AdoptWordPressInstallRequest,
) -> Response[AdoptedWordPressInstall | Error]:
    """Manage a sub-folder WordPress copy here.

     Adds the panel's management plugin (a must-use plugin) to the WordPress copy in `path` and records
    it, so it is listed with the site's WordPress. The copy's files, plugins, themes and database are
    otherwise left exactly as they are. `consent` must be `true`: it writes into a WordPress the
    platform did not install. Adopting a copy that is already managed refreshes its version and address.

    `422` when consent is missing, the path is not a folder below the document root, there is no
    WordPress in that folder, or the platform does not offer this. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptWordPressInstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdoptedWordPressInstall | Error]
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
    body: AdoptWordPressInstallRequest,
) -> AdoptedWordPressInstall | Error | None:
    """Manage a sub-folder WordPress copy here.

     Adds the panel's management plugin (a must-use plugin) to the WordPress copy in `path` and records
    it, so it is listed with the site's WordPress. The copy's files, plugins, themes and database are
    otherwise left exactly as they are. `consent` must be `true`: it writes into a WordPress the
    platform did not install. Adopting a copy that is already managed refreshes its version and address.

    `422` when consent is missing, the path is not a folder below the document root, there is no
    WordPress in that folder, or the platform does not offer this. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AdoptWordPressInstallRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdoptedWordPressInstall | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
