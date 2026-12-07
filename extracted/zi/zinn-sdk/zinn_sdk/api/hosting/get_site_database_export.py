from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_database_export_pending import SiteDatabaseExportPending
from ...models.site_database_export_ready import SiteDatabaseExportReady
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    database_id: str,
    export_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/databases/{database_id}/exports/{export_id}".format(
            site_id=quote(str(site_id), safe=""),
            database_id=quote(str(database_id), safe=""),
            export_id=quote(str(export_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteDatabaseExportPending | SiteDatabaseExportReady | None:
    if response.status_code == 200:
        response_200 = SiteDatabaseExportReady.from_dict(response.json())

        return response_200

    if response.status_code == 202:
        response_202 = SiteDatabaseExportPending.from_dict(response.json())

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
) -> Response[Error | SiteDatabaseExportPending | SiteDatabaseExportReady]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    database_id: str,
    export_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDatabaseExportPending | SiteDatabaseExportReady]:
    """Poll a database export; returns the download link when ready.

     `202` while the dump is still being made (wait `retry_after_seconds`), `200` with a short-lived
    signed download link once the `.sql.gz` file is stored, `422` when the dump failed (start a new
    one), `404` for an unknown export. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        export_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseExportPending | SiteDatabaseExportReady]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        export_id=export_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    database_id: str,
    export_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDatabaseExportPending | SiteDatabaseExportReady | None:
    """Poll a database export; returns the download link when ready.

     `202` while the dump is still being made (wait `retry_after_seconds`), `200` with a short-lived
    signed download link once the `.sql.gz` file is stored, `422` when the dump failed (start a new
    one), `404` for an unknown export. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        export_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseExportPending | SiteDatabaseExportReady
    """

    return sync_detailed(
        site_id=site_id,
        database_id=database_id,
        export_id=export_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    database_id: str,
    export_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteDatabaseExportPending | SiteDatabaseExportReady]:
    """Poll a database export; returns the download link when ready.

     `202` while the dump is still being made (wait `retry_after_seconds`), `200` with a short-lived
    signed download link once the `.sql.gz` file is stored, `422` when the dump failed (start a new
    one), `404` for an unknown export. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        export_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteDatabaseExportPending | SiteDatabaseExportReady]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        database_id=database_id,
        export_id=export_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    database_id: str,
    export_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteDatabaseExportPending | SiteDatabaseExportReady | None:
    """Poll a database export; returns the download link when ready.

     `202` while the dump is still being made (wait `retry_after_seconds`), `200` with a short-lived
    signed download link once the `.sql.gz` file is stored, `422` when the dump failed (start a new
    one), `404` for an unknown export. Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        database_id (str):
        export_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteDatabaseExportPending | SiteDatabaseExportReady
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            database_id=database_id,
            export_id=export_id,
            client=client,
        )
    ).parsed
