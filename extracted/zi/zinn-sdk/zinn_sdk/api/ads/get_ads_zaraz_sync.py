from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_ads_zaraz_sync_response_200 import GetAdsZarazSyncResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/zaraz/connections/{connection_id}/sync".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetAdsZarazSyncResponse200 | None:
    if response.status_code == 200:
        response_200 = GetAdsZarazSyncResponse200.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetAdsZarazSyncResponse200]:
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
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsZarazSyncResponse200]:
    """The zone's sync state - drift against the agreed version and the hub, and the versions.

     za-133 (docs/1006 §110). Gated on `ads.view`. `drift.state` is `not_installed`, `in_sync`,
    `edited_in_cloudflare`, `hub_ahead` or `both`, as of `drift_checked_at` (the daily sweep, or a
    refresh). Versions from the last `undo_days` days can be restored.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsZarazSyncResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAdsZarazSyncResponse200 | None:
    """The zone's sync state - drift against the agreed version and the hub, and the versions.

     za-133 (docs/1006 §110). Gated on `ads.view`. `drift.state` is `not_installed`, `in_sync`,
    `edited_in_cloudflare`, `hub_ahead` or `both`, as of `drift_checked_at` (the daily sweep, or a
    refresh). Versions from the last `undo_days` days can be restored.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsZarazSyncResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | GetAdsZarazSyncResponse200]:
    """The zone's sync state - drift against the agreed version and the hub, and the versions.

     za-133 (docs/1006 §110). Gated on `ads.view`. `drift.state` is `not_installed`, `in_sync`,
    `edited_in_cloudflare`, `hub_ahead` or `both`, as of `drift_checked_at` (the daily sweep, or a
    refresh). Versions from the last `undo_days` days can be restored.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetAdsZarazSyncResponse200]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | GetAdsZarazSyncResponse200 | None:
    """The zone's sync state - drift against the agreed version and the hub, and the versions.

     za-133 (docs/1006 §110). Gated on `ads.view`. `drift.state` is `not_installed`, `in_sync`,
    `edited_in_cloudflare`, `hub_ahead` or `both`, as of `drift_checked_at` (the daily sweep, or a
    refresh). Versions from the last `undo_days` days can be restored.

    Args:
        connection_id (UUID):
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetAdsZarazSyncResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            org_id=org_id,
        )
    ).parsed
