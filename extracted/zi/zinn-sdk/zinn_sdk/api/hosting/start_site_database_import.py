from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_database_import import SiteDatabaseImport
from ...models.start_site_database_import_body import StartSiteDatabaseImportBody
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    database_id: str,
    *,
    body: StartSiteDatabaseImportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/databases/{database_id}/imports".format(
            site_id=quote(str(site_id), safe=""),
            database_id=quote(str(database_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDatabaseImport | None:
    if response.status_code == 201:
        response_201 = SiteDatabaseImport.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteDatabaseImport]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    database_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteDatabaseImportBody,
) -> Response[Error | SiteDatabaseImport]:
    """Start uploading a SQL dump to load into one of the site's databases.

     Opens a resumable upload for a `.sql` or `.sql.gz` dump of at most 512 MB (larger is refused `422`).
    Send the parts with `uploadSiteDatabaseImportPart`, then `completeSiteDatabaseImport` with the
    database's name typed back as `confirm`: the import REPLACES the data in that database. A safety
    copy of the database is taken before anything is loaded, and nothing is loaded without it. A
    database the site does not own is `404`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        body (StartSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseImport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    database_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteDatabaseImportBody,
) -> Error | SiteDatabaseImport | None:
    """Start uploading a SQL dump to load into one of the site's databases.

     Opens a resumable upload for a `.sql` or `.sql.gz` dump of at most 512 MB (larger is refused `422`).
    Send the parts with `uploadSiteDatabaseImportPart`, then `completeSiteDatabaseImport` with the
    database's name typed back as `confirm`: the import REPLACES the data in that database. A safety
    copy of the database is taken before anything is loaded, and nothing is loaded without it. A
    database the site does not own is `404`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        body (StartSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseImport
    """

    return sync_detailed(
        site_id=site_id,
        database_id=database_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    database_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteDatabaseImportBody,
) -> Response[Error | SiteDatabaseImport]:
    """Start uploading a SQL dump to load into one of the site's databases.

     Opens a resumable upload for a `.sql` or `.sql.gz` dump of at most 512 MB (larger is refused `422`).
    Send the parts with `uploadSiteDatabaseImportPart`, then `completeSiteDatabaseImport` with the
    database's name typed back as `confirm`: the import REPLACES the data in that database. A safety
    copy of the database is taken before anything is loaded, and nothing is loaded without it. A
    database the site does not own is `404`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        body (StartSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseImport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    database_id: str,
    *,
    client: AuthenticatedClient | Client,
    body: StartSiteDatabaseImportBody,
) -> Error | SiteDatabaseImport | None:
    """Start uploading a SQL dump to load into one of the site's databases.

     Opens a resumable upload for a `.sql` or `.sql.gz` dump of at most 512 MB (larger is refused `422`).
    Send the parts with `uploadSiteDatabaseImportPart`, then `completeSiteDatabaseImport` with the
    database's name typed back as `confirm`: the import REPLACES the data in that database. A safety
    copy of the database is taken before anything is loaded, and nothing is loaded without it. A
    database the site does not own is `404`. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        body (StartSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseImport
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            database_id=database_id,
            client=client,
            body=body,
        )
    ).parsed
