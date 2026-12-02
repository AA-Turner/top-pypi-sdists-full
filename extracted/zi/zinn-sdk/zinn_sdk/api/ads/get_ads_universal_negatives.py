from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_universal_negatives import AdsUniversalNegatives
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/universal-negatives".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsUniversalNegatives | Error | None:
    if response.status_code == 200:
        response_200 = AdsUniversalNegatives.from_dict(response.json())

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
) -> Response[AdsUniversalNegatives | Error]:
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
) -> Response[AdsUniversalNegatives | Error]:
    """The ad account's one list of universal negative keywords and its sync state.

     za-333. Gated on `ads.view`. The za-217 junk set (searches for a free host or a free blog platform)
    kept as ONE account-level negative keyword list on Google (at most 1,000 entries; an existing
    account-level list is used) and ONE shared negative keyword list associated with every campaign on
    Microsoft (at most 5,000), instead of a copy on every campaign. Each audit reads the account, adds
    what is missing through the change queue (approve-first, kill switches, good standing, the collision
    replay), reads the list back, and only then removes the per-campaign copies it covers, each with its
    Undo. `sync` is what the latest audit read and did (null before the first); read from the stored
    audit, never from the network in this request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsUniversalNegatives | Error]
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
) -> AdsUniversalNegatives | Error | None:
    """The ad account's one list of universal negative keywords and its sync state.

     za-333. Gated on `ads.view`. The za-217 junk set (searches for a free host or a free blog platform)
    kept as ONE account-level negative keyword list on Google (at most 1,000 entries; an existing
    account-level list is used) and ONE shared negative keyword list associated with every campaign on
    Microsoft (at most 5,000), instead of a copy on every campaign. Each audit reads the account, adds
    what is missing through the change queue (approve-first, kill switches, good standing, the collision
    replay), reads the list back, and only then removes the per-campaign copies it covers, each with its
    Undo. `sync` is what the latest audit read and did (null before the first); read from the stored
    audit, never from the network in this request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsUniversalNegatives | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsUniversalNegatives | Error]:
    """The ad account's one list of universal negative keywords and its sync state.

     za-333. Gated on `ads.view`. The za-217 junk set (searches for a free host or a free blog platform)
    kept as ONE account-level negative keyword list on Google (at most 1,000 entries; an existing
    account-level list is used) and ONE shared negative keyword list associated with every campaign on
    Microsoft (at most 5,000), instead of a copy on every campaign. Each audit reads the account, adds
    what is missing through the change queue (approve-first, kill switches, good standing, the collision
    replay), reads the list back, and only then removes the per-campaign copies it covers, each with its
    Undo. `sync` is what the latest audit read and did (null before the first); read from the stored
    audit, never from the network in this request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsUniversalNegatives | Error]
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
) -> AdsUniversalNegatives | Error | None:
    """The ad account's one list of universal negative keywords and its sync state.

     za-333. Gated on `ads.view`. The za-217 junk set (searches for a free host or a free blog platform)
    kept as ONE account-level negative keyword list on Google (at most 1,000 entries; an existing
    account-level list is used) and ONE shared negative keyword list associated with every campaign on
    Microsoft (at most 5,000), instead of a copy on every campaign. Each audit reads the account, adds
    what is missing through the change queue (approve-first, kill switches, good standing, the collision
    replay), reads the list back, and only then removes the per-campaign copies it covers, each with its
    Undo. `sync` is what the latest audit read and did (null before the first); read from the stored
    audit, never from the network in this request.

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsUniversalNegatives | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
