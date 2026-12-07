from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_folder_usage import SiteFolderUsage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    path: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/files/usage".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteFolderUsage | None:
    if response.status_code == 200:
        response_200 = SiteFolderUsage.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteFolderUsage]:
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
    path: str | Unset = UNSET,
) -> Response[Error | SiteFolderUsage]:
    """How much disk each folder directly inside a folder of the site uses.

     ⛔ **This `GET` walks the folder on the server — it is not a cached read.** It is an explicit "show
    folder sizes" press and must never fire on mount or on window focus. One level at a time (like `du
    --max-depth=1`): the folders directly inside `path`, largest first, plus `files_bytes` for the loose
    files at that level, so the rows add up to `total_bytes`. `path` is relative to the site's document
    root (empty is the root); `..` and absolute paths are refused `422`, and a path that is not a folder
    inside the site is `422`. Runs as the site's own account. The walk is bounded in time: a folder too
    large to finish answers `complete: false` with the folders it did measure and a null `total_bytes`,
    never a partial sum. `404` for a site that is not on one of our servers. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFolderUsage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        path=path,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Error | SiteFolderUsage | None:
    """How much disk each folder directly inside a folder of the site uses.

     ⛔ **This `GET` walks the folder on the server — it is not a cached read.** It is an explicit "show
    folder sizes" press and must never fire on mount or on window focus. One level at a time (like `du
    --max-depth=1`): the folders directly inside `path`, largest first, plus `files_bytes` for the loose
    files at that level, so the rows add up to `total_bytes`. `path` is relative to the site's document
    root (empty is the root); `..` and absolute paths are refused `422`, and a path that is not a folder
    inside the site is `422`. Runs as the site's own account. The walk is bounded in time: a folder too
    large to finish answers `complete: false` with the folders it did measure and a null `total_bytes`,
    never a partial sum. `404` for a site that is not on one of our servers. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFolderUsage
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        path=path,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Response[Error | SiteFolderUsage]:
    """How much disk each folder directly inside a folder of the site uses.

     ⛔ **This `GET` walks the folder on the server — it is not a cached read.** It is an explicit "show
    folder sizes" press and must never fire on mount or on window focus. One level at a time (like `du
    --max-depth=1`): the folders directly inside `path`, largest first, plus `files_bytes` for the loose
    files at that level, so the rows add up to `total_bytes`. `path` is relative to the site's document
    root (empty is the root); `..` and absolute paths are refused `422`, and a path that is not a folder
    inside the site is `422`. Runs as the site's own account. The walk is bounded in time: a folder too
    large to finish answers `complete: false` with the folders it did measure and a null `total_bytes`,
    never a partial sum. `404` for a site that is not on one of our servers. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFolderUsage]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        path=path,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str | Unset = UNSET,
) -> Error | SiteFolderUsage | None:
    """How much disk each folder directly inside a folder of the site uses.

     ⛔ **This `GET` walks the folder on the server — it is not a cached read.** It is an explicit "show
    folder sizes" press and must never fire on mount or on window focus. One level at a time (like `du
    --max-depth=1`): the folders directly inside `path`, largest first, plus `files_bytes` for the loose
    files at that level, so the rows add up to `total_bytes`. `path` is relative to the site's document
    root (empty is the root); `..` and absolute paths are refused `422`, and a path that is not a folder
    inside the site is `422`. Runs as the site's own account. The walk is bounded in time: a folder too
    large to finish answers `complete: false` with the folders it did measure and a null `total_bytes`,
    never a partial sum. `404` for a site that is not on one of our servers. Requires `sites.view` and
    `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFolderUsage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            path=path,
        )
    ).parsed
