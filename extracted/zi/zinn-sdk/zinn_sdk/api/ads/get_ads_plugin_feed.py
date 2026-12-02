from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_plugin_feed import AdsPluginFeed
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/plugin-feed".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsPluginFeed | Error | None:
    if response.status_code == 200:
        response_200 = AdsPluginFeed.from_dict(response.json())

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
) -> Response[AdsPluginFeed | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsPluginFeed | Error]:
    """The plugin conversion actions on your own ad account and what each recorded (za-96).

     Gated on `ads.view`. Read from our database only (no network call). For a plugin seller: four
    conversion actions on the account — the purchase is PRIMARY (what the campaigns bid on), the trial,
    the free install and the renewal are SECONDARY (observed, never bid on). Each role has a `state`:
    `mapped` (the action exists and its outcome kind uploads to it), `kept_yours` (the action exists but
    you had already mapped that kind to another action — yours is kept), `queued` (the create is waiting
    in your change queue for approval), `declined` (you rejected or undid the create; switch the feed
    off and on to be asked again) or `missing` (the next tracking step looks). `received` / `uploaded`
    count that kind's outcomes over the last `window_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsPluginFeed | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsPluginFeed | Error | None:
    """The plugin conversion actions on your own ad account and what each recorded (za-96).

     Gated on `ads.view`. Read from our database only (no network call). For a plugin seller: four
    conversion actions on the account — the purchase is PRIMARY (what the campaigns bid on), the trial,
    the free install and the renewal are SECONDARY (observed, never bid on). Each role has a `state`:
    `mapped` (the action exists and its outcome kind uploads to it), `kept_yours` (the action exists but
    you had already mapped that kind to another action — yours is kept), `queued` (the create is waiting
    in your change queue for approval), `declined` (you rejected or undid the create; switch the feed
    off and on to be asked again) or `missing` (the next tracking step looks). `received` / `uploaded`
    count that kind's outcomes over the last `window_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsPluginFeed | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsPluginFeed | Error]:
    """The plugin conversion actions on your own ad account and what each recorded (za-96).

     Gated on `ads.view`. Read from our database only (no network call). For a plugin seller: four
    conversion actions on the account — the purchase is PRIMARY (what the campaigns bid on), the trial,
    the free install and the renewal are SECONDARY (observed, never bid on). Each role has a `state`:
    `mapped` (the action exists and its outcome kind uploads to it), `kept_yours` (the action exists but
    you had already mapped that kind to another action — yours is kept), `queued` (the create is waiting
    in your change queue for approval), `declined` (you rejected or undid the create; switch the feed
    off and on to be asked again) or `missing` (the next tracking step looks). `received` / `uploaded`
    count that kind's outcomes over the last `window_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsPluginFeed | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsPluginFeed | Error | None:
    """The plugin conversion actions on your own ad account and what each recorded (za-96).

     Gated on `ads.view`. Read from our database only (no network call). For a plugin seller: four
    conversion actions on the account — the purchase is PRIMARY (what the campaigns bid on), the trial,
    the free install and the renewal are SECONDARY (observed, never bid on). Each role has a `state`:
    `mapped` (the action exists and its outcome kind uploads to it), `kept_yours` (the action exists but
    you had already mapped that kind to another action — yours is kept), `queued` (the create is waiting
    in your change queue for approval), `declined` (you rejected or undid the create; switch the feed
    off and on to be asked again) or `missing` (the next tracking step looks). `received` / `uploaded`
    count that kind's outcomes over the last `window_days`.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsPluginFeed | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
