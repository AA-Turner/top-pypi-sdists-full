from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_worker import FleetWorker
from ...models.worker_capacity_request import WorkerCapacityRequest
from ...types import Response


def _get_kwargs(
    worker_id: UUID,
    *,
    body: WorkerCapacityRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/workers/{worker_id}/capacity".format(
            worker_id=quote(str(worker_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | FleetWorker | None:
    if response.status_code == 200:
        response_200 = FleetWorker.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | FleetWorker]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WorkerCapacityRequest,
) -> Response[Error | FleetWorker]:
    """Set a worker's stored site limit (staff, audit-logged).

     Sets the box's STORED site limit (`capacity`), the figure placement falls back to when its measured
    reading is stale (P6b-037, docs/339 §11). While a reading is fresh the MEASURED ceiling decides and
    this value is not consulted; once stale, placement uses the lower of this value and the last
    measured ceiling, so a stored limit can never let a box fill past what was measured. A box never
    measured places on this value alone. Requires staff + `fleet.manage`; audit-logged as
    `fleet.worker.capacity` with the old and new value, the last measured ceiling and the staff member's
    reason.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WorkerCapacityRequest): The stored site limit to set on a worker, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetWorker]
    """

    kwargs = _get_kwargs(
        worker_id=worker_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WorkerCapacityRequest,
) -> Error | FleetWorker | None:
    """Set a worker's stored site limit (staff, audit-logged).

     Sets the box's STORED site limit (`capacity`), the figure placement falls back to when its measured
    reading is stale (P6b-037, docs/339 §11). While a reading is fresh the MEASURED ceiling decides and
    this value is not consulted; once stale, placement uses the lower of this value and the last
    measured ceiling, so a stored limit can never let a box fill past what was measured. A box never
    measured places on this value alone. Requires staff + `fleet.manage`; audit-logged as
    `fleet.worker.capacity` with the old and new value, the last measured ceiling and the staff member's
    reason.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WorkerCapacityRequest): The stored site limit to set on a worker, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetWorker
    """

    return sync_detailed(
        worker_id=worker_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WorkerCapacityRequest,
) -> Response[Error | FleetWorker]:
    """Set a worker's stored site limit (staff, audit-logged).

     Sets the box's STORED site limit (`capacity`), the figure placement falls back to when its measured
    reading is stale (P6b-037, docs/339 §11). While a reading is fresh the MEASURED ceiling decides and
    this value is not consulted; once stale, placement uses the lower of this value and the last
    measured ceiling, so a stored limit can never let a box fill past what was measured. A box never
    measured places on this value alone. Requires staff + `fleet.manage`; audit-logged as
    `fleet.worker.capacity` with the old and new value, the last measured ceiling and the staff member's
    reason.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WorkerCapacityRequest): The stored site limit to set on a worker, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetWorker]
    """

    kwargs = _get_kwargs(
        worker_id=worker_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WorkerCapacityRequest,
) -> Error | FleetWorker | None:
    """Set a worker's stored site limit (staff, audit-logged).

     Sets the box's STORED site limit (`capacity`), the figure placement falls back to when its measured
    reading is stale (P6b-037, docs/339 §11). While a reading is fresh the MEASURED ceiling decides and
    this value is not consulted; once stale, placement uses the lower of this value and the last
    measured ceiling, so a stored limit can never let a box fill past what was measured. A box never
    measured places on this value alone. Requires staff + `fleet.manage`; audit-logged as
    `fleet.worker.capacity` with the old and new value, the last measured ceiling and the staff member's
    reason.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WorkerCapacityRequest): The stored site limit to set on a worker, and why.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetWorker
    """

    return (
        await asyncio_detailed(
            worker_id=worker_id,
            client=client,
            body=body,
        )
    ).parsed
