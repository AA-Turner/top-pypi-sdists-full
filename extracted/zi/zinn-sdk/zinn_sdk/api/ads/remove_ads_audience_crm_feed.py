from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.remove_ads_audience_crm_feed_response_202 import RemoveAdsAudienceCrmFeedResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    audience_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/ads/connections/{connection_id}/audiences/{audience_id}/crm-feed".format(
            connection_id=quote(str(connection_id), safe=""),
            audience_id=quote(str(audience_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RemoveAdsAudienceCrmFeedResponse202 | None:
    if response.status_code == 202:
        response_202 = RemoveAdsAudienceCrmFeedResponse202.from_dict(response.json())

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
) -> Response[Error | RemoveAdsAudienceCrmFeedResponse202]:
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
) -> Response[Error | RemoveAdsAudienceCrmFeedResponse202]:
    """Stop filling a list from the CRM; everyone it added is removed.

     za-95. Gated on `ads.manage`; audit action `ads.audience_crm_feed_removed`. The list stays and can
    take uploads again.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RemoveAdsAudienceCrmFeedResponse202]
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
) -> Error | RemoveAdsAudienceCrmFeedResponse202 | None:
    """Stop filling a list from the CRM; everyone it added is removed.

     za-95. Gated on `ads.manage`; audit action `ads.audience_crm_feed_removed`. The list stays and can
    take uploads again.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RemoveAdsAudienceCrmFeedResponse202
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
) -> Response[Error | RemoveAdsAudienceCrmFeedResponse202]:
    """Stop filling a list from the CRM; everyone it added is removed.

     za-95. Gated on `ads.manage`; audit action `ads.audience_crm_feed_removed`. The list stays and can
    take uploads again.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RemoveAdsAudienceCrmFeedResponse202]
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
) -> Error | RemoveAdsAudienceCrmFeedResponse202 | None:
    """Stop filling a list from the CRM; everyone it added is removed.

     za-95. Gated on `ads.manage`; audit action `ads.audience_crm_feed_removed`. The list stays and can
    take uploads again.

    Args:
        connection_id (UUID):
        audience_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RemoveAdsAudienceCrmFeedResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            audience_id=audience_id,
            client=client,
        )
    ).parsed
