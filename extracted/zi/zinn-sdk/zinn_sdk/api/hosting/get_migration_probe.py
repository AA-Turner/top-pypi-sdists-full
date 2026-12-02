from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_probe_state import MigrationProbeState
from ...types import Response


def _get_kwargs(
    probe_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/migrations/probes/{probe_id}".format(
            probe_id=quote(str(probe_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationProbeState | None:
    if response.status_code == 200:
        response_200 = MigrationProbeState.from_dict(response.json())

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
) -> Response[Error | MigrationProbeState]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    probe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationProbeState]:
    """Poll a migration probe until it has an answer.

     The row the probe call created, as the worker completes it. `status` is `pending` until the sign-in
    has run (seconds; at most a few minutes), then `done` with the `inventory`. A refused probe answers
    422 with the same machine codes the probe call documents. A probe whose worker was lost is answered
    `source_check_timed_out`; a row never stays `pending` for ever. Reads the row, never Temporal, so
    polling is cheap. Scoped to the caller's organisations: another tenant's probe id is a 404. Requires
    `hosting.import.manage`.

    Args:
        probe_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationProbeState]
    """

    kwargs = _get_kwargs(
        probe_id=probe_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    probe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationProbeState | None:
    """Poll a migration probe until it has an answer.

     The row the probe call created, as the worker completes it. `status` is `pending` until the sign-in
    has run (seconds; at most a few minutes), then `done` with the `inventory`. A refused probe answers
    422 with the same machine codes the probe call documents. A probe whose worker was lost is answered
    `source_check_timed_out`; a row never stays `pending` for ever. Reads the row, never Temporal, so
    polling is cheap. Scoped to the caller's organisations: another tenant's probe id is a 404. Requires
    `hosting.import.manage`.

    Args:
        probe_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationProbeState
    """

    return sync_detailed(
        probe_id=probe_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    probe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationProbeState]:
    """Poll a migration probe until it has an answer.

     The row the probe call created, as the worker completes it. `status` is `pending` until the sign-in
    has run (seconds; at most a few minutes), then `done` with the `inventory`. A refused probe answers
    422 with the same machine codes the probe call documents. A probe whose worker was lost is answered
    `source_check_timed_out`; a row never stays `pending` for ever. Reads the row, never Temporal, so
    polling is cheap. Scoped to the caller's organisations: another tenant's probe id is a 404. Requires
    `hosting.import.manage`.

    Args:
        probe_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationProbeState]
    """

    kwargs = _get_kwargs(
        probe_id=probe_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    probe_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationProbeState | None:
    """Poll a migration probe until it has an answer.

     The row the probe call created, as the worker completes it. `status` is `pending` until the sign-in
    has run (seconds; at most a few minutes), then `done` with the `inventory`. A refused probe answers
    422 with the same machine codes the probe call documents. A probe whose worker was lost is answered
    `source_check_timed_out`; a row never stays `pending` for ever. Reads the row, never Temporal, so
    polling is cheap. Scoped to the caller's organisations: another tenant's probe id is a 404. Requires
    `hosting.import.manage`.

    Args:
        probe_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationProbeState
    """

    return (
        await asyncio_detailed(
            probe_id=probe_id,
            client=client,
        )
    ).parsed
