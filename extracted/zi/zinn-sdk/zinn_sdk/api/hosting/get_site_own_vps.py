from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_own_vps import SiteOwnVps
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/own-vps".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteOwnVps | None:
    if response.status_code == 200:
        response_200 = SiteOwnVps.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteOwnVps]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteOwnVps]:
    """Read whether a website can move onto the customer's own server, and its move.

     Move a website onto a server that is the customer's alone while we keep managing it. `offered` is
    false while the `site_own_vps` launch switch OR the `site_own_vps_enrol` switch is off for the
    organization (P1-081: the card shows only when the purchase can complete) — then nothing else is
    filled in and the site panel shows no card. `refusal` is why this site cannot move right now (not
    live, not Managed WordPress, already on its own server, already moving, a payment to settle), or
    empty. `sizes` are our own-cloud server sizes in stock now that the move accepts (at least 2 cores
    and 4 GB, x86 only), each with its monthly price per location — the server plan is the whole price:
    the site runs on our standard managed stack (OpenLiteSpeed, multi-PHP, SSL, backups, logs) and needs
    no licence. `enrol_open` says whether a paid basket would be enrolled today (the
    `site_own_vps_enrol` switch) — while it is false, checkout refuses the basket before any charge.
    `move` is the latest move onto (or back from) the customer's server, with `can_roll_back` true
    inside the seven-day hold. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOwnVps]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteOwnVps | None:
    """Read whether a website can move onto the customer's own server, and its move.

     Move a website onto a server that is the customer's alone while we keep managing it. `offered` is
    false while the `site_own_vps` launch switch OR the `site_own_vps_enrol` switch is off for the
    organization (P1-081: the card shows only when the purchase can complete) — then nothing else is
    filled in and the site panel shows no card. `refusal` is why this site cannot move right now (not
    live, not Managed WordPress, already on its own server, already moving, a payment to settle), or
    empty. `sizes` are our own-cloud server sizes in stock now that the move accepts (at least 2 cores
    and 4 GB, x86 only), each with its monthly price per location — the server plan is the whole price:
    the site runs on our standard managed stack (OpenLiteSpeed, multi-PHP, SSL, backups, logs) and needs
    no licence. `enrol_open` says whether a paid basket would be enrolled today (the
    `site_own_vps_enrol` switch) — while it is false, checkout refuses the basket before any charge.
    `move` is the latest move onto (or back from) the customer's server, with `can_roll_back` true
    inside the seven-day hold. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOwnVps
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteOwnVps]:
    """Read whether a website can move onto the customer's own server, and its move.

     Move a website onto a server that is the customer's alone while we keep managing it. `offered` is
    false while the `site_own_vps` launch switch OR the `site_own_vps_enrol` switch is off for the
    organization (P1-081: the card shows only when the purchase can complete) — then nothing else is
    filled in and the site panel shows no card. `refusal` is why this site cannot move right now (not
    live, not Managed WordPress, already on its own server, already moving, a payment to settle), or
    empty. `sizes` are our own-cloud server sizes in stock now that the move accepts (at least 2 cores
    and 4 GB, x86 only), each with its monthly price per location — the server plan is the whole price:
    the site runs on our standard managed stack (OpenLiteSpeed, multi-PHP, SSL, backups, logs) and needs
    no licence. `enrol_open` says whether a paid basket would be enrolled today (the
    `site_own_vps_enrol` switch) — while it is false, checkout refuses the basket before any charge.
    `move` is the latest move onto (or back from) the customer's server, with `can_roll_back` true
    inside the seven-day hold. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteOwnVps]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteOwnVps | None:
    """Read whether a website can move onto the customer's own server, and its move.

     Move a website onto a server that is the customer's alone while we keep managing it. `offered` is
    false while the `site_own_vps` launch switch OR the `site_own_vps_enrol` switch is off for the
    organization (P1-081: the card shows only when the purchase can complete) — then nothing else is
    filled in and the site panel shows no card. `refusal` is why this site cannot move right now (not
    live, not Managed WordPress, already on its own server, already moving, a payment to settle), or
    empty. `sizes` are our own-cloud server sizes in stock now that the move accepts (at least 2 cores
    and 4 GB, x86 only), each with its monthly price per location — the server plan is the whole price:
    the site runs on our standard managed stack (OpenLiteSpeed, multi-PHP, SSL, backups, logs) and needs
    no licence. `enrol_open` says whether a paid basket would be enrolled today (the
    `site_own_vps_enrol` switch) — while it is false, checkout refuses the basket before any charge.
    `move` is the latest move onto (or back from) the customer's server, with `can_roll_back` true
    inside the seven-day hold. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteOwnVps
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
