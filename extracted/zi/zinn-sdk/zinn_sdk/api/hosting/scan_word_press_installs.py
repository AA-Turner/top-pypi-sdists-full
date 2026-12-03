from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_install_scan import WordPressInstallScan
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/installs/scan".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressInstallScan | None:
    if response.status_code == 200:
        response_200 = WordPressInstallScan.from_dict(response.json())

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
) -> Response[Error | WordPressInstallScan]:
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
) -> Response[Error | WordPressInstallScan]:
    """Find other WordPress copies in a site's sub-folders.

     Looks below the site's document root (up to five folders deep, skipping `wp-content`) for every `wp-
    config.php` and names each WordPress copy it finds, with its version and address when WordPress
    reports them. The site's own WordPress at the document root is not listed: it is managed already.
    Read only; nothing is changed.

    A POST because it runs a command on the server as the site's account. Each copy that is already
    managed here carries its `installId`. `422` on a hosting platform that does not offer this. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressInstallScan]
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
) -> Error | WordPressInstallScan | None:
    """Find other WordPress copies in a site's sub-folders.

     Looks below the site's document root (up to five folders deep, skipping `wp-content`) for every `wp-
    config.php` and names each WordPress copy it finds, with its version and address when WordPress
    reports them. The site's own WordPress at the document root is not listed: it is managed already.
    Read only; nothing is changed.

    A POST because it runs a command on the server as the site's account. Each copy that is already
    managed here carries its `installId`. `422` on a hosting platform that does not offer this. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressInstallScan
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressInstallScan]:
    """Find other WordPress copies in a site's sub-folders.

     Looks below the site's document root (up to five folders deep, skipping `wp-content`) for every `wp-
    config.php` and names each WordPress copy it finds, with its version and address when WordPress
    reports them. The site's own WordPress at the document root is not listed: it is managed already.
    Read only; nothing is changed.

    A POST because it runs a command on the server as the site's account. Each copy that is already
    managed here carries its `installId`. `422` on a hosting platform that does not offer this. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressInstallScan]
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
) -> Error | WordPressInstallScan | None:
    """Find other WordPress copies in a site's sub-folders.

     Looks below the site's document root (up to five folders deep, skipping `wp-content`) for every `wp-
    config.php` and names each WordPress copy it finds, with its version and address when WordPress
    reports them. The site's own WordPress at the document root is not listed: it is managed already.
    Read only; nothing is changed.

    A POST because it runs a command on the server as the site's account. Each copy that is already
    managed here carries its `installId`. `422` on a hosting platform that does not offer this. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressInstallScan
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
