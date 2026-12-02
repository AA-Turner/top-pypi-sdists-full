from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.plugin_version_list import PluginVersionList
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugin-versions",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PluginVersionList | None:
    if response.status_code == 200:
        response_200 = PluginVersionList.from_dict(response.json())

        return response_200

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PluginVersionList]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PluginVersionList]:
    """Every plugin you may download, with its current and older versions.

     For each plugin: its current release, then the newest release of each of the two previous **major**
    versions — for a site that cannot run the current one yet (an older WordPress or PHP), or to roll
    back an update that caused a problem. Download any of them with `downloadPlugin` and `version`.

    ⛔ "Major" is WordPress's own meaning — `x.y`. When `1.2.3` is current the older versions are the
    newest `1.1.x` and the newest `1.0.x`; a superseded patch inside a line (`1.1.0` once `1.1.2`
    exists) is not offered, because the newest release of a line carries every fix that line received.

    Entitlement is the current release's, unchanged: an anonymous caller sees public plugins; a signed-
    in customer also sees `app-only` ones; a `licensed` (paid) plugin is never listed — Freemius sells,
    licenses and updates those. Computed from the published releases on every request — there is no
    hand-maintained list of versions.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginVersionList]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PluginVersionList | None:
    """Every plugin you may download, with its current and older versions.

     For each plugin: its current release, then the newest release of each of the two previous **major**
    versions — for a site that cannot run the current one yet (an older WordPress or PHP), or to roll
    back an update that caused a problem. Download any of them with `downloadPlugin` and `version`.

    ⛔ "Major" is WordPress's own meaning — `x.y`. When `1.2.3` is current the older versions are the
    newest `1.1.x` and the newest `1.0.x`; a superseded patch inside a line (`1.1.0` once `1.1.2`
    exists) is not offered, because the newest release of a line carries every fix that line received.

    Entitlement is the current release's, unchanged: an anonymous caller sees public plugins; a signed-
    in customer also sees `app-only` ones; a `licensed` (paid) plugin is never listed — Freemius sells,
    licenses and updates those. Computed from the published releases on every request — there is no
    hand-maintained list of versions.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginVersionList
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | PluginVersionList]:
    """Every plugin you may download, with its current and older versions.

     For each plugin: its current release, then the newest release of each of the two previous **major**
    versions — for a site that cannot run the current one yet (an older WordPress or PHP), or to roll
    back an update that caused a problem. Download any of them with `downloadPlugin` and `version`.

    ⛔ "Major" is WordPress's own meaning — `x.y`. When `1.2.3` is current the older versions are the
    newest `1.1.x` and the newest `1.0.x`; a superseded patch inside a line (`1.1.0` once `1.1.2`
    exists) is not offered, because the newest release of a line carries every fix that line received.

    Entitlement is the current release's, unchanged: an anonymous caller sees public plugins; a signed-
    in customer also sees `app-only` ones; a `licensed` (paid) plugin is never listed — Freemius sells,
    licenses and updates those. Computed from the published releases on every request — there is no
    hand-maintained list of versions.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PluginVersionList]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | PluginVersionList | None:
    """Every plugin you may download, with its current and older versions.

     For each plugin: its current release, then the newest release of each of the two previous **major**
    versions — for a site that cannot run the current one yet (an older WordPress or PHP), or to roll
    back an update that caused a problem. Download any of them with `downloadPlugin` and `version`.

    ⛔ "Major" is WordPress's own meaning — `x.y`. When `1.2.3` is current the older versions are the
    newest `1.1.x` and the newest `1.0.x`; a superseded patch inside a line (`1.1.0` once `1.1.2`
    exists) is not offered, because the newest release of a line carries every fix that line received.

    Entitlement is the current release's, unchanged: an anonymous caller sees public plugins; a signed-
    in customer also sees `app-only` ones; a `licensed` (paid) plugin is never listed — Freemius sells,
    licenses and updates those. Computed from the published releases on every request — there is no
    hand-maintained list of versions.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PluginVersionList
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
