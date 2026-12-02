from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.app_release_action import AppReleaseAction
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    release: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/app/releases/{release}/activate".format(
            site_id=quote(str(site_id), safe=""),
            release=quote(str(release), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AppReleaseAction | Error | None:
    if response.status_code == 200:
        response_200 = AppReleaseAction.from_dict(response.json())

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
) -> Response[AppReleaseAction | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    release: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AppReleaseAction | Error]:
    """Switch the live application to a release already on the server — an instant rollback.

     No fetch, no dependency install and no build: the release's directory is already complete, so this
    moves the live link and restarts the application. A release no longer on the server answers `503`
    with a sentence saying so; redeploy that commit instead. Requires `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        release (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AppReleaseAction | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        release=release,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    release: str,
    *,
    client: AuthenticatedClient | Client,
) -> AppReleaseAction | Error | None:
    """Switch the live application to a release already on the server — an instant rollback.

     No fetch, no dependency install and no build: the release's directory is already complete, so this
    moves the live link and restarts the application. A release no longer on the server answers `503`
    with a sentence saying so; redeploy that commit instead. Requires `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        release (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AppReleaseAction | Error
    """

    return sync_detailed(
        site_id=site_id,
        release=release,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    release: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AppReleaseAction | Error]:
    """Switch the live application to a release already on the server — an instant rollback.

     No fetch, no dependency install and no build: the release's directory is already complete, so this
    moves the live link and restarts the application. A release no longer on the server answers `503`
    with a sentence saying so; redeploy that commit instead. Requires `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        release (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AppReleaseAction | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        release=release,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    release: str,
    *,
    client: AuthenticatedClient | Client,
) -> AppReleaseAction | Error | None:
    """Switch the live application to a release already on the server — an instant rollback.

     No fetch, no dependency install and no build: the release's directory is already complete, so this
    moves the live link and restarts the application. A release no longer on the server answers `503`
    with a sentence saying so; redeploy that commit instead. Requires `hosting.deploy.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        release (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AppReleaseAction | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            release=release,
            client=client,
        )
    ).parsed
