from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_compute_server_root_password_body import SetComputeServerRootPasswordBody
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: SetComputeServerRootPasswordBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/root-password".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Any | Error]:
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
    body: SetComputeServerRootPasswordBody,
) -> Response[Any | Error]:
    """Reset a server's root password. ⛔ Reboots the machine.

     ⭐⭐ **The other half of "I am locked out of my own server"**, and the half a console alone does not
    solve: the console gets you to a login prompt, and this is what you type into it when the password
    is the thing you lost.

    ⛔⛔ **The machine reboots.** The provider restarts the guest as part of applying the change, so
    everything running on it goes offline for a minute or two. A surface offering this must say so
    *before* the button, not in the result.

    ⛔ Requires `sites.delete`, **not** `sites.restart`: a root password is total control of the machine
    and everything on it, which is the same order of trust as destroying it. The server's name must be
    typed to confirm, and that is checked server-side — a dialog the client owns is a dialog an API
    caller never sees.

    ⛔ At least 16 characters, length only and no composition rules: this credential faces the public
    internet on port 22, and length is what makes it hard to guess. The value is never logged, never
    audited and never echoed back. `503` on a range whose provider publishes no reset (our own cloud
    installs an SSH key instead and mints no root password at all).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRootPasswordBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: SetComputeServerRootPasswordBody,
) -> Any | Error | None:
    """Reset a server's root password. ⛔ Reboots the machine.

     ⭐⭐ **The other half of "I am locked out of my own server"**, and the half a console alone does not
    solve: the console gets you to a login prompt, and this is what you type into it when the password
    is the thing you lost.

    ⛔⛔ **The machine reboots.** The provider restarts the guest as part of applying the change, so
    everything running on it goes offline for a minute or two. A surface offering this must say so
    *before* the button, not in the result.

    ⛔ Requires `sites.delete`, **not** `sites.restart`: a root password is total control of the machine
    and everything on it, which is the same order of trust as destroying it. The server's name must be
    typed to confirm, and that is checked server-side — a dialog the client owns is a dialog an API
    caller never sees.

    ⛔ At least 16 characters, length only and no composition rules: this credential faces the public
    internet on port 22, and length is what makes it hard to guess. The value is never logged, never
    audited and never echoed back. `503` on a range whose provider publishes no reset (our own cloud
    installs an SSH key instead and mints no root password at all).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRootPasswordBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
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
    body: SetComputeServerRootPasswordBody,
) -> Response[Any | Error]:
    """Reset a server's root password. ⛔ Reboots the machine.

     ⭐⭐ **The other half of "I am locked out of my own server"**, and the half a console alone does not
    solve: the console gets you to a login prompt, and this is what you type into it when the password
    is the thing you lost.

    ⛔⛔ **The machine reboots.** The provider restarts the guest as part of applying the change, so
    everything running on it goes offline for a minute or two. A surface offering this must say so
    *before* the button, not in the result.

    ⛔ Requires `sites.delete`, **not** `sites.restart`: a root password is total control of the machine
    and everything on it, which is the same order of trust as destroying it. The server's name must be
    typed to confirm, and that is checked server-side — a dialog the client owns is a dialog an API
    caller never sees.

    ⛔ At least 16 characters, length only and no composition rules: this credential faces the public
    internet on port 22, and length is what makes it hard to guess. The value is never logged, never
    audited and never echoed back. `503` on a range whose provider publishes no reset (our own cloud
    installs an SSH key instead and mints no root password at all).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRootPasswordBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error]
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
    body: SetComputeServerRootPasswordBody,
) -> Any | Error | None:
    """Reset a server's root password. ⛔ Reboots the machine.

     ⭐⭐ **The other half of "I am locked out of my own server"**, and the half a console alone does not
    solve: the console gets you to a login prompt, and this is what you type into it when the password
    is the thing you lost.

    ⛔⛔ **The machine reboots.** The provider restarts the guest as part of applying the change, so
    everything running on it goes offline for a minute or two. A surface offering this must say so
    *before* the button, not in the result.

    ⛔ Requires `sites.delete`, **not** `sites.restart`: a root password is total control of the machine
    and everything on it, which is the same order of trust as destroying it. The server's name must be
    typed to confirm, and that is checked server-side — a dialog the client owns is a dialog an API
    caller never sees.

    ⛔ At least 16 characters, length only and no composition rules: this credential faces the public
    internet on port 22, and length is what makes it hard to guess. The value is never logged, never
    audited and never echoed back. `503` on a range whose provider publishes no reset (our own cloud
    installs an SSH key instead and mints no root password at all).

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SetComputeServerRootPasswordBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
