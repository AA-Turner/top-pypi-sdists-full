from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_file_result import SiteFileResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    path: str,
    subdomain: str | Unset = "",
    expected_sha256: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["path"] = path

    params["subdomain"] = subdomain

    params["expected_sha256"] = expected_sha256

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/sites/{site_id}/files/content".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteFileResult | None:
    if response.status_code == 200:
        response_200 = SiteFileResult.from_dict(response.json())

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
) -> Response[Error | SiteFileResult]:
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
    path: str,
    subdomain: str | Unset = "",
    expected_sha256: str | Unset = UNSET,
) -> Response[Error | SiteFileResult]:
    """Delete one file of the site, keeping a copy that can be put back.

     The file is moved to `.zinn-file-backups/` (denied to the web) as a version, so the delete can be
    undone: pass the answer's `version` and the same `path` to `restoreSiteFileVersion`. A file whose
    copy cannot be kept is not deleted. Any size and type, text or not; the copy still counts towards
    the site's storage until `deleteSiteFileVersion` removes it. One file only: a folder, a link and the
    protected files are refused. Cached copies of the address are cleared shortly after. The audit row
    records the path, size and version. Requires `sites.view` and `sites.panel_access`. Fleet only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str):
        subdomain (str | Unset):  Default: ''.
        expected_sha256 (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFileResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        path=path,
        subdomain=subdomain,
        expected_sha256=expected_sha256,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
    subdomain: str | Unset = "",
    expected_sha256: str | Unset = UNSET,
) -> Error | SiteFileResult | None:
    """Delete one file of the site, keeping a copy that can be put back.

     The file is moved to `.zinn-file-backups/` (denied to the web) as a version, so the delete can be
    undone: pass the answer's `version` and the same `path` to `restoreSiteFileVersion`. A file whose
    copy cannot be kept is not deleted. Any size and type, text or not; the copy still counts towards
    the site's storage until `deleteSiteFileVersion` removes it. One file only: a folder, a link and the
    protected files are refused. Cached copies of the address are cleared shortly after. The audit row
    records the path, size and version. Requires `sites.view` and `sites.panel_access`. Fleet only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str):
        subdomain (str | Unset):  Default: ''.
        expected_sha256 (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFileResult
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        path=path,
        subdomain=subdomain,
        expected_sha256=expected_sha256,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
    subdomain: str | Unset = "",
    expected_sha256: str | Unset = UNSET,
) -> Response[Error | SiteFileResult]:
    """Delete one file of the site, keeping a copy that can be put back.

     The file is moved to `.zinn-file-backups/` (denied to the web) as a version, so the delete can be
    undone: pass the answer's `version` and the same `path` to `restoreSiteFileVersion`. A file whose
    copy cannot be kept is not deleted. Any size and type, text or not; the copy still counts towards
    the site's storage until `deleteSiteFileVersion` removes it. One file only: a folder, a link and the
    protected files are refused. Cached copies of the address are cleared shortly after. The audit row
    records the path, size and version. Requires `sites.view` and `sites.panel_access`. Fleet only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str):
        subdomain (str | Unset):  Default: ''.
        expected_sha256 (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteFileResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        path=path,
        subdomain=subdomain,
        expected_sha256=expected_sha256,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    path: str,
    subdomain: str | Unset = "",
    expected_sha256: str | Unset = UNSET,
) -> Error | SiteFileResult | None:
    """Delete one file of the site, keeping a copy that can be put back.

     The file is moved to `.zinn-file-backups/` (denied to the web) as a version, so the delete can be
    undone: pass the answer's `version` and the same `path` to `restoreSiteFileVersion`. A file whose
    copy cannot be kept is not deleted. Any size and type, text or not; the copy still counts towards
    the site's storage until `deleteSiteFileVersion` removes it. One file only: a folder, a link and the
    protected files are refused. Cached copies of the address are cleared shortly after. The audit row
    records the path, size and version. Requires `sites.view` and `sites.panel_access`. Fleet only.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        path (str):
        subdomain (str | Unset):  Default: ''.
        expected_sha256 (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteFileResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            path=path,
            subdomain=subdomain,
            expected_sha256=expected_sha256,
        )
    ).parsed
