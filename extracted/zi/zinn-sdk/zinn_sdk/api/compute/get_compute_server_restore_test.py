from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_restore_test import ComputeServerRestoreTest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/restore-test".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerRestoreTest | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerRestoreTest.from_dict(response.json())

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
) -> Response[ComputeServerRestoreTest | Error]:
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
) -> Response[ComputeServerRestoreTest | Error]:
    """Read the latest weekly restore test of a server's backups.

     Once a week the platform restores one of the server's newest site backups into a throwaway scratch
    directory on the server, checks the files and the database dump are really there, and deletes the
    scratch copy. Nothing live is touched. This read returns the latest result so a customer can see
    that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new server, or one with no site backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_database`) that a client maps to its own sentence. Read
    from our rows only, never from the provider. A server the caller cannot see is a 404, the same as
    one that does not exist. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRestoreTest | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerRestoreTest | Error | None:
    """Read the latest weekly restore test of a server's backups.

     Once a week the platform restores one of the server's newest site backups into a throwaway scratch
    directory on the server, checks the files and the database dump are really there, and deletes the
    scratch copy. Nothing live is touched. This read returns the latest result so a customer can see
    that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new server, or one with no site backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_database`) that a client maps to its own sentence. Read
    from our rows only, never from the provider. A server the caller cannot see is a 404, the same as
    one that does not exist. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRestoreTest | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerRestoreTest | Error]:
    """Read the latest weekly restore test of a server's backups.

     Once a week the platform restores one of the server's newest site backups into a throwaway scratch
    directory on the server, checks the files and the database dump are really there, and deletes the
    scratch copy. Nothing live is touched. This read returns the latest result so a customer can see
    that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new server, or one with no site backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_database`) that a client maps to its own sentence. Read
    from our rows only, never from the provider. A server the caller cannot see is a 404, the same as
    one that does not exist. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRestoreTest | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> ComputeServerRestoreTest | Error | None:
    """Read the latest weekly restore test of a server's backups.

     Once a week the platform restores one of the server's newest site backups into a throwaway scratch
    directory on the server, checks the files and the database dump are really there, and deletes the
    scratch copy. Nothing live is touched. This read returns the latest result so a customer can see
    that their backups restore, not only that they were taken.

    `latest` is `null` until the first test has run (a new server, or one with no site backup yet).
    `outcome` is `passed`, `failed` or `skipped`; `reason` is a short machine word for a failure or skip
    (for example `no_backup`, `no_files`, `no_database`) that a client maps to its own sentence. Read
    from our rows only, never from the provider. A server the caller cannot see is a 404, the same as
    one that does not exist. Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRestoreTest | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
