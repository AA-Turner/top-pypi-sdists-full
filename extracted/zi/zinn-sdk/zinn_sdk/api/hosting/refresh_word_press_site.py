from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.word_press_fleet_site_detail import WordPressFleetSiteDetail
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wordpress/sites/{site_id}/refresh".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | WordPressFleetSiteDetail | None:
    if response.status_code == 200:
        response_200 = WordPressFleetSiteDetail.from_dict(response.json())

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
) -> Response[Error | WordPressFleetSiteDetail]:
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
) -> Response[Error | WordPressFleetSiteDetail]:
    """Ask this site's platform for its WordPress posture now.

     Collects core version, plugins, themes, administrators, enforced disk quota and a **cache-busted
    request to the site's own homepage**, then stores and returns them.

    ⛔ **Every read is independent.** A platform that answers the install call and refuses the user list
    produces a snapshot with a core version and no administrators — not an empty row. And a failed
    collection **keeps the previous figures**, recording `snapshot.collect_error_code` beside them:
    *"what we knew four hours ago, and why we could not refresh it"* is a better answer than a blanked
    screen, provided the screen says which it is showing.

    ⛔ `sites.panel_access`, not merely `sites.view`: this commissions real vendor work against a
    customer's site, and a read permission should not be able to spend somebody else's rate limit.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressFleetSiteDetail]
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
) -> Error | WordPressFleetSiteDetail | None:
    """Ask this site's platform for its WordPress posture now.

     Collects core version, plugins, themes, administrators, enforced disk quota and a **cache-busted
    request to the site's own homepage**, then stores and returns them.

    ⛔ **Every read is independent.** A platform that answers the install call and refuses the user list
    produces a snapshot with a core version and no administrators — not an empty row. And a failed
    collection **keeps the previous figures**, recording `snapshot.collect_error_code` beside them:
    *"what we knew four hours ago, and why we could not refresh it"* is a better answer than a blanked
    screen, provided the screen says which it is showing.

    ⛔ `sites.panel_access`, not merely `sites.view`: this commissions real vendor work against a
    customer's site, and a read permission should not be able to spend somebody else's rate limit.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressFleetSiteDetail
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | WordPressFleetSiteDetail]:
    """Ask this site's platform for its WordPress posture now.

     Collects core version, plugins, themes, administrators, enforced disk quota and a **cache-busted
    request to the site's own homepage**, then stores and returns them.

    ⛔ **Every read is independent.** A platform that answers the install call and refuses the user list
    produces a snapshot with a core version and no administrators — not an empty row. And a failed
    collection **keeps the previous figures**, recording `snapshot.collect_error_code` beside them:
    *"what we knew four hours ago, and why we could not refresh it"* is a better answer than a blanked
    screen, provided the screen says which it is showing.

    ⛔ `sites.panel_access`, not merely `sites.view`: this commissions real vendor work against a
    customer's site, and a read permission should not be able to spend somebody else's rate limit.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WordPressFleetSiteDetail]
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
) -> Error | WordPressFleetSiteDetail | None:
    """Ask this site's platform for its WordPress posture now.

     Collects core version, plugins, themes, administrators, enforced disk quota and a **cache-busted
    request to the site's own homepage**, then stores and returns them.

    ⛔ **Every read is independent.** A platform that answers the install call and refuses the user list
    produces a snapshot with a core version and no administrators — not an empty row. And a failed
    collection **keeps the previous figures**, recording `snapshot.collect_error_code` beside them:
    *"what we knew four hours ago, and why we could not refresh it"* is a better answer than a blanked
    screen, provided the screen says which it is showing.

    ⛔ `sites.panel_access`, not merely `sites.view`: this commissions real vendor work against a
    customer's site, and a read permission should not be able to spend somebody else's rate limit.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WordPressFleetSiteDetail
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
