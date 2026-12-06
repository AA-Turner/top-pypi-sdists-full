from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_lite_speed_tuning import ComputeServerLiteSpeedTuning
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/litespeed-tuning".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerLiteSpeedTuning | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerLiteSpeedTuning.from_dict(response.json())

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
) -> Response[ComputeServerLiteSpeedTuning | Error]:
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
) -> Response[ComputeServerLiteSpeedTuning | Error]:
    """The LiteSpeed Enterprise settings of one of your servers.

     CP-LSWS r10. The tuning card of a server that runs LiteSpeed Enterprise as a paid add-on: the server
    cache engine, worker processes, the connection ceiling and compression. `settings` are the saved
    values, or LiteSpeed's defaults when `saved` is false. `available` is false with a `refusal` code
    (`litespeedTuningNotManaged` when the platform does not run this server as a site host,
    `litespeedTuningNotEnterprise` until the server's agent reports LiteSpeed Enterprise running).
    `last_command` is the latest apply or rollback and how it ended on the server. Read only. Requires
    `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLiteSpeedTuning | Error]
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
) -> ComputeServerLiteSpeedTuning | Error | None:
    """The LiteSpeed Enterprise settings of one of your servers.

     CP-LSWS r10. The tuning card of a server that runs LiteSpeed Enterprise as a paid add-on: the server
    cache engine, worker processes, the connection ceiling and compression. `settings` are the saved
    values, or LiteSpeed's defaults when `saved` is false. `available` is false with a `refusal` code
    (`litespeedTuningNotManaged` when the platform does not run this server as a site host,
    `litespeedTuningNotEnterprise` until the server's agent reports LiteSpeed Enterprise running).
    `last_command` is the latest apply or rollback and how it ended on the server. Read only. Requires
    `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLiteSpeedTuning | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerLiteSpeedTuning | Error]:
    """The LiteSpeed Enterprise settings of one of your servers.

     CP-LSWS r10. The tuning card of a server that runs LiteSpeed Enterprise as a paid add-on: the server
    cache engine, worker processes, the connection ceiling and compression. `settings` are the saved
    values, or LiteSpeed's defaults when `saved` is false. `available` is false with a `refusal` code
    (`litespeedTuningNotManaged` when the platform does not run this server as a site host,
    `litespeedTuningNotEnterprise` until the server's agent reports LiteSpeed Enterprise running).
    `last_command` is the latest apply or rollback and how it ended on the server. Read only. Requires
    `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerLiteSpeedTuning | Error]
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
) -> ComputeServerLiteSpeedTuning | Error | None:
    """The LiteSpeed Enterprise settings of one of your servers.

     CP-LSWS r10. The tuning card of a server that runs LiteSpeed Enterprise as a paid add-on: the server
    cache engine, worker processes, the connection ceiling and compression. `settings` are the saved
    values, or LiteSpeed's defaults when `saved` is false. `available` is false with a `refusal` code
    (`litespeedTuningNotManaged` when the platform does not run this server as a site host,
    `litespeedTuningNotEnterprise` until the server's agent reports LiteSpeed Enterprise running).
    `last_command` is the latest apply or rollback and how it ended on the server. Read only. Requires
    `sites.view`; `404` for a server that is not the caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerLiteSpeedTuning | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
