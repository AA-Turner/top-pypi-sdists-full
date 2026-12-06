from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_php import ComputeServerPhp
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/php".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerPhp | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerPhp.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerPhp | Error]:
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
) -> Response[ComputeServerPhp | Error]:
    """The PHP versions installed on one of your servers, and the default a new site gets.

     Asks the server, live, which PHP builds it has (`installed`, oldest first) and names the version a
    new site on it starts on (`default`) and the versions a site may pick (`offered`).
    `default_installed` is false when the server lacks its default build, and `null` when there is no
    reading. `reason` is `null` on a reading, `not_managed` when the platform does not run this server
    as a site host, or `unreadable` when the server did not answer; an unread server is never reported
    as having no PHP. Read only. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerPhp | Error]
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
) -> ComputeServerPhp | Error | None:
    """The PHP versions installed on one of your servers, and the default a new site gets.

     Asks the server, live, which PHP builds it has (`installed`, oldest first) and names the version a
    new site on it starts on (`default`) and the versions a site may pick (`offered`).
    `default_installed` is false when the server lacks its default build, and `null` when there is no
    reading. `reason` is `null` on a reading, `not_managed` when the platform does not run this server
    as a site host, or `unreadable` when the server did not answer; an unread server is never reported
    as having no PHP. Read only. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerPhp | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerPhp | Error]:
    """The PHP versions installed on one of your servers, and the default a new site gets.

     Asks the server, live, which PHP builds it has (`installed`, oldest first) and names the version a
    new site on it starts on (`default`) and the versions a site may pick (`offered`).
    `default_installed` is false when the server lacks its default build, and `null` when there is no
    reading. `reason` is `null` on a reading, `not_managed` when the platform does not run this server
    as a site host, or `unreadable` when the server did not answer; an unread server is never reported
    as having no PHP. Read only. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerPhp | Error]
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
) -> ComputeServerPhp | Error | None:
    """The PHP versions installed on one of your servers, and the default a new site gets.

     Asks the server, live, which PHP builds it has (`installed`, oldest first) and names the version a
    new site on it starts on (`default`) and the versions a site may pick (`offered`).
    `default_installed` is false when the server lacks its default build, and `null` when there is no
    reading. `reason` is `null` on a reading, `not_managed` when the platform does not run this server
    as a site host, or `unreadable` when the server did not answer; an unread server is never reported
    as having no PHP. Read only. Requires `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerPhp | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
