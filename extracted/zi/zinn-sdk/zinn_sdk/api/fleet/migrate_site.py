from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_job import MigrationJob
from ...models.site_migration_request import SiteMigrationRequest
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteMigrationRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/sites/{site_id}/migrate".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MigrationJob | None:
    if response.status_code == 202:
        response_202 = MigrationJob.from_dict(response.json())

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
) -> Response[Error | MigrationJob]:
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
    body: SiteMigrationRequest,
) -> Response[Error | MigrationJob]:
    """Move one site to another fleet server (staff, audit-logged).

     The per-site row action, and the only path on which an operator may name the destination — and then
    only for `customer_request`. While the move runs, management operations that write to the site
    (backup, restore, deploy) are refused with a `409`: they would land on whichever box the site
    currently points at and be lost at the cutover (docs/88 §4). The site keeps serving traffic
    throughout. Requires staff + `fleet.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMigrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationJob]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMigrationRequest,
) -> Error | MigrationJob | None:
    """Move one site to another fleet server (staff, audit-logged).

     The per-site row action, and the only path on which an operator may name the destination — and then
    only for `customer_request`. While the move runs, management operations that write to the site
    (backup, restore, deploy) are refused with a `409`: they would land on whichever box the site
    currently points at and be lost at the cutover (docs/88 §4). The site keeps serving traffic
    throughout. Requires staff + `fleet.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMigrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationJob
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMigrationRequest,
) -> Response[Error | MigrationJob]:
    """Move one site to another fleet server (staff, audit-logged).

     The per-site row action, and the only path on which an operator may name the destination — and then
    only for `customer_request`. While the move runs, management operations that write to the site
    (backup, restore, deploy) are refused with a `409`: they would land on whichever box the site
    currently points at and be lost at the cutover (docs/88 §4). The site keeps serving traffic
    throughout. Requires staff + `fleet.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMigrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationJob]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMigrationRequest,
) -> Error | MigrationJob | None:
    """Move one site to another fleet server (staff, audit-logged).

     The per-site row action, and the only path on which an operator may name the destination — and then
    only for `customer_request`. While the move runs, management operations that write to the site
    (backup, restore, deploy) are refused with a `409`: they would land on whichever box the site
    currently points at and be lost at the cutover (docs/88 §4). The site keeps serving traffic
    throughout. Requires staff + `fleet.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMigrationRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationJob
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
