from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_databases import ComputeServerDatabases
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/databases".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerDatabases | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerDatabases.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerDatabases | Error]:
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
) -> Response[ComputeServerDatabases | Error]:
    """The MariaDB databases on one of your servers.

     CP-SERVERCARDS card 3. Asks the server, live, for its databases and their size (what MariaDB itself
    accounts). MariaDB's own schemas are never listed. A database that belongs to a site on the server
    carries its `site_domain` and is not `deletable` here: a site's database goes with the site, on the
    site's own page. `managed` is false with `reason: not_managed` when the platform does not run this
    server as a site host. A server that did not answer is a `503` with a sentence, never an empty list.
    Requires `databases.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerDatabases | Error]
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
) -> ComputeServerDatabases | Error | None:
    """The MariaDB databases on one of your servers.

     CP-SERVERCARDS card 3. Asks the server, live, for its databases and their size (what MariaDB itself
    accounts). MariaDB's own schemas are never listed. A database that belongs to a site on the server
    carries its `site_domain` and is not `deletable` here: a site's database goes with the site, on the
    site's own page. `managed` is false with `reason: not_managed` when the platform does not run this
    server as a site host. A server that did not answer is a `503` with a sentence, never an empty list.
    Requires `databases.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerDatabases | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerDatabases | Error]:
    """The MariaDB databases on one of your servers.

     CP-SERVERCARDS card 3. Asks the server, live, for its databases and their size (what MariaDB itself
    accounts). MariaDB's own schemas are never listed. A database that belongs to a site on the server
    carries its `site_domain` and is not `deletable` here: a site's database goes with the site, on the
    site's own page. `managed` is false with `reason: not_managed` when the platform does not run this
    server as a site host. A server that did not answer is a `503` with a sentence, never an empty list.
    Requires `databases.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerDatabases | Error]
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
) -> ComputeServerDatabases | Error | None:
    """The MariaDB databases on one of your servers.

     CP-SERVERCARDS card 3. Asks the server, live, for its databases and their size (what MariaDB itself
    accounts). MariaDB's own schemas are never listed. A database that belongs to a site on the server
    carries its `site_domain` and is not `deletable` here: a site's database goes with the site, on the
    site's own page. `managed` is false with `reason: not_managed` when the platform does not run this
    server as a site host. A server that did not answer is a `503` with a sentence, never an empty list.
    Requires `databases.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerDatabases | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
