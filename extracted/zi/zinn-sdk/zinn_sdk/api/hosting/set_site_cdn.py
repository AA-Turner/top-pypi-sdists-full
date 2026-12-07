from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_config import CdnConfig
from ...models.cdn_update import CdnUpdate
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: CdnUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/cdn".format(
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
    body: CdnUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[CdnConfig | Error]:
    """Choose a site's CDN tier.

     Mainstream lines only — a managed (footprint-free) site returns `FOOTPRINT_MANAGED`. Selecting `byo`
    requires an already-connected Cloudflare account, else `NO_CLOUDFLARE_CONNECTION`. Selecting
    `premium` requires a live `cdn_premium` add-on purchase for THIS site (a purchase for another site,
    an unpaid, failed, refunded or lapsed one does not count), else 422 `PURCHASE_REQUIRED` with the
    refusal key `refusal.apiDefault.cdnPremiumPurchaseRequired`; the tier switch never charges.
    Selecting `premium` for an org that is not in good standing (no live plan) returns 422
    `NOT_IN_GOOD_STANDING`. Selecting `off` on a site whose CDN is on and which we serve from our own
    servers returns 409 `CONFLICT` with the refusal key `refusal.edge.originCertificateNotReady` while
    the server holds no browser-trusted certificate for the site's domain (P6e-037): the domain would
    point straight at the server and visitors would see a certificate warning. A domain that was never
    delegated to the CDN zone's nameservers is not refused (its traffic never reached the CDN, so off
    changes nothing). The refusal also starts a browser-trusted (Let's Encrypt) certificate for the
    server, proved through the CDN zone, so the same request succeeds once it is installed (usually
    within minutes). `enterprise` is not selectable on this path. The zone is created or torn down
    asynchronously; the response reflects the requested desired state. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CdnUpdate): The tier is the only input. There is no provider or account field —
            `byo` resolves the connected Cloudflare account server-side, so the client can never point
            a site at an account the org has not connected.

            ⛔⛔ **`tier: passthrough` is REFUSED here** (`INVALID_TIER`), and that is not an asymmetry
            with `byo` to tidy up. This endpoint *records* a choice and moves nothing; for `byo` that
            is harmless because it writes only "which account" facts. Passthrough **is** a routing
            value — its `cname` is where a visitor's resolver ends up — so writing it without
            publishing the record would produce a row every screen agrees with and no DNS record
            supports. There is one door onto passthrough, `startSiteCdnSwap` with `to_kind:
            passthrough`, and it is the one that repoints the apex and removes our zone once the apex
            names your edge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnConfig | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> CdnConfig | Error | None:
    """Choose a site's CDN tier.

     Mainstream lines only — a managed (footprint-free) site returns `FOOTPRINT_MANAGED`. Selecting `byo`
    requires an already-connected Cloudflare account, else `NO_CLOUDFLARE_CONNECTION`. Selecting
    `premium` requires a live `cdn_premium` add-on purchase for THIS site (a purchase for another site,
    an unpaid, failed, refunded or lapsed one does not count), else 422 `PURCHASE_REQUIRED` with the
    refusal key `refusal.apiDefault.cdnPremiumPurchaseRequired`; the tier switch never charges.
    Selecting `premium` for an org that is not in good standing (no live plan) returns 422
    `NOT_IN_GOOD_STANDING`. Selecting `off` on a site whose CDN is on and which we serve from our own
    servers returns 409 `CONFLICT` with the refusal key `refusal.edge.originCertificateNotReady` while
    the server holds no browser-trusted certificate for the site's domain (P6e-037): the domain would
    point straight at the server and visitors would see a certificate warning. A domain that was never
    delegated to the CDN zone's nameservers is not refused (its traffic never reached the CDN, so off
    changes nothing). The refusal also starts a browser-trusted (Let's Encrypt) certificate for the
    server, proved through the CDN zone, so the same request succeeds once it is installed (usually
    within minutes). `enterprise` is not selectable on this path. The zone is created or torn down
    asynchronously; the response reflects the requested desired state. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CdnUpdate): The tier is the only input. There is no provider or account field —
            `byo` resolves the connected Cloudflare account server-side, so the client can never point
            a site at an account the org has not connected.

            ⛔⛔ **`tier: passthrough` is REFUSED here** (`INVALID_TIER`), and that is not an asymmetry
            with `byo` to tidy up. This endpoint *records* a choice and moves nothing; for `byo` that
            is harmless because it writes only "which account" facts. Passthrough **is** a routing
            value — its `cname` is where a visitor's resolver ends up — so writing it without
            publishing the record would produce a row every screen agrees with and no DNS record
            supports. There is one door onto passthrough, `startSiteCdnSwap` with `to_kind:
            passthrough`, and it is the one that repoints the apex and removes our zone once the apex
            names your edge.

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
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[CdnConfig | Error]:
    """Choose a site's CDN tier.

     Mainstream lines only — a managed (footprint-free) site returns `FOOTPRINT_MANAGED`. Selecting `byo`
    requires an already-connected Cloudflare account, else `NO_CLOUDFLARE_CONNECTION`. Selecting
    `premium` requires a live `cdn_premium` add-on purchase for THIS site (a purchase for another site,
    an unpaid, failed, refunded or lapsed one does not count), else 422 `PURCHASE_REQUIRED` with the
    refusal key `refusal.apiDefault.cdnPremiumPurchaseRequired`; the tier switch never charges.
    Selecting `premium` for an org that is not in good standing (no live plan) returns 422
    `NOT_IN_GOOD_STANDING`. Selecting `off` on a site whose CDN is on and which we serve from our own
    servers returns 409 `CONFLICT` with the refusal key `refusal.edge.originCertificateNotReady` while
    the server holds no browser-trusted certificate for the site's domain (P6e-037): the domain would
    point straight at the server and visitors would see a certificate warning. A domain that was never
    delegated to the CDN zone's nameservers is not refused (its traffic never reached the CDN, so off
    changes nothing). The refusal also starts a browser-trusted (Let's Encrypt) certificate for the
    server, proved through the CDN zone, so the same request succeeds once it is installed (usually
    within minutes). `enterprise` is not selectable on this path. The zone is created or torn down
    asynchronously; the response reflects the requested desired state. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CdnUpdate): The tier is the only input. There is no provider or account field —
            `byo` resolves the connected Cloudflare account server-side, so the client can never point
            a site at an account the org has not connected.

            ⛔⛔ **`tier: passthrough` is REFUSED here** (`INVALID_TIER`), and that is not an asymmetry
            with `byo` to tidy up. This endpoint *records* a choice and moves nothing; for `byo` that
            is harmless because it writes only "which account" facts. Passthrough **is** a routing
            value — its `cname` is where a visitor's resolver ends up — so writing it without
            publishing the record would produce a row every screen agrees with and no DNS record
            supports. There is one door onto passthrough, `startSiteCdnSwap` with `to_kind:
            passthrough`, and it is the one that repoints the apex and removes our zone once the apex
            names your edge.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnConfig | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: CdnUpdate,
    idempotency_key: UUID | Unset = UNSET,
) -> CdnConfig | Error | None:
    """Choose a site's CDN tier.

     Mainstream lines only — a managed (footprint-free) site returns `FOOTPRINT_MANAGED`. Selecting `byo`
    requires an already-connected Cloudflare account, else `NO_CLOUDFLARE_CONNECTION`. Selecting
    `premium` requires a live `cdn_premium` add-on purchase for THIS site (a purchase for another site,
    an unpaid, failed, refunded or lapsed one does not count), else 422 `PURCHASE_REQUIRED` with the
    refusal key `refusal.apiDefault.cdnPremiumPurchaseRequired`; the tier switch never charges.
    Selecting `premium` for an org that is not in good standing (no live plan) returns 422
    `NOT_IN_GOOD_STANDING`. Selecting `off` on a site whose CDN is on and which we serve from our own
    servers returns 409 `CONFLICT` with the refusal key `refusal.edge.originCertificateNotReady` while
    the server holds no browser-trusted certificate for the site's domain (P6e-037): the domain would
    point straight at the server and visitors would see a certificate warning. A domain that was never
    delegated to the CDN zone's nameservers is not refused (its traffic never reached the CDN, so off
    changes nothing). The refusal also starts a browser-trusted (Let's Encrypt) certificate for the
    server, proved through the CDN zone, so the same request succeeds once it is installed (usually
    within minutes). `enterprise` is not selectable on this path. The zone is created or torn down
    asynchronously; the response reflects the requested desired state. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        idempotency_key (UUID | Unset):
        body (CdnUpdate): The tier is the only input. There is no provider or account field —
            `byo` resolves the connected Cloudflare account server-side, so the client can never point
            a site at an account the org has not connected.

            ⛔⛔ **`tier: passthrough` is REFUSED here** (`INVALID_TIER`), and that is not an asymmetry
            with `byo` to tidy up. This endpoint *records* a choice and moves nothing; for `byo` that
            is harmless because it writes only "which account" facts. Passthrough **is** a routing
            value — its `cname` is where a visitor's resolver ends up — so writing it without
            publishing the record would produce a row every screen agrees with and no DNS record
            supports. There is one door onto passthrough, `startSiteCdnSwap` with `to_kind:
            passthrough`, and it is the one that repoints the apex and removes our zone once the apex
            names your edge.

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
            idempotency_key=idempotency_key,
        )
    ).parsed
