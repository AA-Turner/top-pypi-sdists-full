from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_job_page import MigrationJobPage
from ...models.migration_job_status import MigrationJobStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: MigrationJobStatus | Unset = UNSET,
    source_worker_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["cursor"] = cursor

    params["limit"] = limit

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    json_source_worker_id: str | Unset = UNSET
    if not isinstance(source_worker_id, Unset):
        json_source_worker_id = str(source_worker_id)
    params["source_worker_id"] = json_source_worker_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/migrations/jobs",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationJobPage | None:
    if response.status_code == 200:
        response_200 = MigrationJobPage.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MigrationJobPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: MigrationJobStatus | Unset = UNSET,
    source_worker_id: UUID | Unset = UNSET,
) -> Response[Error | MigrationJobPage]:
    """Every site move, filterable (staff).

     The console's Migrations feed. `status` and `source_worker_id` answer the two questions an operator
    has: what is in flight right now, and what is still on the box being retired. Progress is reported
    **per step** (`step`, `steps_done`, `steps_total`) rather than as a percentage — a bar derived from
    anything that grows with retries reads *more broken = more done* (ADR 0023). Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (MigrationJobStatus | Unset): `holding` is the state the design turns on: the site
            is already served from the target and management operations are released, but the source
            copy still exists for its hold period. It is a synonym for neither `running` nor
            `succeeded`.
        source_worker_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationJobPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        source_worker_id=source_worker_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: MigrationJobStatus | Unset = UNSET,
    source_worker_id: UUID | Unset = UNSET,
) -> Error | MigrationJobPage | None:
    """Every site move, filterable (staff).

     The console's Migrations feed. `status` and `source_worker_id` answer the two questions an operator
    has: what is in flight right now, and what is still on the box being retired. Progress is reported
    **per step** (`step`, `steps_done`, `steps_total`) rather than as a percentage — a bar derived from
    anything that grows with retries reads *more broken = more done* (ADR 0023). Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (MigrationJobStatus | Unset): `holding` is the state the design turns on: the site
            is already served from the target and management operations are released, but the source
            copy still exists for its hold period. It is a synonym for neither `running` nor
            `succeeded`.
        source_worker_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationJobPage
    """

    return sync_detailed(
        client=client,
        cursor=cursor,
        limit=limit,
        status=status,
        source_worker_id=source_worker_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: MigrationJobStatus | Unset = UNSET,
    source_worker_id: UUID | Unset = UNSET,
) -> Response[Error | MigrationJobPage]:
    """Every site move, filterable (staff).

     The console's Migrations feed. `status` and `source_worker_id` answer the two questions an operator
    has: what is in flight right now, and what is still on the box being retired. Progress is reported
    **per step** (`step`, `steps_done`, `steps_total`) rather than as a percentage — a bar derived from
    anything that grows with retries reads *more broken = more done* (ADR 0023). Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (MigrationJobStatus | Unset): `holding` is the state the design turns on: the site
            is already served from the target and management operations are released, but the source
            copy still exists for its hold period. It is a synonym for neither `running` nor
            `succeeded`.
        source_worker_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationJobPage]
    """

    kwargs = _get_kwargs(
        cursor=cursor,
        limit=limit,
        status=status,
        source_worker_id=source_worker_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
    status: MigrationJobStatus | Unset = UNSET,
    source_worker_id: UUID | Unset = UNSET,
) -> Error | MigrationJobPage | None:
    """Every site move, filterable (staff).

     The console's Migrations feed. `status` and `source_worker_id` answer the two questions an operator
    has: what is in flight right now, and what is still on the box being retired. Progress is reported
    **per step** (`step`, `steps_done`, `steps_total`) rather than as a percentage — a bar derived from
    anything that grows with retries reads *more broken = more done* (ADR 0023). Requires staff +
    `fleet.view`.

    Args:
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.
        status (MigrationJobStatus | Unset): `holding` is the state the design turns on: the site
            is already served from the target and management operations are released, but the source
            copy still exists for its hold period. It is a synonym for neither `running` nor
            `succeeded`.
        source_worker_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02
            §8). Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationJobPage
    """

    return (
        await asyncio_detailed(
            client=client,
            cursor=cursor,
            limit=limit,
            status=status,
            source_worker_id=source_worker_id,
        )
    ).parsed
