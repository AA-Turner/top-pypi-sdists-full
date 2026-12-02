from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_word_press_zaraz_response_200 import GetAdsWordPressZarazResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/public/ads-wordpress/zaraz",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsWordPressZarazResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsWordPressZarazResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAdsWordPressZarazResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | GetAdsWordPressZarazResponse200]:
    """The plugin's Zaraz step list - the zone connected for this site and what an install would write.

     za-312 (docs/1006.d/features/za-132-133-zarazsync.md §za-312). Site token only. The zone is found
    from the site's own host (its name, then each parent): `zone_names` lists the candidates,
    `connection` is the org's za-131 connection for that zone (or null), `hub_networks` the tracking-hub
    networks an install would write and `skipped` those Zaraz cannot run from a public id. The same
    connection row the dashboard's sync, drift and 30-day undo cover.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsWordPressZarazResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient,
) -> Error | GetAdsWordPressZarazResponse200 | None:
    """The plugin's Zaraz step list - the zone connected for this site and what an install would write.

     za-312 (docs/1006.d/features/za-132-133-zarazsync.md §za-312). Site token only. The zone is found
    from the site's own host (its name, then each parent): `zone_names` lists the candidates,
    `connection` is the org's za-131 connection for that zone (or null), `hub_networks` the tracking-hub
    networks an install would write and `skipped` those Zaraz cannot run from a public id. The same
    connection row the dashboard's sync, drift and 30-day undo cover.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsWordPressZarazResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient,
) -> Response[Error | GetAdsWordPressZarazResponse200]:
    """The plugin's Zaraz step list - the zone connected for this site and what an install would write.

     za-312 (docs/1006.d/features/za-132-133-zarazsync.md §za-312). Site token only. The zone is found
    from the site's own host (its name, then each parent): `zone_names` lists the candidates,
    `connection` is the org's za-131 connection for that zone (or null), `hub_networks` the tracking-hub
    networks an install would write and `skipped` those Zaraz cannot run from a public id. The same
    connection row the dashboard's sync, drift and 30-day undo cover.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsWordPressZarazResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient,
) -> Error | GetAdsWordPressZarazResponse200 | None:
    """The plugin's Zaraz step list - the zone connected for this site and what an install would write.

     za-312 (docs/1006.d/features/za-132-133-zarazsync.md §za-312). Site token only. The zone is found
    from the site's own host (its name, then each parent): `zone_names` lists the candidates,
    `connection` is the org's za-131 connection for that zone (or null), `hub_networks` the tracking-hub
    networks an install would write and `skipped` those Zaraz cannot run from a public id. The same
    connection row the dashboard's sync, drift and 30-day undo cover.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsWordPressZarazResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
