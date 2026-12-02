from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_batch_detail import MigrationBatchDetail
from ...types import Response


def _get_kwargs(
    batch_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/migrations/{batch_id}".format(
            batch_id=quote(str(batch_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationBatchDetail | None:
    if response.status_code == 200:
        response_200 = MigrationBatchDetail.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | MigrationBatchDetail]:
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
) -> Response[Error | MigrationBatchDetail]:
    """One batch, its jobs, and whether the source server is really empty (staff).

     `decommission` is present when the batch was built from a source worker, and it is **measured on
    every read** rather than stamped when the batch finished. "Every job succeeded" and "the box is
    empty" are different claims, and the second is the one an operator acts on by powering the machine
    off — they diverge the moment a customer creates a site on a box that is still accepting deploys.
    Requires staff + `fleet.view`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatchDetail]
    """

    kwargs = _get_kwargs(
        batch_id=batch_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationBatchDetail | None:
    """One batch, its jobs, and whether the source server is really empty (staff).

     `decommission` is present when the batch was built from a source worker, and it is **measured on
    every read** rather than stamped when the batch finished. "Every job succeeded" and "the box is
    empty" are different claims, and the second is the one an operator acts on by powering the machine
    off — they diverge the moment a customer creates a site on a box that is still accepting deploys.
    Requires staff + `fleet.view`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatchDetail
    """

    return sync_detailed(
        batch_id=batch_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationBatchDetail]:
    """One batch, its jobs, and whether the source server is really empty (staff).

     `decommission` is present when the batch was built from a source worker, and it is **measured on
    every read** rather than stamped when the batch finished. "Every job succeeded" and "the box is
    empty" are different claims, and the second is the one an operator acts on by powering the machine
    off — they diverge the moment a customer creates a site on a box that is still accepting deploys.
    Requires staff + `fleet.view`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatchDetail]
    """

    kwargs = _get_kwargs(
        batch_id=batch_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    batch_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationBatchDetail | None:
    """One batch, its jobs, and whether the source server is really empty (staff).

     `decommission` is present when the batch was built from a source worker, and it is **measured on
    every read** rather than stamped when the batch finished. "Every job succeeded" and "the box is
    empty" are different claims, and the second is the one an operator acts on by powering the machine
    off — they diverge the moment a customer creates a site on a box that is still accepting deploys.
    Requires staff + `fleet.view`.

    Args:
        batch_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatchDetail
    """

    return (
        await asyncio_detailed(
            batch_id=batch_id,
            client=client,
        )
    ).parsed
