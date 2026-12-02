from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_console import ComputeServerConsole
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/console".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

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
) -> Response[ComputeServerConsole | Error]:
    """Open an out-of-band console onto a server.

     ⭐⭐ **The control that works when SSH does not** — a bad firewall rule, a broken `sshd` config, a
    full disk, a kernel that will not boot. It is what turns "my server is unreachable, open a ticket"
    into something the customer fixes themselves.

    ⛔ **POST, not GET, because it MINTS a credential.** It is not idempotent, not cacheable, and must
    never end up in a browser history, a proxy log or a prefetch. The response carries a one-shot URL
    that reaches the machine's console as if sitting at its keyboard; it is returned once and stored
    nowhere. Every call is audit-logged — that one was opened and by whom, never the URL or the
    password.

    ⛔⛔ **A `wss` address is ours and is SINGLE-USE** (W43-49). It is relayed by Zinn®'s own gateway, so
    the session's `url` names `api.zinndigital.com` and never the machine's supplier; a client that
    needs a second connection calls this again rather than reconnecting with the first address.

    `503` on a range whose provider offers no console. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerConsole | Error]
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
) -> ComputeServerConsole | Error | None:
    """Open an out-of-band console onto a server.

     ⭐⭐ **The control that works when SSH does not** — a bad firewall rule, a broken `sshd` config, a
    full disk, a kernel that will not boot. It is what turns "my server is unreachable, open a ticket"
    into something the customer fixes themselves.

    ⛔ **POST, not GET, because it MINTS a credential.** It is not idempotent, not cacheable, and must
    never end up in a browser history, a proxy log or a prefetch. The response carries a one-shot URL
    that reaches the machine's console as if sitting at its keyboard; it is returned once and stored
    nowhere. Every call is audit-logged — that one was opened and by whom, never the URL or the
    password.

    ⛔⛔ **A `wss` address is ours and is SINGLE-USE** (W43-49). It is relayed by Zinn®'s own gateway, so
    the session's `url` names `api.zinndigital.com` and never the machine's supplier; a client that
    needs a second connection calls this again rather than reconnecting with the first address.

    `503` on a range whose provider offers no console. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerConsole | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeServerConsole | Error]:
    """Open an out-of-band console onto a server.

     ⭐⭐ **The control that works when SSH does not** — a bad firewall rule, a broken `sshd` config, a
    full disk, a kernel that will not boot. It is what turns "my server is unreachable, open a ticket"
    into something the customer fixes themselves.

    ⛔ **POST, not GET, because it MINTS a credential.** It is not idempotent, not cacheable, and must
    never end up in a browser history, a proxy log or a prefetch. The response carries a one-shot URL
    that reaches the machine's console as if sitting at its keyboard; it is returned once and stored
    nowhere. Every call is audit-logged — that one was opened and by whom, never the URL or the
    password.

    ⛔⛔ **A `wss` address is ours and is SINGLE-USE** (W43-49). It is relayed by Zinn®'s own gateway, so
    the session's `url` names `api.zinndigital.com` and never the machine's supplier; a client that
    needs a second connection calls this again rather than reconnecting with the first address.

    `503` on a range whose provider offers no console. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerConsole | Error]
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
) -> ComputeServerConsole | Error | None:
    """Open an out-of-band console onto a server.

     ⭐⭐ **The control that works when SSH does not** — a bad firewall rule, a broken `sshd` config, a
    full disk, a kernel that will not boot. It is what turns "my server is unreachable, open a ticket"
    into something the customer fixes themselves.

    ⛔ **POST, not GET, because it MINTS a credential.** It is not idempotent, not cacheable, and must
    never end up in a browser history, a proxy log or a prefetch. The response carries a one-shot URL
    that reaches the machine's console as if sitting at its keyboard; it is returned once and stored
    nowhere. Every call is audit-logged — that one was opened and by whom, never the URL or the
    password.

    ⛔⛔ **A `wss` address is ours and is SINGLE-USE** (W43-49). It is relayed by Zinn®'s own gateway, so
    the session's `url` names `api.zinndigital.com` and never the machine's supplier; a client that
    needs a second connection calls this again rather than reconnecting with the first address.

    `503` on a range whose provider offers no console. Requires `sites.restart`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        )
    ).parsed
