from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_brief_unlaunch import AdsBriefUnlaunch
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    brief_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/briefs/{brief_id}/unlaunch".format(
            brief_id=quote(str(brief_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsBriefUnlaunch | Error | None:
    if response.status_code == 200:
        response_200 = AdsBriefUnlaunch.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[AdsBriefUnlaunch | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsBriefUnlaunch | Error]:
    """What Unlaunch would pause or cancel now (nothing is written).

     Gated on `ads.view` (za-317). Each launched change and campaign with the state Unlaunch would move
    it to (`will_cancel`, `will_pause`, `in_flight`, …). Once an Unlaunch has started, its recorded
    progress.

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBriefUnlaunch | Error]
    """

    kwargs = _get_kwargs(
        brief_id=brief_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsBriefUnlaunch | Error | None:
    """What Unlaunch would pause or cancel now (nothing is written).

     Gated on `ads.view` (za-317). Each launched change and campaign with the state Unlaunch would move
    it to (`will_cancel`, `will_pause`, `in_flight`, …). Once an Unlaunch has started, its recorded
    progress.

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBriefUnlaunch | Error
    """

    return sync_detailed(
        brief_id=brief_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsBriefUnlaunch | Error]:
    """What Unlaunch would pause or cancel now (nothing is written).

     Gated on `ads.view` (za-317). Each launched change and campaign with the state Unlaunch would move
    it to (`will_cancel`, `will_pause`, `in_flight`, …). Once an Unlaunch has started, its recorded
    progress.

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsBriefUnlaunch | Error]
    """

    kwargs = _get_kwargs(
        brief_id=brief_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsBriefUnlaunch | Error | None:
    """What Unlaunch would pause or cancel now (nothing is written).

     Gated on `ads.view` (za-317). Each launched change and campaign with the state Unlaunch would move
    it to (`will_cancel`, `will_pause`, `in_flight`, …). Once an Unlaunch has started, its recorded
    progress.

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsBriefUnlaunch | Error
    """

    return (
        await asyncio_detailed(
            brief_id=brief_id,
            client=client,
        )
    ).parsed
