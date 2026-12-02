from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_ip_allowlist import FleetIpAllowlist
from ...models.fleet_ip_allowlist_update import FleetIpAllowlistUpdate
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: FleetIpAllowlistUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/admin/fleet/servers/{server_id}/ip-allowlist".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetIpAllowlist | None:
    if response.status_code == 200:
        response_200 = FleetIpAllowlist.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FleetIpAllowlist]:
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
    body: FleetIpAllowlistUpdate,
) -> Response[Error | FleetIpAllowlist]:
    """Replace a server's SSH/panel IP allow-list (staff, audit-logged).

     Replaces the whole document — there is no partial merge. Every entry must be a real network **with
    an explicit prefix** (`10.0.0.0/24`); a bare address is a `422` naming the value, and so is any `/0`
    (`0.0.0.0/0`, `::/0`, or a prefix that normalises to one) — a list that allows the whole internet is
    not an allow-list. Requires staff + `fleet.manage`.

    ⭐ Saving **enforces**. The engine writes a per-host Hetzner firewall named `<hostname>-allowlist`,
    applied to that server, containing one inbound TCP/22 rule with exactly these ranges — so a range
    added here takes effect in seconds, with no deploy and no Terraform run (#1493). The response is
    stamped from what the provider reports back, not from the request: `synced_at` is set only when the
    firewall exists **and** is attached to the server.

    ⛔ A provider failure still returns `200` with the document saved and `sync_error` populated — the
    operator's edit is not thrown away, but nothing may read it as enforced. Check `never_applied` /
    `sync_error` before telling anyone a range is open.

    ⚠️ Removing a range is not guaranteed to revoke access. Hetzner **combines** the rules of every
    firewall applied to a server, so this document can grant but cannot override Terraform's static
    firewall (`infra/fleet-dev/terraform.tfvars`, CLAUDE.md §2.11). If an address is listed there too,
    it must be removed there as well.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetIpAllowlistUpdate): The PUT body — just the ranges. Separate from
            `FleetIpAllowlist` because the response carries `synced_at` / `sync_error` /
            `never_applied`, which are the engine's to report and would be nonsense for a client to
            send.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetIpAllowlist]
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
    body: FleetIpAllowlistUpdate,
) -> Error | FleetIpAllowlist | None:
    """Replace a server's SSH/panel IP allow-list (staff, audit-logged).

     Replaces the whole document — there is no partial merge. Every entry must be a real network **with
    an explicit prefix** (`10.0.0.0/24`); a bare address is a `422` naming the value, and so is any `/0`
    (`0.0.0.0/0`, `::/0`, or a prefix that normalises to one) — a list that allows the whole internet is
    not an allow-list. Requires staff + `fleet.manage`.

    ⭐ Saving **enforces**. The engine writes a per-host Hetzner firewall named `<hostname>-allowlist`,
    applied to that server, containing one inbound TCP/22 rule with exactly these ranges — so a range
    added here takes effect in seconds, with no deploy and no Terraform run (#1493). The response is
    stamped from what the provider reports back, not from the request: `synced_at` is set only when the
    firewall exists **and** is attached to the server.

    ⛔ A provider failure still returns `200` with the document saved and `sync_error` populated — the
    operator's edit is not thrown away, but nothing may read it as enforced. Check `never_applied` /
    `sync_error` before telling anyone a range is open.

    ⚠️ Removing a range is not guaranteed to revoke access. Hetzner **combines** the rules of every
    firewall applied to a server, so this document can grant but cannot override Terraform's static
    firewall (`infra/fleet-dev/terraform.tfvars`, CLAUDE.md §2.11). If an address is listed there too,
    it must be removed there as well.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetIpAllowlistUpdate): The PUT body — just the ranges. Separate from
            `FleetIpAllowlist` because the response carries `synced_at` / `sync_error` /
            `never_applied`, which are the engine's to report and would be nonsense for a client to
            send.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetIpAllowlist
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
    body: FleetIpAllowlistUpdate,
) -> Response[Error | FleetIpAllowlist]:
    """Replace a server's SSH/panel IP allow-list (staff, audit-logged).

     Replaces the whole document — there is no partial merge. Every entry must be a real network **with
    an explicit prefix** (`10.0.0.0/24`); a bare address is a `422` naming the value, and so is any `/0`
    (`0.0.0.0/0`, `::/0`, or a prefix that normalises to one) — a list that allows the whole internet is
    not an allow-list. Requires staff + `fleet.manage`.

    ⭐ Saving **enforces**. The engine writes a per-host Hetzner firewall named `<hostname>-allowlist`,
    applied to that server, containing one inbound TCP/22 rule with exactly these ranges — so a range
    added here takes effect in seconds, with no deploy and no Terraform run (#1493). The response is
    stamped from what the provider reports back, not from the request: `synced_at` is set only when the
    firewall exists **and** is attached to the server.

    ⛔ A provider failure still returns `200` with the document saved and `sync_error` populated — the
    operator's edit is not thrown away, but nothing may read it as enforced. Check `never_applied` /
    `sync_error` before telling anyone a range is open.

    ⚠️ Removing a range is not guaranteed to revoke access. Hetzner **combines** the rules of every
    firewall applied to a server, so this document can grant but cannot override Terraform's static
    firewall (`infra/fleet-dev/terraform.tfvars`, CLAUDE.md §2.11). If an address is listed there too,
    it must be removed there as well.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetIpAllowlistUpdate): The PUT body — just the ranges. Separate from
            `FleetIpAllowlist` because the response carries `synced_at` / `sync_error` /
            `never_applied`, which are the engine's to report and would be nonsense for a client to
            send.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetIpAllowlist]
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
    body: FleetIpAllowlistUpdate,
) -> Error | FleetIpAllowlist | None:
    """Replace a server's SSH/panel IP allow-list (staff, audit-logged).

     Replaces the whole document — there is no partial merge. Every entry must be a real network **with
    an explicit prefix** (`10.0.0.0/24`); a bare address is a `422` naming the value, and so is any `/0`
    (`0.0.0.0/0`, `::/0`, or a prefix that normalises to one) — a list that allows the whole internet is
    not an allow-list. Requires staff + `fleet.manage`.

    ⭐ Saving **enforces**. The engine writes a per-host Hetzner firewall named `<hostname>-allowlist`,
    applied to that server, containing one inbound TCP/22 rule with exactly these ranges — so a range
    added here takes effect in seconds, with no deploy and no Terraform run (#1493). The response is
    stamped from what the provider reports back, not from the request: `synced_at` is set only when the
    firewall exists **and** is attached to the server.

    ⛔ A provider failure still returns `200` with the document saved and `sync_error` populated — the
    operator's edit is not thrown away, but nothing may read it as enforced. Check `never_applied` /
    `sync_error` before telling anyone a range is open.

    ⚠️ Removing a range is not guaranteed to revoke access. Hetzner **combines** the rules of every
    firewall applied to a server, so this document can grant but cannot override Terraform's static
    firewall (`infra/fleet-dev/terraform.tfvars`, CLAUDE.md §2.11). If an address is listed there too,
    it must be removed there as well.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (FleetIpAllowlistUpdate): The PUT body — just the ranges. Separate from
            `FleetIpAllowlist` because the response carries `synced_at` / `sync_error` /
            `never_applied`, which are the engine's to report and would be nonsense for a client to
            send.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetIpAllowlist
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
