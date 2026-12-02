from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_password import ApplicationPassword
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/application-access/reveal".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationPassword | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationPassword.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ApplicationPassword | Error]:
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
) -> Response[ApplicationPassword | Error]:
    """Reveal the administrator password of the application installed on a site.

     Returns the administrator password of the one-click application on this site. The password is
    **derived, never stored** (`engine.hosting.site_secrets`, the same design as `GET
    /v1/sites/{siteId}/wp-credentials`), and the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch or a cache can trigger. Each reveal is audit-logged as
    `site.application_credentials_viewed` with the real actor — and nothing else writes that row, so it
    answers "who looked at this password" truthfully. Requires `sites.view` and `sites.panel_access` in
    the site's organisation. **409** when `can_reveal` is false (the customer set the password, or none
    can be shown); no audit row is written then.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationPassword | Error]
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
) -> ApplicationPassword | Error | None:
    """Reveal the administrator password of the application installed on a site.

     Returns the administrator password of the one-click application on this site. The password is
    **derived, never stored** (`engine.hosting.site_secrets`, the same design as `GET
    /v1/sites/{siteId}/wp-credentials`), and the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch or a cache can trigger. Each reveal is audit-logged as
    `site.application_credentials_viewed` with the real actor — and nothing else writes that row, so it
    answers "who looked at this password" truthfully. Requires `sites.view` and `sites.panel_access` in
    the site's organisation. **409** when `can_reveal` is false (the customer set the password, or none
    can be shown); no audit row is written then.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationPassword | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApplicationPassword | Error]:
    """Reveal the administrator password of the application installed on a site.

     Returns the administrator password of the one-click application on this site. The password is
    **derived, never stored** (`engine.hosting.site_secrets`, the same design as `GET
    /v1/sites/{siteId}/wp-credentials`), and the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch or a cache can trigger. Each reveal is audit-logged as
    `site.application_credentials_viewed` with the real actor — and nothing else writes that row, so it
    answers "who looked at this password" truthfully. Requires `sites.view` and `sites.panel_access` in
    the site's organisation. **409** when `can_reveal` is false (the customer set the password, or none
    can be shown); no audit row is written then.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationPassword | Error]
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
) -> ApplicationPassword | Error | None:
    """Reveal the administrator password of the application installed on a site.

     Returns the administrator password of the one-click application on this site. The password is
    **derived, never stored** (`engine.hosting.site_secrets`, the same design as `GET
    /v1/sites/{siteId}/wp-credentials`), and the response is `no-store`.

    A `POST` deliberately, despite reading: revealing a credential must not be something a page load, a
    prefetch or a cache can trigger. Each reveal is audit-logged as
    `site.application_credentials_viewed` with the real actor — and nothing else writes that row, so it
    answers "who looked at this password" truthfully. Requires `sites.view` and `sites.panel_access` in
    the site's organisation. **409** when `can_reveal` is false (the customer set the password, or none
    can be shown); no audit row is written then.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationPassword | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
