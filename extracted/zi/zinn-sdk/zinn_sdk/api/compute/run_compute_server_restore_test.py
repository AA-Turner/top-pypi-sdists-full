from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_restore_test_run import ComputeServerRestoreTestRun
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/restore-test".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerRestoreTestRun | Error | None:
    if response.status_code == 202:
        response_202 = ComputeServerRestoreTestRun.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerRestoreTestRun | Error]:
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
) -> Response[ComputeServerRestoreTestRun | Error]:
    """Run a restore test of a server's backups now.

     The same scratch-folder restore test the platform runs weekly, on request: it restores the newest
    stored full site backup into a throwaway directory on the server, checks the files and the database
    dump, and deletes the copy. Nothing live is touched and nothing is billed. The job runs in the
    background; read the result from the `GET` of this path. Answers `202` whether or not a job was
    published: `queued` says which, and `reason` is `recent` (a test was already requested for this
    server in the last hour) or `not_in_good_standing` (the account is not in good standing, so nothing
    is run). Requires `sites.restart`. A server the caller cannot see is a 404.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRestoreTestRun | Error]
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
) -> ComputeServerRestoreTestRun | Error | None:
    """Run a restore test of a server's backups now.

     The same scratch-folder restore test the platform runs weekly, on request: it restores the newest
    stored full site backup into a throwaway directory on the server, checks the files and the database
    dump, and deletes the copy. Nothing live is touched and nothing is billed. The job runs in the
    background; read the result from the `GET` of this path. Answers `202` whether or not a job was
    published: `queued` says which, and `reason` is `recent` (a test was already requested for this
    server in the last hour) or `not_in_good_standing` (the account is not in good standing, so nothing
    is run). Requires `sites.restart`. A server the caller cannot see is a 404.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRestoreTestRun | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerRestoreTestRun | Error]:
    """Run a restore test of a server's backups now.

     The same scratch-folder restore test the platform runs weekly, on request: it restores the newest
    stored full site backup into a throwaway directory on the server, checks the files and the database
    dump, and deletes the copy. Nothing live is touched and nothing is billed. The job runs in the
    background; read the result from the `GET` of this path. Answers `202` whether or not a job was
    published: `queued` says which, and `reason` is `recent` (a test was already requested for this
    server in the last hour) or `not_in_good_standing` (the account is not in good standing, so nothing
    is run). Requires `sites.restart`. A server the caller cannot see is a 404.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerRestoreTestRun | Error]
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
) -> ComputeServerRestoreTestRun | Error | None:
    """Run a restore test of a server's backups now.

     The same scratch-folder restore test the platform runs weekly, on request: it restores the newest
    stored full site backup into a throwaway directory on the server, checks the files and the database
    dump, and deletes the copy. Nothing live is touched and nothing is billed. The job runs in the
    background; read the result from the `GET` of this path. Answers `202` whether or not a job was
    published: `queued` says which, and `reason` is `recent` (a test was already requested for this
    server in the last hour) or `not_in_good_standing` (the account is not in good standing, so nothing
    is run). Requires `sites.restart`. A server the caller cannot see is a 404.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerRestoreTestRun | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
