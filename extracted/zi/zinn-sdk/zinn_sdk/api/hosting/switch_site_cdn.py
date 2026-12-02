from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_config import CdnConfig
from ...models.cdn_switch import CdnSwitch
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CdnSwitch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/switch".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnConfig | Error | None:
    if response.status_code == 200:
        response_200 = CdnConfig.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnConfig | Error]:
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
    body: CdnSwitch,
) -> Response[CdnConfig | Error]:
    """Deprecated: start a move of this site's CDN (use startSiteCdnSwap).

     ⛔ **Deprecated since 2026-09-11; stops answering on 2027-03-11.** Use `startSiteCdnSwap` (`POST
    /v1/sites/{siteId}/cdn/swap`), which names the destination account. Every response carries
    `Deprecation`, `Sunset` and a `Link` to the successor.

    ⛔⛔ **This operation no longer moves the site inside the request, and that is the fix, not a
    regression (D23680).** It used to create the zone on the destination, repoint the site and delete
    the old zone in one call. On a zone-owning CDN the nameservers belong to the ACCOUNT, so your
    registrar still pointed at the old zone when it was deleted — the site went dark and the response
    said `200` with `old_zone_removed: true`. It now starts the same durable move as `startSiteCdnSwap`:
    the old zone is removed **only once your domain is observed answering from the new nameservers**,
    and every failure leaves the site serving where it was.

    **The response shape is unchanged** — `CdnConfig`, `200` — and says only what is true the moment the
    move starts: the configuration is still the source's, `old_zone_removed` is `false` and
    `nameservers` is empty (the destination zone does not exist yet). `swap` is the move itself; poll
    `getSiteCdnSwap` for its progress and for the nameservers to set at your registrar.

    `{"to_own": true}` means your one usable CDN account. With more than one connected it is refused
    with a sentence naming `startSiteCdnSwap`, rather than guessed. A request for where the site already
    is answers `200` with `swap: null` and starts nothing.

    ⛔ There is no origin, zone or account field: every one is derived server-side from what the site is
    placed on. A Footprint-Free site needs `footprint_acknowledged` to move **onto** its own account
    (owner ruling G-3) and needs nothing to move back. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnConfig | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnSwitch,
) -> CdnConfig | Error | None:
    """Deprecated: start a move of this site's CDN (use startSiteCdnSwap).

     ⛔ **Deprecated since 2026-09-11; stops answering on 2027-03-11.** Use `startSiteCdnSwap` (`POST
    /v1/sites/{siteId}/cdn/swap`), which names the destination account. Every response carries
    `Deprecation`, `Sunset` and a `Link` to the successor.

    ⛔⛔ **This operation no longer moves the site inside the request, and that is the fix, not a
    regression (D23680).** It used to create the zone on the destination, repoint the site and delete
    the old zone in one call. On a zone-owning CDN the nameservers belong to the ACCOUNT, so your
    registrar still pointed at the old zone when it was deleted — the site went dark and the response
    said `200` with `old_zone_removed: true`. It now starts the same durable move as `startSiteCdnSwap`:
    the old zone is removed **only once your domain is observed answering from the new nameservers**,
    and every failure leaves the site serving where it was.

    **The response shape is unchanged** — `CdnConfig`, `200` — and says only what is true the moment the
    move starts: the configuration is still the source's, `old_zone_removed` is `false` and
    `nameservers` is empty (the destination zone does not exist yet). `swap` is the move itself; poll
    `getSiteCdnSwap` for its progress and for the nameservers to set at your registrar.

    `{"to_own": true}` means your one usable CDN account. With more than one connected it is refused
    with a sentence naming `startSiteCdnSwap`, rather than guessed. A request for where the site already
    is answers `200` with `swap: null` and starts nothing.

    ⛔ There is no origin, zone or account field: every one is derived server-side from what the site is
    placed on. A Footprint-Free site needs `footprint_acknowledged` to move **onto** its own account
    (owner ruling G-3) and needs nothing to move back. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnConfig | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnSwitch,
) -> Response[CdnConfig | Error]:
    """Deprecated: start a move of this site's CDN (use startSiteCdnSwap).

     ⛔ **Deprecated since 2026-09-11; stops answering on 2027-03-11.** Use `startSiteCdnSwap` (`POST
    /v1/sites/{siteId}/cdn/swap`), which names the destination account. Every response carries
    `Deprecation`, `Sunset` and a `Link` to the successor.

    ⛔⛔ **This operation no longer moves the site inside the request, and that is the fix, not a
    regression (D23680).** It used to create the zone on the destination, repoint the site and delete
    the old zone in one call. On a zone-owning CDN the nameservers belong to the ACCOUNT, so your
    registrar still pointed at the old zone when it was deleted — the site went dark and the response
    said `200` with `old_zone_removed: true`. It now starts the same durable move as `startSiteCdnSwap`:
    the old zone is removed **only once your domain is observed answering from the new nameservers**,
    and every failure leaves the site serving where it was.

    **The response shape is unchanged** — `CdnConfig`, `200` — and says only what is true the moment the
    move starts: the configuration is still the source's, `old_zone_removed` is `false` and
    `nameservers` is empty (the destination zone does not exist yet). `swap` is the move itself; poll
    `getSiteCdnSwap` for its progress and for the nameservers to set at your registrar.

    `{"to_own": true}` means your one usable CDN account. With more than one connected it is refused
    with a sentence naming `startSiteCdnSwap`, rather than guessed. A request for where the site already
    is answers `200` with `swap: null` and starts nothing.

    ⛔ There is no origin, zone or account field: every one is derived server-side from what the site is
    placed on. A Footprint-Free site needs `footprint_acknowledged` to move **onto** its own account
    (owner ruling G-3) and needs nothing to move back. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnConfig | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnSwitch,
) -> CdnConfig | Error | None:
    """Deprecated: start a move of this site's CDN (use startSiteCdnSwap).

     ⛔ **Deprecated since 2026-09-11; stops answering on 2027-03-11.** Use `startSiteCdnSwap` (`POST
    /v1/sites/{siteId}/cdn/swap`), which names the destination account. Every response carries
    `Deprecation`, `Sunset` and a `Link` to the successor.

    ⛔⛔ **This operation no longer moves the site inside the request, and that is the fix, not a
    regression (D23680).** It used to create the zone on the destination, repoint the site and delete
    the old zone in one call. On a zone-owning CDN the nameservers belong to the ACCOUNT, so your
    registrar still pointed at the old zone when it was deleted — the site went dark and the response
    said `200` with `old_zone_removed: true`. It now starts the same durable move as `startSiteCdnSwap`:
    the old zone is removed **only once your domain is observed answering from the new nameservers**,
    and every failure leaves the site serving where it was.

    **The response shape is unchanged** — `CdnConfig`, `200` — and says only what is true the moment the
    move starts: the configuration is still the source's, `old_zone_removed` is `false` and
    `nameservers` is empty (the destination zone does not exist yet). `swap` is the move itself; poll
    `getSiteCdnSwap` for its progress and for the nameservers to set at your registrar.

    `{"to_own": true}` means your one usable CDN account. With more than one connected it is refused
    with a sentence naming `startSiteCdnSwap`, rather than guessed. A request for where the site already
    is answers `200` with `swap: null` and starts nothing.

    ⛔ There is no origin, zone or account field: every one is derived server-side from what the site is
    placed on. A Footprint-Free site needs `footprint_acknowledged` to move **onto** its own account
    (owner ruling G-3) and needs nothing to move back. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwitch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnConfig | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
