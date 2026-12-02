from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_create_snapshot_request import ComputeServerCreateSnapshotRequest
from ...models.compute_server_snapshot import ComputeServerSnapshot
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerCreateSnapshotRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/snapshots".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerSnapshot | Error | None:
    if response.status_code == 201:
        response_201 = ComputeServerSnapshot.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerSnapshot | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerCreateSnapshotRequest,
) -> Response[ComputeServerSnapshot | Error]:
    """Take a snapshot of a server now.

     Images the machine's disk as it is right now, so the customer has a point to come back to before an
    upgrade or a risky change.

    **Billing (s1014 L35).** On a range we run on our own account the snapshot is charged for its stored
    size, per month, once the provider has measured it (minutes after the call), until it is deleted:
    the provider's per-GB cost plus the range's snapshot markup, charm-rounded. The same `422` and `503`
    refusals as switching backups on apply, before anything is taken.

    ⛔ **It bills for storage until it is deleted.** It is not destructive — snapshotting a running
    machine changes nothing about it — but it is a recurring cost, so it is gated on the spend key
    rather than on the operate key.

    The snapshot comes back with `ready: false`: imaging a disk takes minutes and the request is not
    held for it. Poll the listing; a restore must not be offered until `ready` is true. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCreateSnapshotRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSnapshot | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerCreateSnapshotRequest,
) -> ComputeServerSnapshot | Error | None:
    """Take a snapshot of a server now.

     Images the machine's disk as it is right now, so the customer has a point to come back to before an
    upgrade or a risky change.

    **Billing (s1014 L35).** On a range we run on our own account the snapshot is charged for its stored
    size, per month, once the provider has measured it (minutes after the call), until it is deleted:
    the provider's per-GB cost plus the range's snapshot markup, charm-rounded. The same `422` and `503`
    refusals as switching backups on apply, before anything is taken.

    ⛔ **It bills for storage until it is deleted.** It is not destructive — snapshotting a running
    machine changes nothing about it — but it is a recurring cost, so it is gated on the spend key
    rather than on the operate key.

    The snapshot comes back with `ready: false`: imaging a disk takes minutes and the request is not
    held for it. Poll the listing; a restore must not be offered until `ready` is true. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCreateSnapshotRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSnapshot | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerCreateSnapshotRequest,
) -> Response[ComputeServerSnapshot | Error]:
    """Take a snapshot of a server now.

     Images the machine's disk as it is right now, so the customer has a point to come back to before an
    upgrade or a risky change.

    **Billing (s1014 L35).** On a range we run on our own account the snapshot is charged for its stored
    size, per month, once the provider has measured it (minutes after the call), until it is deleted:
    the provider's per-GB cost plus the range's snapshot markup, charm-rounded. The same `422` and `503`
    refusals as switching backups on apply, before anything is taken.

    ⛔ **It bills for storage until it is deleted.** It is not destructive — snapshotting a running
    machine changes nothing about it — but it is a recurring cost, so it is gated on the spend key
    rather than on the operate key.

    The snapshot comes back with `ready: false`: imaging a disk takes minutes and the request is not
    held for it. Poll the listing; a restore must not be offered until `ready` is true. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCreateSnapshotRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSnapshot | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerCreateSnapshotRequest,
) -> ComputeServerSnapshot | Error | None:
    """Take a snapshot of a server now.

     Images the machine's disk as it is right now, so the customer has a point to come back to before an
    upgrade or a risky change.

    **Billing (s1014 L35).** On a range we run on our own account the snapshot is charged for its stored
    size, per month, once the provider has measured it (minutes after the call), until it is deleted:
    the provider's per-GB cost plus the range's snapshot markup, charm-rounded. The same `422` and `503`
    refusals as switching backups on apply, before anything is taken.

    ⛔ **It bills for storage until it is deleted.** It is not destructive — snapshotting a running
    machine changes nothing about it — but it is a recurring cost, so it is gated on the spend key
    rather than on the operate key.

    The snapshot comes back with `ready: false`: imaging a disk takes minutes and the request is not
    held for it. Poll the listing; a restore must not be offered until `ready` is true. Requires
    `billing.payment.manage`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerCreateSnapshotRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSnapshot | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
