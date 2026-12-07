from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.complete_site_database_import_body import CompleteSiteDatabaseImportBody
from ...models.error import Error
from ...models.site_database_import import SiteDatabaseImport
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    database_id: str,
    import_id: UUID,
    *,
    body: CompleteSiteDatabaseImportBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/databases/{database_id}/imports/{import_id}/complete".format(
            site_id=quote(str(site_id), safe=""),
            database_id=quote(str(database_id), safe=""),
            import_id=quote(str(import_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDatabaseImport | None:
    if response.status_code == 202:
        response_202 = SiteDatabaseImport.from_dict(response.json())

        return response_202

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
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteDatabaseImportBody,
) -> Response[Error | SiteDatabaseImport]:
    """Finish a database import; a safety copy is taken, then the dump is loaded.

     Every part must have arrived (`422` names the missing ones), `sha256` is the whole-file checksum
    (plain or composite, as `completeSiteWordPressUpload`), and `confirm` must be the database's name
    exactly, or the import is refused `422` and nothing changes. Answers `202` with the import in
    `assembling`. The platform takes a safety copy of the database first (downloadable as the database
    export whose id is `safety_export_id`), then loads the dump with `DEFINER`, `CREATE DATABASE` and
    `USE` statements removed and client commands refused, and deletes the staged file. Poll
    `getSiteDatabaseImport`. `503` if the importer is unreachable; the import stays resumable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        import_id (UUID):
        body (CompleteSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseImport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        import_id=import_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    database_id: str,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteDatabaseImportBody,
) -> Error | SiteDatabaseImport | None:
    """Finish a database import; a safety copy is taken, then the dump is loaded.

     Every part must have arrived (`422` names the missing ones), `sha256` is the whole-file checksum
    (plain or composite, as `completeSiteWordPressUpload`), and `confirm` must be the database's name
    exactly, or the import is refused `422` and nothing changes. Answers `202` with the import in
    `assembling`. The platform takes a safety copy of the database first (downloadable as the database
    export whose id is `safety_export_id`), then loads the dump with `DEFINER`, `CREATE DATABASE` and
    `USE` statements removed and client commands refused, and deletes the staged file. Poll
    `getSiteDatabaseImport`. `503` if the importer is unreachable; the import stays resumable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        import_id (UUID):
        body (CompleteSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseImport
    """

    return sync_detailed(
        site_id=site_id,
        database_id=database_id,
        import_id=import_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    database_id: str,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteDatabaseImportBody,
) -> Response[Error | SiteDatabaseImport]:
    """Finish a database import; a safety copy is taken, then the dump is loaded.

     Every part must have arrived (`422` names the missing ones), `sha256` is the whole-file checksum
    (plain or composite, as `completeSiteWordPressUpload`), and `confirm` must be the database's name
    exactly, or the import is refused `422` and nothing changes. Answers `202` with the import in
    `assembling`. The platform takes a safety copy of the database first (downloadable as the database
    export whose id is `safety_export_id`), then loads the dump with `DEFINER`, `CREATE DATABASE` and
    `USE` statements removed and client commands refused, and deletes the staged file. Poll
    `getSiteDatabaseImport`. `503` if the importer is unreachable; the import stays resumable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        import_id (UUID):
        body (CompleteSiteDatabaseImportBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseImport]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        import_id=import_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    database_id: str,
    import_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CompleteSiteDatabaseImportBody,
) -> Error | SiteDatabaseImport | None:
    """Finish a database import; a safety copy is taken, then the dump is loaded.

     Every part must have arrived (`422` names the missing ones), `sha256` is the whole-file checksum
    (plain or composite, as `completeSiteWordPressUpload`), and `confirm` must be the database's name
    exactly, or the import is refused `422` and nothing changes. Answers `202` with the import in
    `assembling`. The platform takes a safety copy of the database first (downloadable as the database
    export whose id is `safety_export_id`), then loads the dump with `DEFINER`, `CREATE DATABASE` and
    `USE` statements removed and client commands refused, and deletes the staged file. Poll
    `getSiteDatabaseImport`. `503` if the importer is unreachable; the import stays resumable.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        import_id (UUID):
        body (CompleteSiteDatabaseImportBody):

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
            import_id=import_id,
            client=client,
            body=body,
        )
    ).parsed
