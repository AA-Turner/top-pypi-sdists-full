from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.upstream_maintenance_list import UpstreamMaintenanceList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/status/upstream",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UpstreamMaintenanceList | None:
    if response.status_code == 200:
        response_200 = UpstreamMaintenanceList.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | UpstreamMaintenanceList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UpstreamMaintenanceList]:
    """Upstream supplier health and announced maintenance (staff).

     docs/121 §11. What our suppliers are telling us, read by `zinn-upstream-status` every ten minutes.
    Announced windows that map to a region we host in are turned into our own public incident and a
    dashboard notice automatically; this endpoint is where staff see the whole set, including the rows
    we deliberately did NOT announce.

    ⛔⛔ **THIS IS THE STAFF PROJECTION AND IT CARRIES THE SUPPLIER'S IDENTITY AND VOCABULARY** —
    `provider` (`hetzner_status`) and `system_key` (`HEL1-DC3`). Those are exactly the two things the
    customer-facing copy must never contain (§2.6, owner instruction 2026-08-14: *"without using Hetzner
    as the name, just say we are carrying out maintenance"*), and exactly the two things an operator
    needs in order to reconcile our board against the supplier's own page during a window. **No
    customer-facing endpoint may reuse this shape.**

    ⭐ `announced_at: null` on a row with a non-empty `regions` is the state worth looking for: we know
    about a window that affects customers and have told nobody. `unannounced` counts them, and
    `ZinnUpstreamMaintenanceUnannounced` alerts on it.

    ⚠️ `regions` **over-selects, deliberately**. We store a location (`fsn1`); the supplier announces a
    datacentre (`FSN1-DC14`), and nothing in our fleet records which building inside a location a host
    sits in. The published copy hedges to match ("some sites ... may be"), and claiming precision we do
    not have would be worse.

    Read-only: an operator who disagrees with an auto-raised incident edits the incident through
    `/v1/admin/status/incidents/{slug}`, which is audit-logged.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpstreamMaintenanceList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | UpstreamMaintenanceList | None:
    """Upstream supplier health and announced maintenance (staff).

     docs/121 §11. What our suppliers are telling us, read by `zinn-upstream-status` every ten minutes.
    Announced windows that map to a region we host in are turned into our own public incident and a
    dashboard notice automatically; this endpoint is where staff see the whole set, including the rows
    we deliberately did NOT announce.

    ⛔⛔ **THIS IS THE STAFF PROJECTION AND IT CARRIES THE SUPPLIER'S IDENTITY AND VOCABULARY** —
    `provider` (`hetzner_status`) and `system_key` (`HEL1-DC3`). Those are exactly the two things the
    customer-facing copy must never contain (§2.6, owner instruction 2026-08-14: *"without using Hetzner
    as the name, just say we are carrying out maintenance"*), and exactly the two things an operator
    needs in order to reconcile our board against the supplier's own page during a window. **No
    customer-facing endpoint may reuse this shape.**

    ⭐ `announced_at: null` on a row with a non-empty `regions` is the state worth looking for: we know
    about a window that affects customers and have told nobody. `unannounced` counts them, and
    `ZinnUpstreamMaintenanceUnannounced` alerts on it.

    ⚠️ `regions` **over-selects, deliberately**. We store a location (`fsn1`); the supplier announces a
    datacentre (`FSN1-DC14`), and nothing in our fleet records which building inside a location a host
    sits in. The published copy hedges to match ("some sites ... may be"), and claiming precision we do
    not have would be worse.

    Read-only: an operator who disagrees with an auto-raised incident edits the incident through
    `/v1/admin/status/incidents/{slug}`, which is audit-logged.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpstreamMaintenanceList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UpstreamMaintenanceList]:
    """Upstream supplier health and announced maintenance (staff).

     docs/121 §11. What our suppliers are telling us, read by `zinn-upstream-status` every ten minutes.
    Announced windows that map to a region we host in are turned into our own public incident and a
    dashboard notice automatically; this endpoint is where staff see the whole set, including the rows
    we deliberately did NOT announce.

    ⛔⛔ **THIS IS THE STAFF PROJECTION AND IT CARRIES THE SUPPLIER'S IDENTITY AND VOCABULARY** —
    `provider` (`hetzner_status`) and `system_key` (`HEL1-DC3`). Those are exactly the two things the
    customer-facing copy must never contain (§2.6, owner instruction 2026-08-14: *"without using Hetzner
    as the name, just say we are carrying out maintenance"*), and exactly the two things an operator
    needs in order to reconcile our board against the supplier's own page during a window. **No
    customer-facing endpoint may reuse this shape.**

    ⭐ `announced_at: null` on a row with a non-empty `regions` is the state worth looking for: we know
    about a window that affects customers and have told nobody. `unannounced` counts them, and
    `ZinnUpstreamMaintenanceUnannounced` alerts on it.

    ⚠️ `regions` **over-selects, deliberately**. We store a location (`fsn1`); the supplier announces a
    datacentre (`FSN1-DC14`), and nothing in our fleet records which building inside a location a host
    sits in. The published copy hedges to match ("some sites ... may be"), and claiming precision we do
    not have would be worse.

    Read-only: an operator who disagrees with an auto-raised incident edits the incident through
    `/v1/admin/status/incidents/{slug}`, which is audit-logged.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UpstreamMaintenanceList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | UpstreamMaintenanceList | None:
    """Upstream supplier health and announced maintenance (staff).

     docs/121 §11. What our suppliers are telling us, read by `zinn-upstream-status` every ten minutes.
    Announced windows that map to a region we host in are turned into our own public incident and a
    dashboard notice automatically; this endpoint is where staff see the whole set, including the rows
    we deliberately did NOT announce.

    ⛔⛔ **THIS IS THE STAFF PROJECTION AND IT CARRIES THE SUPPLIER'S IDENTITY AND VOCABULARY** —
    `provider` (`hetzner_status`) and `system_key` (`HEL1-DC3`). Those are exactly the two things the
    customer-facing copy must never contain (§2.6, owner instruction 2026-08-14: *"without using Hetzner
    as the name, just say we are carrying out maintenance"*), and exactly the two things an operator
    needs in order to reconcile our board against the supplier's own page during a window. **No
    customer-facing endpoint may reuse this shape.**

    ⭐ `announced_at: null` on a row with a non-empty `regions` is the state worth looking for: we know
    about a window that affects customers and have told nobody. `unannounced` counts them, and
    `ZinnUpstreamMaintenanceUnannounced` alerts on it.

    ⚠️ `regions` **over-selects, deliberately**. We store a location (`fsn1`); the supplier announces a
    datacentre (`FSN1-DC14`), and nothing in our fleet records which building inside a location a host
    sits in. The published copy hedges to match ("some sites ... may be"), and claiming precision we do
    not have would be worse.

    Read-only: an operator who disagrees with an auto-raised incident edits the incident through
    `/v1/admin/status/incidents/{slug}`, which is audit-logged.

    Requires `platform.status.manage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UpstreamMaintenanceList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
