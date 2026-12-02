from http import HTTPStatus
from typing import Any, cast
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_update_check import PluginUpdateCheck
from ...models.plugin_update_descriptor import PluginUpdateDescriptor
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: PluginUpdateCheck,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/wp/plugin-update/{site_id}".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | Error | PluginUpdateDescriptor | None:
    if response.status_code == 200:
        response_200 = PluginUpdateDescriptor.from_dict(response.json())

        return response_200

    if response.status_code == 204:
        response_204 = cast(Any, None)
        return response_204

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | Error | PluginUpdateDescriptor]:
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
    body: PluginUpdateCheck,
) -> Response[Any | Error | PluginUpdateDescriptor]:
    """What an installed Zinn® plugin polls for updates.

     The WordPress self-hosted update endpoint. It is called by the plugin, not by a person:
    `wp/plugins/*/includes/class-updater.php` posts here on WordPress's own update schedule and turns
    the answer into the ordinary "update available" notice.

    Authenticated by the site's own secret, never by a bearer token — the caller is a WordPress site,
    not a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before installing anything.

    ⛔ A version staff HALTED (`POST /v1/admin/plugin-updates/halts`) is never offered here: the answer
    is the newest offered release that is not halted, or `204` when none is (PF-445).
    ⛔ A site already on the current version gets `204`, not a `200` describing the version it has: the
    updater re-fetches and re-verifies a package whenever it is offered one. Anything unauthenticated,
    stale or unknown is a `404` — never a `401`, so this cannot become an oracle for which site ids
    exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PluginUpdateCheck): What the plugin sends. Its shape is fixed by the code already
            installed on customer sites; it is not ours to change without shipping a new plugin first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PluginUpdateDescriptor]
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
    body: PluginUpdateCheck,
) -> Any | Error | PluginUpdateDescriptor | None:
    """What an installed Zinn® plugin polls for updates.

     The WordPress self-hosted update endpoint. It is called by the plugin, not by a person:
    `wp/plugins/*/includes/class-updater.php` posts here on WordPress's own update schedule and turns
    the answer into the ordinary "update available" notice.

    Authenticated by the site's own secret, never by a bearer token — the caller is a WordPress site,
    not a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before installing anything.

    ⛔ A version staff HALTED (`POST /v1/admin/plugin-updates/halts`) is never offered here: the answer
    is the newest offered release that is not halted, or `204` when none is (PF-445).
    ⛔ A site already on the current version gets `204`, not a `200` describing the version it has: the
    updater re-fetches and re-verifies a package whenever it is offered one. Anything unauthenticated,
    stale or unknown is a `404` — never a `401`, so this cannot become an oracle for which site ids
    exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PluginUpdateCheck): What the plugin sends. Its shape is fixed by the code already
            installed on customer sites; it is not ours to change without shipping a new plugin first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PluginUpdateDescriptor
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
    body: PluginUpdateCheck,
) -> Response[Any | Error | PluginUpdateDescriptor]:
    """What an installed Zinn® plugin polls for updates.

     The WordPress self-hosted update endpoint. It is called by the plugin, not by a person:
    `wp/plugins/*/includes/class-updater.php` posts here on WordPress's own update schedule and turns
    the answer into the ordinary "update available" notice.

    Authenticated by the site's own secret, never by a bearer token — the caller is a WordPress site,
    not a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before installing anything.

    ⛔ A version staff HALTED (`POST /v1/admin/plugin-updates/halts`) is never offered here: the answer
    is the newest offered release that is not halted, or `204` when none is (PF-445).
    ⛔ A site already on the current version gets `204`, not a `200` describing the version it has: the
    updater re-fetches and re-verifies a package whenever it is offered one. Anything unauthenticated,
    stale or unknown is a `404` — never a `401`, so this cannot become an oracle for which site ids
    exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PluginUpdateCheck): What the plugin sends. Its shape is fixed by the code already
            installed on customer sites; it is not ours to change without shipping a new plugin first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | Error | PluginUpdateDescriptor]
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
    body: PluginUpdateCheck,
) -> Any | Error | PluginUpdateDescriptor | None:
    """What an installed Zinn® plugin polls for updates.

     The WordPress self-hosted update endpoint. It is called by the plugin, not by a person:
    `wp/plugins/*/includes/class-updater.php` posts here on WordPress's own update schedule and turns
    the answer into the ordinary "update available" notice.

    Authenticated by the site's own secret, never by a bearer token — the caller is a WordPress site,
    not a principal. The request carries `X-Zinn-Cache-Signature: sha256=HMAC(timestamp + "\\n" + body)`
    keyed with that site's `ZINN_UPDATE_SECRET`, and the response is signed the same way in `X-Zinn-
    Signature` so a site can prove the answer came from us before installing anything.

    ⛔ A version staff HALTED (`POST /v1/admin/plugin-updates/halts`) is never offered here: the answer
    is the newest offered release that is not halted, or `204` when none is (PF-445).
    ⛔ A site already on the current version gets `204`, not a `200` describing the version it has: the
    updater re-fetches and re-verifies a package whenever it is offered one. Anything unauthenticated,
    stale or unknown is a `404` — never a `401`, so this cannot become an oracle for which site ids
    exist.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PluginUpdateCheck): What the plugin sends. Its shape is fixed by the code already
            installed on customer sites; it is not ours to change without shipping a new plugin first.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | Error | PluginUpdateDescriptor
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
