from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_launch_brief import AdsLaunchBrief
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    brief_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/briefs/{brief_id}".format(
            brief_id=quote(str(brief_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsLaunchBrief | Error | None:
    if response.status_code == 200:
        response_200 = AdsLaunchBrief.from_dict(response.json())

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
) -> Response[AdsLaunchBrief | Error]:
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
) -> Response[AdsLaunchBrief | Error]:
    """One brief with each network's plan and the networks it could add now.

     Gated on `ads.view`. `can_add` lists the live, connected networks not on the brief yet (za-293).

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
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
) -> AdsLaunchBrief | Error | None:
    """One brief with each network's plan and the networks it could add now.

     Gated on `ads.view`. `can_add` lists the live, connected networks not on the brief yet (za-293).

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return sync_detailed(
        brief_id=brief_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    brief_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsLaunchBrief | Error]:
    """One brief with each network's plan and the networks it could add now.

     Gated on `ads.view`. `can_add` lists the live, connected networks not on the brief yet (za-293).

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsLaunchBrief | Error]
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
) -> AdsLaunchBrief | Error | None:
    """One brief with each network's plan and the networks it could add now.

     Gated on `ads.view`. `can_add` lists the live, connected networks not on the brief yet (za-293).

    Args:
        brief_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsLaunchBrief | Error
    """

    return (
        await asyncio_detailed(
            brief_id=brief_id,
            client=client,
        )
    ).parsed
