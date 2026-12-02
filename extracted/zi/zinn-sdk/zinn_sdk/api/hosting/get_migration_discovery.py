from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.migration_discovery_result import MigrationDiscoveryResult
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    discovery_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/migrations/discoveries/{discovery_id}".format(
            site_id=quote(str(site_id), safe=""),
            discovery_id=quote(str(discovery_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | MigrationDiscoveryResult | None:
    if response.status_code == 200:
        response_200 = MigrationDiscoveryResult.from_dict(response.json())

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
) -> Response[Error | MigrationDiscoveryResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    discovery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationDiscoveryResult]:
    """Poll a discovery until it has an answer.

     The row `discoverMigrationSource` created, as the workflow completes it. `outcome` is `pending`
    until the probe has run — a few seconds, up to about two minutes when the fingerprint table is not
    confident and a model is asked to read the sign-in page — and then `identified`, `unidentified` or
    `unreachable`. A workflow that could not finish leaves `unreachable` with the reason recorded; a row
    never stays `pending` for ever. Reads the row, never Temporal, so polling is cheap. Scoped to the
    site: another tenant's discovery id is a 404. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        discovery_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        discovery_id=discovery_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    discovery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationDiscoveryResult | None:
    """Poll a discovery until it has an answer.

     The row `discoverMigrationSource` created, as the workflow completes it. `outcome` is `pending`
    until the probe has run — a few seconds, up to about two minutes when the fingerprint table is not
    confident and a model is asked to read the sign-in page — and then `identified`, `unidentified` or
    `unreachable`. A workflow that could not finish leaves `unreachable` with the reason recorded; a row
    never stays `pending` for ever. Reads the row, never Temporal, so polling is cheap. Scoped to the
    site: another tenant's discovery id is a 404. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        discovery_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
    """

    return sync_detailed(
        site_id=site_id,
        discovery_id=discovery_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    discovery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | MigrationDiscoveryResult]:
    """Poll a discovery until it has an answer.

     The row `discoverMigrationSource` created, as the workflow completes it. `outcome` is `pending`
    until the probe has run — a few seconds, up to about two minutes when the fingerprint table is not
    confident and a model is asked to read the sign-in page — and then `identified`, `unidentified` or
    `unreachable`. A workflow that could not finish leaves `unreachable` with the reason recorded; a row
    never stays `pending` for ever. Reads the row, never Temporal, so polling is cheap. Scoped to the
    site: another tenant's discovery id is a 404. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        discovery_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | MigrationDiscoveryResult]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        discovery_id=discovery_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    discovery_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | MigrationDiscoveryResult | None:
    """Poll a discovery until it has an answer.

     The row `discoverMigrationSource` created, as the workflow completes it. `outcome` is `pending`
    until the probe has run — a few seconds, up to about two minutes when the fingerprint table is not
    confident and a model is asked to read the sign-in page — and then `identified`, `unidentified` or
    `unreachable`. A workflow that could not finish leaves `unreachable` with the reason recorded; a row
    never stays `pending` for ever. Reads the row, never Temporal, so polling is cheap. Scoped to the
    site: another tenant's discovery id is a 404. Requires `hosting.import.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        discovery_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | MigrationDiscoveryResult
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            discovery_id=discovery_id,
            client=client,
        )
    ).parsed
