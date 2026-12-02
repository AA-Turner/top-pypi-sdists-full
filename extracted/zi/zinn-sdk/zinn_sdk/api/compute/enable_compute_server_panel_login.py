from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.enable_compute_server_panel_login_body import EnableComputeServerPanelLoginBody
from ...models.enable_compute_server_panel_login_response_202 import EnableComputeServerPanelLoginResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: EnableComputeServerPanelLoginBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/add-on/panel-login".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EnableComputeServerPanelLoginResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = EnableComputeServerPanelLoginResponse202.from_dict(response.json())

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
) -> Response[EnableComputeServerPanelLoginResponse202 | Error]:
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
    body: EnableComputeServerPanelLoginBody,
) -> Response[EnableComputeServerPanelLoginResponse202 | Error]:
    """Enable one-click Plesk sign-in on this machine, with your consent.

     PLESK-SSO self-serve (`docs/1112` §6). For a machine whose Plesk add-on is `active` but was
    installed before one-click sign-in existed, so the server page shows no **Open Plesk**. With your
    consent and a one-time access to the machine, the platform creates a Plesk API key on it that is
    **bound to one address of ours** (the pinned egress for "Plesk on our servers"), proves it can mint
    a single-use login, and stores it in Vault. **Open Plesk** then works for you and for our support,
    every login single-use and audited.

    Requires `sites.view` and `sites.panel_access` — the key that already opens the panel. It changes no
    price.

    ⛔⛔ `access` is **write-only**: never echoed, logged or audited. It is stored in Vault under a path
    scoped to this add-on, used once by a Temporal workflow, and **deleted when that run ends**,
    whatever the outcome. `consent` must be `true`.

    Answers `202`: `panel_login_step` reads `enabling` until the run ends, then `""` with
    `panel_connection_id` set (enabled), or the reason token it stopped on (`panel_unreachable`,
    `panel_key_refused`, `egress_not_pinned`, …). Refused `422` when the machine has no active Plesk
    add-on, is already enabled, or a run is in progress. `503` when the run could not be started — the
    access is deleted before it answers.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EnableComputeServerPanelLoginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnableComputeServerPanelLoginResponse202 | Error]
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
    body: EnableComputeServerPanelLoginBody,
) -> EnableComputeServerPanelLoginResponse202 | Error | None:
    """Enable one-click Plesk sign-in on this machine, with your consent.

     PLESK-SSO self-serve (`docs/1112` §6). For a machine whose Plesk add-on is `active` but was
    installed before one-click sign-in existed, so the server page shows no **Open Plesk**. With your
    consent and a one-time access to the machine, the platform creates a Plesk API key on it that is
    **bound to one address of ours** (the pinned egress for "Plesk on our servers"), proves it can mint
    a single-use login, and stores it in Vault. **Open Plesk** then works for you and for our support,
    every login single-use and audited.

    Requires `sites.view` and `sites.panel_access` — the key that already opens the panel. It changes no
    price.

    ⛔⛔ `access` is **write-only**: never echoed, logged or audited. It is stored in Vault under a path
    scoped to this add-on, used once by a Temporal workflow, and **deleted when that run ends**,
    whatever the outcome. `consent` must be `true`.

    Answers `202`: `panel_login_step` reads `enabling` until the run ends, then `""` with
    `panel_connection_id` set (enabled), or the reason token it stopped on (`panel_unreachable`,
    `panel_key_refused`, `egress_not_pinned`, …). Refused `422` when the machine has no active Plesk
    add-on, is already enabled, or a run is in progress. `503` when the run could not be started — the
    access is deleted before it answers.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EnableComputeServerPanelLoginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnableComputeServerPanelLoginResponse202 | Error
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
    body: EnableComputeServerPanelLoginBody,
) -> Response[EnableComputeServerPanelLoginResponse202 | Error]:
    """Enable one-click Plesk sign-in on this machine, with your consent.

     PLESK-SSO self-serve (`docs/1112` §6). For a machine whose Plesk add-on is `active` but was
    installed before one-click sign-in existed, so the server page shows no **Open Plesk**. With your
    consent and a one-time access to the machine, the platform creates a Plesk API key on it that is
    **bound to one address of ours** (the pinned egress for "Plesk on our servers"), proves it can mint
    a single-use login, and stores it in Vault. **Open Plesk** then works for you and for our support,
    every login single-use and audited.

    Requires `sites.view` and `sites.panel_access` — the key that already opens the panel. It changes no
    price.

    ⛔⛔ `access` is **write-only**: never echoed, logged or audited. It is stored in Vault under a path
    scoped to this add-on, used once by a Temporal workflow, and **deleted when that run ends**,
    whatever the outcome. `consent` must be `true`.

    Answers `202`: `panel_login_step` reads `enabling` until the run ends, then `""` with
    `panel_connection_id` set (enabled), or the reason token it stopped on (`panel_unreachable`,
    `panel_key_refused`, `egress_not_pinned`, …). Refused `422` when the machine has no active Plesk
    add-on, is already enabled, or a run is in progress. `503` when the run could not be started — the
    access is deleted before it answers.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EnableComputeServerPanelLoginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EnableComputeServerPanelLoginResponse202 | Error]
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
    body: EnableComputeServerPanelLoginBody,
) -> EnableComputeServerPanelLoginResponse202 | Error | None:
    """Enable one-click Plesk sign-in on this machine, with your consent.

     PLESK-SSO self-serve (`docs/1112` §6). For a machine whose Plesk add-on is `active` but was
    installed before one-click sign-in existed, so the server page shows no **Open Plesk**. With your
    consent and a one-time access to the machine, the platform creates a Plesk API key on it that is
    **bound to one address of ours** (the pinned egress for "Plesk on our servers"), proves it can mint
    a single-use login, and stores it in Vault. **Open Plesk** then works for you and for our support,
    every login single-use and audited.

    Requires `sites.view` and `sites.panel_access` — the key that already opens the panel. It changes no
    price.

    ⛔⛔ `access` is **write-only**: never echoed, logged or audited. It is stored in Vault under a path
    scoped to this add-on, used once by a Temporal workflow, and **deleted when that run ends**,
    whatever the outcome. `consent` must be `true`.

    Answers `202`: `panel_login_step` reads `enabling` until the run ends, then `""` with
    `panel_connection_id` set (enabled), or the reason token it stopped on (`panel_unreachable`,
    `panel_key_refused`, `egress_not_pinned`, …). Refused `422` when the machine has no active Plesk
    add-on, is already enabled, or a run is in progress. `503` when the run could not be started — the
    access is deleted before it answers.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EnableComputeServerPanelLoginBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EnableComputeServerPanelLoginResponse202 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
