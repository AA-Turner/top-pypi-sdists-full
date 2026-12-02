from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.allow_compute_server_console_ip_body import AllowComputeServerConsoleIpBody
from ...models.compute_server_console import ComputeServerConsole
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: AllowComputeServerConsoleIpBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/console/allow".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerConsole | Error | None:
    if response.status_code == 200:
        response_200 = ComputeServerConsole.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerConsole | Error]:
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
    body: AllowComputeServerConsoleIpBody,
) -> Response[ComputeServerConsole | Error]:
    """Let one address reach an IP-gated console.

     ⭐⭐ **Without this, the console on an IP-gated range is a password for a bolted door.** Such a range
    starts with an empty allow-list, meaning *nobody* may connect — the credential is real and useless
    until an address is added.

    ⛔ The response is the console session **re-read from the provider**, never an echo of the request: a
    `200` is not evidence on every provider, and the allow-list coming back containing the address is
    the only proof it landed.

    Requires `sites.restart` — granting an address console access **is** granting console access.
    Audited with the address, unlike opening a console, because an allow-list entry is a lasting change
    to who may reach the machine rather than a credential. `503` on a range whose console is not
    restricted by address.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AllowComputeServerConsoleIpBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerConsole | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AllowComputeServerConsoleIpBody,
) -> ComputeServerConsole | Error | None:
    """Let one address reach an IP-gated console.

     ⭐⭐ **Without this, the console on an IP-gated range is a password for a bolted door.** Such a range
    starts with an empty allow-list, meaning *nobody* may connect — the credential is real and useless
    until an address is added.

    ⛔ The response is the console session **re-read from the provider**, never an echo of the request: a
    `200` is not evidence on every provider, and the allow-list coming back containing the address is
    the only proof it landed.

    Requires `sites.restart` — granting an address console access **is** granting console access.
    Audited with the address, unlike opening a console, because an allow-list entry is a lasting change
    to who may reach the machine rather than a credential. `503` on a range whose console is not
    restricted by address.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AllowComputeServerConsoleIpBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerConsole | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AllowComputeServerConsoleIpBody,
) -> Response[ComputeServerConsole | Error]:
    """Let one address reach an IP-gated console.

     ⭐⭐ **Without this, the console on an IP-gated range is a password for a bolted door.** Such a range
    starts with an empty allow-list, meaning *nobody* may connect — the credential is real and useless
    until an address is added.

    ⛔ The response is the console session **re-read from the provider**, never an echo of the request: a
    `200` is not evidence on every provider, and the allow-list coming back containing the address is
    the only proof it landed.

    Requires `sites.restart` — granting an address console access **is** granting console access.
    Audited with the address, unlike opening a console, because an allow-list entry is a lasting change
    to who may reach the machine rather than a credential. `503` on a range whose console is not
    restricted by address.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AllowComputeServerConsoleIpBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerConsole | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AllowComputeServerConsoleIpBody,
) -> ComputeServerConsole | Error | None:
    """Let one address reach an IP-gated console.

     ⭐⭐ **Without this, the console on an IP-gated range is a password for a bolted door.** Such a range
    starts with an empty allow-list, meaning *nobody* may connect — the credential is real and useless
    until an address is added.

    ⛔ The response is the console session **re-read from the provider**, never an echo of the request: a
    `200` is not evidence on every provider, and the allow-list coming back containing the address is
    the only proof it landed.

    Requires `sites.restart` — granting an address console access **is** granting console access.
    Audited with the address, unlike opening a console, because an allow-list entry is a lasting change
    to who may reach the machine rather than a credential. `503` on a range whose console is not
    restricted by address.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AllowComputeServerConsoleIpBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerConsole | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
