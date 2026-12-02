from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_ads_plugin_feed_body import SetAdsPluginFeedBody
from ...models.set_ads_plugin_feed_response_200 import SetAdsPluginFeedResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SetAdsPluginFeedBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/plugin-feed".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SetAdsPluginFeedResponse200 | None:
    if response.status_code == 200:
        response_200 = SetAdsPluginFeedResponse200.from_dict(response.json())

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
) -> Response[Error | SetAdsPluginFeedResponse200]:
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
    body: SetAdsPluginFeedBody,
) -> Response[Error | SetAdsPluginFeedResponse200]:
    """Switch the plugin conversion feed on or off for this ad account.

     Gated on `ads.manage`; audit-logged (`ads.plugin_feed_saved`). Nothing is sent to the network here.
    Switching it on starts the account's tracking step (a background workflow, `run_started`): it finds
    the four actions by NAME, queues ONE approve-first change creating any that are missing (applied
    only when approved, inside the account's kill switches and good standing), and maps the ones that
    exist to their outcome kinds — never replacing a mapping you made yourself. A Freemius checkout
    source then also reports free installs and renewals. Switching it off stops that; nothing already on
    the account is removed.

    Args:
        connection_id (UUID):
        body (SetAdsPluginFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsPluginFeedResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsPluginFeedBody,
) -> Error | SetAdsPluginFeedResponse200 | None:
    """Switch the plugin conversion feed on or off for this ad account.

     Gated on `ads.manage`; audit-logged (`ads.plugin_feed_saved`). Nothing is sent to the network here.
    Switching it on starts the account's tracking step (a background workflow, `run_started`): it finds
    the four actions by NAME, queues ONE approve-first change creating any that are missing (applied
    only when approved, inside the account's kill switches and good standing), and maps the ones that
    exist to their outcome kinds — never replacing a mapping you made yourself. A Freemius checkout
    source then also reports free installs and renewals. Switching it off stops that; nothing already on
    the account is removed.

    Args:
        connection_id (UUID):
        body (SetAdsPluginFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsPluginFeedResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsPluginFeedBody,
) -> Response[Error | SetAdsPluginFeedResponse200]:
    """Switch the plugin conversion feed on or off for this ad account.

     Gated on `ads.manage`; audit-logged (`ads.plugin_feed_saved`). Nothing is sent to the network here.
    Switching it on starts the account's tracking step (a background workflow, `run_started`): it finds
    the four actions by NAME, queues ONE approve-first change creating any that are missing (applied
    only when approved, inside the account's kill switches and good standing), and maps the ones that
    exist to their outcome kinds — never replacing a mapping you made yourself. A Freemius checkout
    source then also reports free installs and renewals. Switching it off stops that; nothing already on
    the account is removed.

    Args:
        connection_id (UUID):
        body (SetAdsPluginFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SetAdsPluginFeedResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetAdsPluginFeedBody,
) -> Error | SetAdsPluginFeedResponse200 | None:
    """Switch the plugin conversion feed on or off for this ad account.

     Gated on `ads.manage`; audit-logged (`ads.plugin_feed_saved`). Nothing is sent to the network here.
    Switching it on starts the account's tracking step (a background workflow, `run_started`): it finds
    the four actions by NAME, queues ONE approve-first change creating any that are missing (applied
    only when approved, inside the account's kill switches and good standing), and maps the ones that
    exist to their outcome kinds — never replacing a mapping you made yourself. A Freemius checkout
    source then also reports free installs and renewals. Switching it off stops that; nothing already on
    the account is removed.

    Args:
        connection_id (UUID):
        body (SetAdsPluginFeedBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SetAdsPluginFeedResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
