from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_app_checks import SiteAppChecks
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/app-checks".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteAppChecks | None:
    if response.status_code == 200:
        response_200 = SiteAppChecks.from_dict(response.json())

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
) -> Response[Error | SiteAppChecks]:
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
) -> Response[Error | SiteAppChecks]:
    """Read the app-correct health and security checks of a Joomla! or Drupal site.

     P3-119. The last reading of the checks that are true for the app the site runs (Joomla!: version,
    database, installer removed, configuration.php not world-readable, debug off; Drupal: version,
    database, settings.php not world-readable, update.php locked, errors hidden from visitors). A stored
    reading only, never a call to the server; `supported` is false for every other app, whose generic
    checks stay. A check the server did not report is `unknown`, never `pass`. `verdict` is `red` with a
    `reason` when a health check (version, database) fails. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAppChecks]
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
) -> Error | SiteAppChecks | None:
    """Read the app-correct health and security checks of a Joomla! or Drupal site.

     P3-119. The last reading of the checks that are true for the app the site runs (Joomla!: version,
    database, installer removed, configuration.php not world-readable, debug off; Drupal: version,
    database, settings.php not world-readable, update.php locked, errors hidden from visitors). A stored
    reading only, never a call to the server; `supported` is false for every other app, whose generic
    checks stay. A check the server did not report is `unknown`, never `pass`. `verdict` is `red` with a
    `reason` when a health check (version, database) fails. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAppChecks
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteAppChecks]:
    """Read the app-correct health and security checks of a Joomla! or Drupal site.

     P3-119. The last reading of the checks that are true for the app the site runs (Joomla!: version,
    database, installer removed, configuration.php not world-readable, debug off; Drupal: version,
    database, settings.php not world-readable, update.php locked, errors hidden from visitors). A stored
    reading only, never a call to the server; `supported` is false for every other app, whose generic
    checks stay. A check the server did not report is `unknown`, never `pass`. `verdict` is `red` with a
    `reason` when a health check (version, database) fails. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteAppChecks]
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
) -> Error | SiteAppChecks | None:
    """Read the app-correct health and security checks of a Joomla! or Drupal site.

     P3-119. The last reading of the checks that are true for the app the site runs (Joomla!: version,
    database, installer removed, configuration.php not world-readable, debug off; Drupal: version,
    database, settings.php not world-readable, update.php locked, errors hidden from visitors). A stored
    reading only, never a call to the server; `supported` is false for every other app, whose generic
    checks stay. A check the server did not report is `unknown`, never `pass`. `verdict` is `red` with a
    `reason` when a health check (version, database) fails. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteAppChecks
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
