from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.empty_ads_audience_response_202 import EmptyAdsAudienceResponse202
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    audience_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/ads/connections/{connection_id}/audiences/{audience_id}".format(
            connection_id=quote(str(connection_id), safe=""),
            audience_id=quote(str(audience_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EmptyAdsAudienceResponse202 | Error | None:
    if response.status_code == 202:
        response_202 = EmptyAdsAudienceResponse202.from_dict(response.json())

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
) -> Response[EmptyAdsAudienceResponse202 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[EmptyAdsAudienceResponse202 | Error]:
    """Empty a Customer Match list — everyone on it is removed at the network.

     Gated on `ads.manage`; audit action `ads.audience_emptied`. A removal needs no consent. The list
    then stays idle; its hashes are dropped once the network confirms the removal. A deleted list no
    longer counts toward the 50-list limit and its name can be used again (OWNERFIX-B); a new list of
    that name is created at the network with a short id tail, because the old remote list keeps its name
    there.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmptyAdsAudienceResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> EmptyAdsAudienceResponse202 | Error | None:
    """Empty a Customer Match list — everyone on it is removed at the network.

     Gated on `ads.manage`; audit action `ads.audience_emptied`. A removal needs no consent. The list
    then stays idle; its hashes are dropped once the network confirms the removal. A deleted list no
    longer counts toward the 50-list limit and its name can be used again (OWNERFIX-B); a new list of
    that name is created at the network with a short id tail, because the old remote list keeps its name
    there.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmptyAdsAudienceResponse202 | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        audience_id=audience_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[EmptyAdsAudienceResponse202 | Error]:
    """Empty a Customer Match list — everyone on it is removed at the network.

     Gated on `ads.manage`; audit action `ads.audience_emptied`. A removal needs no consent. The list
    then stays idle; its hashes are dropped once the network confirms the removal. A deleted list no
    longer counts toward the 50-list limit and its name can be used again (OWNERFIX-B); a new list of
    that name is created at the network with a short id tail, because the old remote list keeps its name
    there.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EmptyAdsAudienceResponse202 | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        audience_id=audience_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    audience_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> EmptyAdsAudienceResponse202 | Error | None:
    """Empty a Customer Match list — everyone on it is removed at the network.

     Gated on `ads.manage`; audit action `ads.audience_emptied`. A removal needs no consent. The list
    then stays idle; its hashes are dropped once the network confirms the removal. A deleted list no
    longer counts toward the 50-list limit and its name can be used again (OWNERFIX-B); a new list of
    that name is created at the network with a short id tail, because the old remote list keeps its name
    there.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EmptyAdsAudienceResponse202 | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            audience_id=audience_id,
            client=client,
        )
    ).parsed
