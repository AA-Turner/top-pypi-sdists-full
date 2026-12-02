from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.resize_fleet_worker_body import ResizeFleetWorkerBody
from ...models.resize_fleet_worker_response_202 import ResizeFleetWorkerResponse202
from ...types import Response


def _get_kwargs(
    worker_id: UUID,
    *,
    body: ResizeFleetWorkerBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/fleet/workers/{worker_id}/resize".format(
            worker_id=quote(str(worker_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResizeFleetWorkerResponse202 | None:
    if response.status_code == 202:
        response_202 = ResizeFleetWorkerResponse202.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResizeFleetWorkerResponse202]:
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
    body: ResizeFleetWorkerBody,
) -> Response[Error | ResizeFleetWorkerResponse202]:
    """Change a worker's size — small now, bigger at prod (staff, audit-logged).

     Re-declare an existing box at a different size. The next fleet apply resizes the machine **in
    place**: the disk, the data and the IP survive, and the sites on it are the same sites.

    **It is an outage, not a setting change.** The hcloud provider powers the server off, calls
    `ChangeType`, and does not power it on again — verified in the provider's own
    `resourceServerUpdate`, where the only `powerOnServer` calls are in *create* and the public-net path
    (D18201). `fleet-apply.yml` therefore starts any stopped fleet box after an apply. Until it does,
    the box is down.

    **409 if the worker still serves sites and is not drained**, for that reason: a resize would take
    every site on it down with no warning. Drain it, or migrate them.

    **Going up is close to one-way.** Hetzner upgrades the disk on a resize unless `keep_disk` is set,
    and an upgraded disk cannot move back to a smaller type. That is the right default for "small now,
    bigger at launch" and is stated so nobody discovers it while trying to cut costs later.

    The size is validated exactly as it is on the add path — floor, denial set, and whether the worker's
    own region can supply it right now. Requires staff + `fleet.manage`; audit-logged with the old and
    new size.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResizeFleetWorkerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResizeFleetWorkerResponse202]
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
    body: ResizeFleetWorkerBody,
) -> Error | ResizeFleetWorkerResponse202 | None:
    """Change a worker's size — small now, bigger at prod (staff, audit-logged).

     Re-declare an existing box at a different size. The next fleet apply resizes the machine **in
    place**: the disk, the data and the IP survive, and the sites on it are the same sites.

    **It is an outage, not a setting change.** The hcloud provider powers the server off, calls
    `ChangeType`, and does not power it on again — verified in the provider's own
    `resourceServerUpdate`, where the only `powerOnServer` calls are in *create* and the public-net path
    (D18201). `fleet-apply.yml` therefore starts any stopped fleet box after an apply. Until it does,
    the box is down.

    **409 if the worker still serves sites and is not drained**, for that reason: a resize would take
    every site on it down with no warning. Drain it, or migrate them.

    **Going up is close to one-way.** Hetzner upgrades the disk on a resize unless `keep_disk` is set,
    and an upgraded disk cannot move back to a smaller type. That is the right default for "small now,
    bigger at launch" and is stated so nobody discovers it while trying to cut costs later.

    The size is validated exactly as it is on the add path — floor, denial set, and whether the worker's
    own region can supply it right now. Requires staff + `fleet.manage`; audit-logged with the old and
    new size.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResizeFleetWorkerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResizeFleetWorkerResponse202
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
    body: ResizeFleetWorkerBody,
) -> Response[Error | ResizeFleetWorkerResponse202]:
    """Change a worker's size — small now, bigger at prod (staff, audit-logged).

     Re-declare an existing box at a different size. The next fleet apply resizes the machine **in
    place**: the disk, the data and the IP survive, and the sites on it are the same sites.

    **It is an outage, not a setting change.** The hcloud provider powers the server off, calls
    `ChangeType`, and does not power it on again — verified in the provider's own
    `resourceServerUpdate`, where the only `powerOnServer` calls are in *create* and the public-net path
    (D18201). `fleet-apply.yml` therefore starts any stopped fleet box after an apply. Until it does,
    the box is down.

    **409 if the worker still serves sites and is not drained**, for that reason: a resize would take
    every site on it down with no warning. Drain it, or migrate them.

    **Going up is close to one-way.** Hetzner upgrades the disk on a resize unless `keep_disk` is set,
    and an upgraded disk cannot move back to a smaller type. That is the right default for "small now,
    bigger at launch" and is stated so nobody discovers it while trying to cut costs later.

    The size is validated exactly as it is on the add path — floor, denial set, and whether the worker's
    own region can supply it right now. Requires staff + `fleet.manage`; audit-logged with the old and
    new size.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResizeFleetWorkerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResizeFleetWorkerResponse202]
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
    body: ResizeFleetWorkerBody,
) -> Error | ResizeFleetWorkerResponse202 | None:
    """Change a worker's size — small now, bigger at prod (staff, audit-logged).

     Re-declare an existing box at a different size. The next fleet apply resizes the machine **in
    place**: the disk, the data and the IP survive, and the sites on it are the same sites.

    **It is an outage, not a setting change.** The hcloud provider powers the server off, calls
    `ChangeType`, and does not power it on again — verified in the provider's own
    `resourceServerUpdate`, where the only `powerOnServer` calls are in *create* and the public-net path
    (D18201). `fleet-apply.yml` therefore starts any stopped fleet box after an apply. Until it does,
    the box is down.

    **409 if the worker still serves sites and is not drained**, for that reason: a resize would take
    every site on it down with no warning. Drain it, or migrate them.

    **Going up is close to one-way.** Hetzner upgrades the disk on a resize unless `keep_disk` is set,
    and an upgraded disk cannot move back to a smaller type. That is the right default for "small now,
    bigger at launch" and is stated so nobody discovers it while trying to cut costs later.

    The size is validated exactly as it is on the add path — floor, denial set, and whether the worker's
    own region can supply it right now. Requires staff + `fleet.manage`; audit-logged with the old and
    new size.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResizeFleetWorkerBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResizeFleetWorkerResponse202
    """

    return (
        await asyncio_detailed(
            worker_id=worker_id,
            client=client,
            body=body,
        )
    ).parsed
