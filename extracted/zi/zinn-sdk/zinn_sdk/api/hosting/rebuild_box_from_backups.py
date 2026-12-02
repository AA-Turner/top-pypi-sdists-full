from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.box_incident import BoxIncident
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    incident_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/selfheal/incidents/{incident_id}/rebuild".format(
            incident_id=quote(str(incident_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> BoxIncident | Error | None:
    if response.status_code == 202:
        response_202 = BoxIncident.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[BoxIncident | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[BoxIncident | Error]:
    """Rebuild every site of a dead box from its newest stored backup (D32458).

     **Staff only** (`fleet.manage`), audit-logged. Creates and starts a migration batch with reason
    `incident` and mode `from_backup` over the box's sites that HAVE a stored backup with an intact
    chain; the box itself is never contacted. Sites with no backup are named on the incident's timeline
    and are not rebuilt. `422` when the incident is closed or no site has a backup. Idempotent: a second
    call returns the same batch.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoxIncident | Error]
    """

    kwargs = _get_kwargs(
        incident_id=incident_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
) -> BoxIncident | Error | None:
    """Rebuild every site of a dead box from its newest stored backup (D32458).

     **Staff only** (`fleet.manage`), audit-logged. Creates and starts a migration batch with reason
    `incident` and mode `from_backup` over the box's sites that HAVE a stored backup with an intact
    chain; the box itself is never contacted. Sites with no backup are named on the incident's timeline
    and are not rebuilt. `422` when the incident is closed or no site has a backup. Idempotent: a second
    call returns the same batch.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoxIncident | Error
    """

    return sync_detailed(
        incident_id=incident_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
) -> Response[BoxIncident | Error]:
    """Rebuild every site of a dead box from its newest stored backup (D32458).

     **Staff only** (`fleet.manage`), audit-logged. Creates and starts a migration batch with reason
    `incident` and mode `from_backup` over the box's sites that HAVE a stored backup with an intact
    chain; the box itself is never contacted. Sites with no backup are named on the incident's timeline
    and are not rebuilt. `422` when the incident is closed or no site has a backup. Idempotent: a second
    call returns the same batch.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[BoxIncident | Error]
    """

    kwargs = _get_kwargs(
        incident_id=incident_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    incident_id: UUID,
    *,
    client: AuthenticatedClient,
) -> BoxIncident | Error | None:
    """Rebuild every site of a dead box from its newest stored backup (D32458).

     **Staff only** (`fleet.manage`), audit-logged. Creates and starts a migration batch with reason
    `incident` and mode `from_backup` over the box's sites that HAVE a stored backup with an intact
    chain; the box itself is never contacted. Sites with no backup are named on the incident's timeline
    and are not rebuilt. `422` when the incident is closed or no site has a backup. Idempotent: a second
    call returns the same batch.

    Args:
        incident_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        BoxIncident | Error
    """

    return (
        await asyncio_detailed(
            incident_id=incident_id,
            client=client,
        )
    ).parsed
