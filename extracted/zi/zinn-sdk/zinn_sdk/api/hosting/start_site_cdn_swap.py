from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_swap import CdnSwap
from ...models.cdn_swap_request import CdnSwapRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CdnSwapRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/swap".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> CdnSwap | Error | None:
    if response.status_code == 202:
        response_202 = CdnSwap.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[CdnSwap | Error]:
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
    body: CdnSwapRequest,
) -> Response[CdnSwap | Error]:
    """Move this site's CDN to a named destination.

     Starts a **durable** move of this site's CDN to the destination you name, and answers `202` with a
    row to poll.

    ⭐ **The one way a site's CDN moves.** The deprecated `switchSiteCdn` and the staff `rotateSiteCdn`
    start this same workflow; they differ only in how the destination is named. `switchSiteCdn` takes
    `{to_own: boolean}`, which cannot name one of several accounts; this takes `{to_kind,
    to_account_id}`.

    ⭐⭐ **Asynchronous because of a step no request can hold.** The move only finishes once your
    registrar points at the destination's nameservers — minutes if the domain is registered with us,
    days if it is not. The source zone is removed **only after the new nameservers are observed
    answering**, so there is no moment at which your domain names an edge that is not there. Poll
    `getSiteCdnSwap`.

    Every step can be undone and every failure leaves the site serving: if the destination refuses the
    zone, or the credential has been revoked since you connected it, the site carries on being served
    exactly where it was.

    A Footprint-Free site needs `footprint_acknowledged` to move onto one account of your own (owner
    ruling G-3) — every site on one account can be linked to every other on it, which is the connection
    that line exists to prevent. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwapRequest): Where to move this site's CDN.

            ⛔ `to_kind` has no default, deliberately: a default here would be a destructive one
            reached by omission, which is the same reason `CdnSwitch.to_own` is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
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
    body: CdnSwapRequest,
) -> CdnSwap | Error | None:
    """Move this site's CDN to a named destination.

     Starts a **durable** move of this site's CDN to the destination you name, and answers `202` with a
    row to poll.

    ⭐ **The one way a site's CDN moves.** The deprecated `switchSiteCdn` and the staff `rotateSiteCdn`
    start this same workflow; they differ only in how the destination is named. `switchSiteCdn` takes
    `{to_own: boolean}`, which cannot name one of several accounts; this takes `{to_kind,
    to_account_id}`.

    ⭐⭐ **Asynchronous because of a step no request can hold.** The move only finishes once your
    registrar points at the destination's nameservers — minutes if the domain is registered with us,
    days if it is not. The source zone is removed **only after the new nameservers are observed
    answering**, so there is no moment at which your domain names an edge that is not there. Poll
    `getSiteCdnSwap`.

    Every step can be undone and every failure leaves the site serving: if the destination refuses the
    zone, or the credential has been revoked since you connected it, the site carries on being served
    exactly where it was.

    A Footprint-Free site needs `footprint_acknowledged` to move onto one account of your own (owner
    ruling G-3) — every site on one account can be linked to every other on it, which is the connection
    that line exists to prevent. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwapRequest): Where to move this site's CDN.

            ⛔ `to_kind` has no default, deliberately: a default here would be a destructive one
            reached by omission, which is the same reason `CdnSwitch.to_own` is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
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
    body: CdnSwapRequest,
) -> Response[CdnSwap | Error]:
    """Move this site's CDN to a named destination.

     Starts a **durable** move of this site's CDN to the destination you name, and answers `202` with a
    row to poll.

    ⭐ **The one way a site's CDN moves.** The deprecated `switchSiteCdn` and the staff `rotateSiteCdn`
    start this same workflow; they differ only in how the destination is named. `switchSiteCdn` takes
    `{to_own: boolean}`, which cannot name one of several accounts; this takes `{to_kind,
    to_account_id}`.

    ⭐⭐ **Asynchronous because of a step no request can hold.** The move only finishes once your
    registrar points at the destination's nameservers — minutes if the domain is registered with us,
    days if it is not. The source zone is removed **only after the new nameservers are observed
    answering**, so there is no moment at which your domain names an edge that is not there. Poll
    `getSiteCdnSwap`.

    Every step can be undone and every failure leaves the site serving: if the destination refuses the
    zone, or the credential has been revoked since you connected it, the site carries on being served
    exactly where it was.

    A Footprint-Free site needs `footprint_acknowledged` to move onto one account of your own (owner
    ruling G-3) — every site on one account can be linked to every other on it, which is the connection
    that line exists to prevent. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwapRequest): Where to move this site's CDN.

            ⛔ `to_kind` has no default, deliberately: a default here would be a destructive one
            reached by omission, which is the same reason `CdnSwitch.to_own` is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwap | Error]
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
    body: CdnSwapRequest,
) -> CdnSwap | Error | None:
    """Move this site's CDN to a named destination.

     Starts a **durable** move of this site's CDN to the destination you name, and answers `202` with a
    row to poll.

    ⭐ **The one way a site's CDN moves.** The deprecated `switchSiteCdn` and the staff `rotateSiteCdn`
    start this same workflow; they differ only in how the destination is named. `switchSiteCdn` takes
    `{to_own: boolean}`, which cannot name one of several accounts; this takes `{to_kind,
    to_account_id}`.

    ⭐⭐ **Asynchronous because of a step no request can hold.** The move only finishes once your
    registrar points at the destination's nameservers — minutes if the domain is registered with us,
    days if it is not. The source zone is removed **only after the new nameservers are observed
    answering**, so there is no moment at which your domain names an edge that is not there. Poll
    `getSiteCdnSwap`.

    Every step can be undone and every failure leaves the site serving: if the destination refuses the
    zone, or the credential has been revoked since you connected it, the site carries on being served
    exactly where it was.

    A Footprint-Free site needs `footprint_acknowledged` to move onto one account of your own (owner
    ruling G-3) — every site on one account can be linked to every other on it, which is the connection
    that line exists to prevent. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CdnSwapRequest): Where to move this site's CDN.

            ⛔ `to_kind` has no default, deliberately: a default here would be a destructive one
            reached by omission, which is the same reason `CdnSwitch.to_own` is required.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwap | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
