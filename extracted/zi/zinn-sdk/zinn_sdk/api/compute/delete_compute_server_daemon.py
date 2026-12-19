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
    server_id: UUID,
    daemon_id: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/compute/servers/{server_id}/daemons/{daemon_id}".format(
            server_id=quote(str(server_id), safe=""),
            daemon_id=quote(str(daemon_id), safe=""),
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    server_id: UUID,
    daemon_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Stop and remove one background process from your server.

     Stops every copy and removes the process for good (its files on the server stay). Audit-logged.
    Requires `sites.panel_access`; `404` for an unknown process or server; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        daemon_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        daemon_id=daemon_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    daemon_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Stop and remove one background process from your server.

     Stops every copy and removes the process for good (its files on the server stay). Audit-logged.
    Requires `sites.panel_access`; `404` for an unknown process or server; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        daemon_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return sync_detailed(
        server_id=server_id,
        daemon_id=daemon_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    daemon_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Any | Error]:
    """Stop and remove one background process from your server.

     Stops every copy and removes the process for good (its files on the server stay). Audit-logged.
    Requires `sites.panel_access`; `404` for an unknown process or server; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        daemon_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        daemon_id=daemon_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    daemon_id: str,
    *,
    client: AuthenticatedClient | Client,
) -> Any | Error | None:
    """Stop and remove one background process from your server.

     Stops every copy and removes the process for good (its files on the server stay). Audit-logged.
    Requires `sites.panel_access`; `404` for an unknown process or server; `503` when the server did not
    answer (nothing changed).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        daemon_id (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            daemon_id=daemon_id,
            client=client,
        )
    ).parsed
