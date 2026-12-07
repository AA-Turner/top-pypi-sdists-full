from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_cli_console import ApplicationCliConsole
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/application-cli".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationCliConsole | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationCliConsole.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ApplicationCliConsole | Error]:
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
) -> Response[ApplicationCliConsole | Error]:
    """The application's own console on a site, and the commands it runs.

     Which console the application installed on this site ships (Nextcloud and ownCloud `occ`, Joomla
    `cli/joomla.php`, MediaWiki `maintenance/run.php`, phpBB `bin/phpbbcli.php`, Matomo `console`,
    TYPO3, Concrete CMS) and the two command lists the panel runs: reads run as typed, writes only when
    confirmed. Requires `sites.view` and `sites.panel_access` in the site's organisation. **404** for a
    site whose application has no console in the panel (WordPress has its own, `runSiteWordPressCli`).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationCliConsole | Error]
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
) -> ApplicationCliConsole | Error | None:
    """The application's own console on a site, and the commands it runs.

     Which console the application installed on this site ships (Nextcloud and ownCloud `occ`, Joomla
    `cli/joomla.php`, MediaWiki `maintenance/run.php`, phpBB `bin/phpbbcli.php`, Matomo `console`,
    TYPO3, Concrete CMS) and the two command lists the panel runs: reads run as typed, writes only when
    confirmed. Requires `sites.view` and `sites.panel_access` in the site's organisation. **404** for a
    site whose application has no console in the panel (WordPress has its own, `runSiteWordPressCli`).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationCliConsole | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApplicationCliConsole | Error]:
    """The application's own console on a site, and the commands it runs.

     Which console the application installed on this site ships (Nextcloud and ownCloud `occ`, Joomla
    `cli/joomla.php`, MediaWiki `maintenance/run.php`, phpBB `bin/phpbbcli.php`, Matomo `console`,
    TYPO3, Concrete CMS) and the two command lists the panel runs: reads run as typed, writes only when
    confirmed. Requires `sites.view` and `sites.panel_access` in the site's organisation. **404** for a
    site whose application has no console in the panel (WordPress has its own, `runSiteWordPressCli`).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationCliConsole | Error]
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
) -> ApplicationCliConsole | Error | None:
    """The application's own console on a site, and the commands it runs.

     Which console the application installed on this site ships (Nextcloud and ownCloud `occ`, Joomla
    `cli/joomla.php`, MediaWiki `maintenance/run.php`, phpBB `bin/phpbbcli.php`, Matomo `console`,
    TYPO3, Concrete CMS) and the two command lists the panel runs: reads run as typed, writes only when
    confirmed. Requires `sites.view` and `sites.panel_access` in the site's organisation. **404** for a
    site whose application has no console in the panel (WordPress has its own, `runSiteWordPressCli`).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationCliConsole | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
