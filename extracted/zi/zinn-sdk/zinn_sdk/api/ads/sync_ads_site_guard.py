from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.sync_ads_site_guard_response_202 import SyncAdsSiteGuardResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    guard_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/site-guards/{guard_id}/sync".format(
            connection_id=quote(str(connection_id), safe=""),
            guard_id=quote(str(guard_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyncAdsSiteGuardResponse202 | None:
    if response.status_code == 202:
        response_202 = SyncAdsSiteGuardResponse202.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SyncAdsSiteGuardResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    guard_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SyncAdsSiteGuardResponse202]:
    """Check now — reconcile a site guard to its monitor (za-N1).

     Gated on `ads.manage`. Starts the guard's Temporal workflow, which pauses or re-enables the
    campaigns to match the monitor's current state; the card shows the result once it has run.

    Args:
        connection_id (UUID):
        guard_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsSiteGuardResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        guard_id=guard_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    guard_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SyncAdsSiteGuardResponse202 | None:
    """Check now — reconcile a site guard to its monitor (za-N1).

     Gated on `ads.manage`. Starts the guard's Temporal workflow, which pauses or re-enables the
    campaigns to match the monitor's current state; the card shows the result once it has run.

    Args:
        connection_id (UUID):
        guard_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsSiteGuardResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        guard_id=guard_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    guard_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SyncAdsSiteGuardResponse202]:
    """Check now — reconcile a site guard to its monitor (za-N1).

     Gated on `ads.manage`. Starts the guard's Temporal workflow, which pauses or re-enables the
    campaigns to match the monitor's current state; the card shows the result once it has run.

    Args:
        connection_id (UUID):
        guard_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyncAdsSiteGuardResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        guard_id=guard_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    guard_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SyncAdsSiteGuardResponse202 | None:
    """Check now — reconcile a site guard to its monitor (za-N1).

     Gated on `ads.manage`. Starts the guard's Temporal workflow, which pauses or re-enables the
    campaigns to match the monitor's current state; the card shows the result once it has run.

    Args:
        connection_id (UUID):
        guard_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyncAdsSiteGuardResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            guard_id=guard_id,
            client=client,
        )
    ).parsed
