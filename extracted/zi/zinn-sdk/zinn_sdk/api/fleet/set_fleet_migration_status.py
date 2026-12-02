from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_batch import MigrationBatch
from ...models.migration_status_update import MigrationStatusUpdate
from ...types import Response


def _get_kwargs(
    batch_id: UUID,
    *,
    body: MigrationStatusUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/migrations/{batch_id}/status".format(
            batch_id=quote(str(batch_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MigrationBatch | None:
    if response.status_code == 200:
        response_200 = MigrationBatch.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MigrationBatch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationStatusUpdate,
) -> Response[Error | MigrationBatch]:
    """Pause, resume or cancel a batch (staff, audit-logged).

     All three act on **dispatch** only. A job that has already started finishes: abandoning a move part-
    way is more dangerous than completing it, because a job past its cutover would leave the source torn
    down with nothing to serve from, or a site pointing at a copy that was discarded (docs/88 §6). Jobs
    still `pending` are cancelled with the batch, so their sites are not fenced for ever by the one-
    open-migration-per-site rule. Requires staff + `fleet.manage`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationStatusUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatch]
    """

    kwargs = _get_kwargs(
        batch_id=batch_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationStatusUpdate,
) -> Error | MigrationBatch | None:
    """Pause, resume or cancel a batch (staff, audit-logged).

     All three act on **dispatch** only. A job that has already started finishes: abandoning a move part-
    way is more dangerous than completing it, because a job past its cutover would leave the source torn
    down with nothing to serve from, or a site pointing at a copy that was discarded (docs/88 §6). Jobs
    still `pending` are cancelled with the batch, so their sites are not fenced for ever by the one-
    open-migration-per-site rule. Requires staff + `fleet.manage`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationStatusUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatch
    """

    return sync_detailed(
        batch_id=batch_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationStatusUpdate,
) -> Response[Error | MigrationBatch]:
    """Pause, resume or cancel a batch (staff, audit-logged).

     All three act on **dispatch** only. A job that has already started finishes: abandoning a move part-
    way is more dangerous than completing it, because a job past its cutover would leave the source torn
    down with nothing to serve from, or a site pointing at a copy that was discarded (docs/88 §6). Jobs
    still `pending` are cancelled with the batch, so their sites are not fenced for ever by the one-
    open-migration-per-site rule. Requires staff + `fleet.manage`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationStatusUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatch]
    """

    kwargs = _get_kwargs(
        batch_id=batch_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: MigrationStatusUpdate,
) -> Error | MigrationBatch | None:
    """Pause, resume or cancel a batch (staff, audit-logged).

     All three act on **dispatch** only. A job that has already started finishes: abandoning a move part-
    way is more dangerous than completing it, because a job past its cutover would leave the source torn
    down with nothing to serve from, or a site pointing at a copy that was discarded (docs/88 §6). Jobs
    still `pending` are cancelled with the batch, so their sites are not fenced for ever by the one-
    open-migration-per-site rule. Requires staff + `fleet.manage`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MigrationStatusUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatch
    """

    return (
        await asyncio_detailed(
            batch_id=batch_id,
            client=client,
            body=body,
        )
    ).parsed
