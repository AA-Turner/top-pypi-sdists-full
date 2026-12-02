from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_batch import MigrationBatch
from ...models.migration_batch_request import MigrationBatchRequest
from ...types import Response


def _get_kwargs(
    *,
    body: MigrationBatchRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/migrations",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | MigrationBatch | None:
    if response.status_code == 201:
        response_201 = MigrationBatch.from_dict(response.json())

        return response_201

    if response.status_code == 202:
        response_202 = MigrationBatch.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | MigrationBatch]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Response[Error | MigrationBatch]:
    """Create (and usually start) a migration batch (staff, audit-logged).

     Creates the batch and one `pending` job per selected site, then starts the durable workflow that
    dispatches them. `start: false` leaves the batch in `draft` and starts nothing — the dry run's
    companion, so an operator can create, review, then start. One workflow runs **per site**, not per
    batch, so a single bad site cannot stall the other 400 and any job can be retried alone; dispatch is
    paced by a **per-source** concurrency ceiling, because snapshotting hundreds of sites at once
    saturates the very box the move is meant to protect (docs/88 §6). A destination may only be named by
    hand for `customer_request`; every other reason resolves through the pool predicate. Requires staff
    + `fleet.manage`.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatch]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Error | MigrationBatch | None:
    """Create (and usually start) a migration batch (staff, audit-logged).

     Creates the batch and one `pending` job per selected site, then starts the durable workflow that
    dispatches them. `start: false` leaves the batch in `draft` and starts nothing — the dry run's
    companion, so an operator can create, review, then start. One workflow runs **per site**, not per
    batch, so a single bad site cannot stall the other 400 and any job can be retried alone; dispatch is
    paced by a **per-source** concurrency ceiling, because snapshotting hundreds of sites at once
    saturates the very box the move is meant to protect (docs/88 §6). A destination may only be named by
    hand for `customer_request`; every other reason resolves through the pool predicate. Requires staff
    + `fleet.manage`.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatch
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Response[Error | MigrationBatch]:
    """Create (and usually start) a migration batch (staff, audit-logged).

     Creates the batch and one `pending` job per selected site, then starts the durable workflow that
    dispatches them. `start: false` leaves the batch in `draft` and starts nothing — the dry run's
    companion, so an operator can create, review, then start. One workflow runs **per site**, not per
    batch, so a single bad site cannot stall the other 400 and any job can be retried alone; dispatch is
    paced by a **per-source** concurrency ceiling, because snapshotting hundreds of sites at once
    saturates the very box the move is meant to protect (docs/88 §6). A destination may only be named by
    hand for `customer_request`; every other reason resolves through the pool predicate. Requires staff
    + `fleet.manage`.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationBatch]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: MigrationBatchRequest,
) -> Error | MigrationBatch | None:
    """Create (and usually start) a migration batch (staff, audit-logged).

     Creates the batch and one `pending` job per selected site, then starts the durable workflow that
    dispatches them. `start: false` leaves the batch in `draft` and starts nothing — the dry run's
    companion, so an operator can create, review, then start. One workflow runs **per site**, not per
    batch, so a single bad site cannot stall the other 400 and any job can be retried alone; dispatch is
    paced by a **per-source** concurrency ceiling, because snapshotting hundreds of sites at once
    saturates the very box the move is meant to protect (docs/88 §6). A destination may only be named by
    hand for `customer_request`; every other reason resolves through the pool predicate. Requires staff
    + `fleet.manage`.

    Args:
        body (MigrationBatchRequest): Exactly **one** selector must be given: all sites on a
            server, all sites for a customer, or an explicit list.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationBatch
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
