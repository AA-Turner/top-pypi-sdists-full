from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.fleet_panel_credentials import FleetPanelCredentials
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/fleet/servers/{server_id}/panel-credentials".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | FleetPanelCredentials | None:
    if response.status_code == 200:
        response_200 = FleetPanelCredentials.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | FleetPanelCredentials]:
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
) -> Response[Error | FleetPanelCredentials]:
    """Every panel on a server, with its address and sign-in (staff, audit-logged).

     One call gives a staff member the URL **and** the login for all four panels on a box — phpMyAdmin,
    File manager, LiteSpeed WebAdmin and Imunify360 — so getting into a server is a click and a copy
    rather than a Vault expedition.

    ⛔ Requires staff + `fleet.exec`, the same permission as *opening* a panel, because handing out its
    password is opening it. The caller must also be on the ops-panel access list. **Every read is audit-
    logged** as `fleet.panel.credentials_read`: the valuable record is who took a box's credentials and
    when.

    ⛔ Values are read live from Vault (`secret/worker-host/{hostname}`) on each request and are never
    stored or cached by the engine — a password in a row is a password in every backup of it.

    ⚠️ A blank `username`/`password` is not "not provisioned". `note` says which it is: phpMyAdmin has
    **no** standalone login (it runs `auth_type=signon` and is opened from a site's Tools tab, which
    mints a single-use SSO token), Imunify360 is gated by Cloudflare Access identity alone, and a
    credential genuinely absent from Vault says so and names the path it was expected at.

    ⭐ URLs are derived from the **hostname**, matching `infra/envs/dev/worker-panels.tf`:
    `<panel>-<hostname>.zinndigital.com`, a **hyphen**, flat at the third level, because Cloudflare
    Universal SSL covers `*.zinndigital.com` one label deep only. They are not read from the host health
    report, which holds one row per box written at enrolment.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetPanelCredentials]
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
) -> Error | FleetPanelCredentials | None:
    """Every panel on a server, with its address and sign-in (staff, audit-logged).

     One call gives a staff member the URL **and** the login for all four panels on a box — phpMyAdmin,
    File manager, LiteSpeed WebAdmin and Imunify360 — so getting into a server is a click and a copy
    rather than a Vault expedition.

    ⛔ Requires staff + `fleet.exec`, the same permission as *opening* a panel, because handing out its
    password is opening it. The caller must also be on the ops-panel access list. **Every read is audit-
    logged** as `fleet.panel.credentials_read`: the valuable record is who took a box's credentials and
    when.

    ⛔ Values are read live from Vault (`secret/worker-host/{hostname}`) on each request and are never
    stored or cached by the engine — a password in a row is a password in every backup of it.

    ⚠️ A blank `username`/`password` is not "not provisioned". `note` says which it is: phpMyAdmin has
    **no** standalone login (it runs `auth_type=signon` and is opened from a site's Tools tab, which
    mints a single-use SSO token), Imunify360 is gated by Cloudflare Access identity alone, and a
    credential genuinely absent from Vault says so and names the path it was expected at.

    ⭐ URLs are derived from the **hostname**, matching `infra/envs/dev/worker-panels.tf`:
    `<panel>-<hostname>.zinndigital.com`, a **hyphen**, flat at the third level, because Cloudflare
    Universal SSL covers `*.zinndigital.com` one label deep only. They are not read from the host health
    report, which holds one row per box written at enrolment.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetPanelCredentials
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | FleetPanelCredentials]:
    """Every panel on a server, with its address and sign-in (staff, audit-logged).

     One call gives a staff member the URL **and** the login for all four panels on a box — phpMyAdmin,
    File manager, LiteSpeed WebAdmin and Imunify360 — so getting into a server is a click and a copy
    rather than a Vault expedition.

    ⛔ Requires staff + `fleet.exec`, the same permission as *opening* a panel, because handing out its
    password is opening it. The caller must also be on the ops-panel access list. **Every read is audit-
    logged** as `fleet.panel.credentials_read`: the valuable record is who took a box's credentials and
    when.

    ⛔ Values are read live from Vault (`secret/worker-host/{hostname}`) on each request and are never
    stored or cached by the engine — a password in a row is a password in every backup of it.

    ⚠️ A blank `username`/`password` is not "not provisioned". `note` says which it is: phpMyAdmin has
    **no** standalone login (it runs `auth_type=signon` and is opened from a site's Tools tab, which
    mints a single-use SSO token), Imunify360 is gated by Cloudflare Access identity alone, and a
    credential genuinely absent from Vault says so and names the path it was expected at.

    ⭐ URLs are derived from the **hostname**, matching `infra/envs/dev/worker-panels.tf`:
    `<panel>-<hostname>.zinndigital.com`, a **hyphen**, flat at the third level, because Cloudflare
    Universal SSL covers `*.zinndigital.com` one label deep only. They are not read from the host health
    report, which holds one row per box written at enrolment.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | FleetPanelCredentials]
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
) -> Error | FleetPanelCredentials | None:
    """Every panel on a server, with its address and sign-in (staff, audit-logged).

     One call gives a staff member the URL **and** the login for all four panels on a box — phpMyAdmin,
    File manager, LiteSpeed WebAdmin and Imunify360 — so getting into a server is a click and a copy
    rather than a Vault expedition.

    ⛔ Requires staff + `fleet.exec`, the same permission as *opening* a panel, because handing out its
    password is opening it. The caller must also be on the ops-panel access list. **Every read is audit-
    logged** as `fleet.panel.credentials_read`: the valuable record is who took a box's credentials and
    when.

    ⛔ Values are read live from Vault (`secret/worker-host/{hostname}`) on each request and are never
    stored or cached by the engine — a password in a row is a password in every backup of it.

    ⚠️ A blank `username`/`password` is not "not provisioned". `note` says which it is: phpMyAdmin has
    **no** standalone login (it runs `auth_type=signon` and is opened from a site's Tools tab, which
    mints a single-use SSO token), Imunify360 is gated by Cloudflare Access identity alone, and a
    credential genuinely absent from Vault says so and names the path it was expected at.

    ⭐ URLs are derived from the **hostname**, matching `infra/envs/dev/worker-panels.tf`:
    `<panel>-<hostname>.zinndigital.com`, a **hyphen**, flat at the third level, because Cloudflare
    Universal SSL covers `*.zinndigital.com` one label deep only. They are not read from the host health
    report, which holds one row per box written at enrolment.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | FleetPanelCredentials
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
