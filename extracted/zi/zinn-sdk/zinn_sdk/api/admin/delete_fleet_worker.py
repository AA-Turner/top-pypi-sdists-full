from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    worker_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/admin/fleet/workers/{worker_id}".format(
            worker_id=quote(str(worker_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Any | Error | None:
    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
) -> Response[Any | Error]:
    """Remove a worker from the fleet (staff, audit-logged).

     Until this existed a worker row could be created, updated and drained but **not removed** — no
    endpoint, no management command. The only deletion this platform had ever performed went through the
    ORM on a running engine pod with hand-written guards, and was therefore in no audit log: drain was
    audited, its strictly more destructive neighbour was not, because it did not exist. It was also a
    hole in an alert's own instructions — `ZinnFleetHostNeverConnected` tells the operator to "finish
    the install **or remove the worker row**".
    **409, never a cascade.** `Site.worker_id` is a plain UUID column with no foreign key, so the
    database will not stop this from orphaning every site on the box, and the failure would surface
    later and elsewhere. The guard checks both the denormalised `placedSites` counter **and** a real
    count of referencing sites, and refuses with the number. Deleting a live host is a customer-visible
    outage: drain, migrate, then remove.
    The cascade that *does* run is the host's enrolment credentials, which is what makes "a re-register
    cannot resurrect a deleted worker" structural. Requires staff + `fleet.manage`; audit-logged with
    the actor.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        worker_id=worker_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove a worker from the fleet (staff, audit-logged).

     Until this existed a worker row could be created, updated and drained but **not removed** — no
    endpoint, no management command. The only deletion this platform had ever performed went through the
    ORM on a running engine pod with hand-written guards, and was therefore in no audit log: drain was
    audited, its strictly more destructive neighbour was not, because it did not exist. It was also a
    hole in an alert's own instructions — `ZinnFleetHostNeverConnected` tells the operator to "finish
    the install **or remove the worker row**".
    **409, never a cascade.** `Site.worker_id` is a plain UUID column with no foreign key, so the
    database will not stop this from orphaning every site on the box, and the failure would surface
    later and elsewhere. The guard checks both the denormalised `placedSites` counter **and** a real
    count of referencing sites, and refuses with the number. Deleting a live host is a customer-visible
    outage: drain, migrate, then remove.
    The cascade that *does* run is the host's enrolment credentials, which is what makes "a re-register
    cannot resurrect a deleted worker" structural. Requires staff + `fleet.manage`; audit-logged with
    the actor.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        worker_id=worker_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Remove a worker from the fleet (staff, audit-logged).

     Until this existed a worker row could be created, updated and drained but **not removed** — no
    endpoint, no management command. The only deletion this platform had ever performed went through the
    ORM on a running engine pod with hand-written guards, and was therefore in no audit log: drain was
    audited, its strictly more destructive neighbour was not, because it did not exist. It was also a
    hole in an alert's own instructions — `ZinnFleetHostNeverConnected` tells the operator to "finish
    the install **or remove the worker row**".
    **409, never a cascade.** `Site.worker_id` is a plain UUID column with no foreign key, so the
    database will not stop this from orphaning every site on the box, and the failure would surface
    later and elsewhere. The guard checks both the denormalised `placedSites` counter **and** a real
    count of referencing sites, and refuses with the number. Deleting a live host is a customer-visible
    outage: drain, migrate, then remove.
    The cascade that *does* run is the host's enrolment credentials, which is what makes "a re-register
    cannot resurrect a deleted worker" structural. Requires staff + `fleet.manage`; audit-logged with
    the actor.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        worker_id=worker_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    worker_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Remove a worker from the fleet (staff, audit-logged).

     Until this existed a worker row could be created, updated and drained but **not removed** — no
    endpoint, no management command. The only deletion this platform had ever performed went through the
    ORM on a running engine pod with hand-written guards, and was therefore in no audit log: drain was
    audited, its strictly more destructive neighbour was not, because it did not exist. It was also a
    hole in an alert's own instructions — `ZinnFleetHostNeverConnected` tells the operator to "finish
    the install **or remove the worker row**".
    **409, never a cascade.** `Site.worker_id` is a plain UUID column with no foreign key, so the
    database will not stop this from orphaning every site on the box, and the failure would surface
    later and elsewhere. The guard checks both the denormalised `placedSites` counter **and** a real
    count of referencing sites, and refuses with the number. Deleting a live host is a customer-visible
    outage: drain, migrate, then remove.
    The cascade that *does* run is the host's enrolment credentials, which is what makes "a re-register
    cannot resurrect a deleted worker" structural. Requires staff + `fleet.manage`; audit-logged with
    the actor.

    Args:
        worker_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            worker_id=worker_id,
            client=client,
        )
    ).parsed
