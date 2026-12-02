from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_ads_linkedin_campaigns_response_200 import ListAdsLinkedinCampaignsResponse200
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/linkedin/campaigns".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListAdsLinkedinCampaignsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListAdsLinkedinCampaignsResponse200.from_dict(response.json())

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
) -> Response[Error | ListAdsLinkedinCampaignsResponse200]:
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
) -> Response[Error | ListAdsLinkedinCampaignsResponse200]:
    """A LinkedIn ad account's campaigns with status, daily budget, bid and 7-day spend (LIFULL).

     Gated on `ads.view`. Read from LinkedIn now: every campaign that is not removed, with its status,
    whether it serves now, its daily and total budget and its bid (micros of the campaign's currency,
    `null` when it has none) and its spend over the last `days` days. `write` is the connection's
    `linkedin_write` (whether LinkedIn granted `rw_ads`, so a change can be sent). Refusals (`422`):
    `noSuchConnection` (not a LinkedIn connection), `needsReconnect` (LinkedIn refused the sign-in:
    revoked or expired), `linkedinReadFailed` (LinkedIn did not answer; the error carries the §2.57
    `failure` class and, on an outage, LinkedIn's status board).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsLinkedinCampaignsResponse200]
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
) -> Error | ListAdsLinkedinCampaignsResponse200 | None:
    """A LinkedIn ad account's campaigns with status, daily budget, bid and 7-day spend (LIFULL).

     Gated on `ads.view`. Read from LinkedIn now: every campaign that is not removed, with its status,
    whether it serves now, its daily and total budget and its bid (micros of the campaign's currency,
    `null` when it has none) and its spend over the last `days` days. `write` is the connection's
    `linkedin_write` (whether LinkedIn granted `rw_ads`, so a change can be sent). Refusals (`422`):
    `noSuchConnection` (not a LinkedIn connection), `needsReconnect` (LinkedIn refused the sign-in:
    revoked or expired), `linkedinReadFailed` (LinkedIn did not answer; the error carries the §2.57
    `failure` class and, on an outage, LinkedIn's status board).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsLinkedinCampaignsResponse200
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListAdsLinkedinCampaignsResponse200]:
    """A LinkedIn ad account's campaigns with status, daily budget, bid and 7-day spend (LIFULL).

     Gated on `ads.view`. Read from LinkedIn now: every campaign that is not removed, with its status,
    whether it serves now, its daily and total budget and its bid (micros of the campaign's currency,
    `null` when it has none) and its spend over the last `days` days. `write` is the connection's
    `linkedin_write` (whether LinkedIn granted `rw_ads`, so a change can be sent). Refusals (`422`):
    `noSuchConnection` (not a LinkedIn connection), `needsReconnect` (LinkedIn refused the sign-in:
    revoked or expired), `linkedinReadFailed` (LinkedIn did not answer; the error carries the §2.57
    `failure` class and, on an outage, LinkedIn's status board).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListAdsLinkedinCampaignsResponse200]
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
) -> Error | ListAdsLinkedinCampaignsResponse200 | None:
    """A LinkedIn ad account's campaigns with status, daily budget, bid and 7-day spend (LIFULL).

     Gated on `ads.view`. Read from LinkedIn now: every campaign that is not removed, with its status,
    whether it serves now, its daily and total budget and its bid (micros of the campaign's currency,
    `null` when it has none) and its spend over the last `days` days. `write` is the connection's
    `linkedin_write` (whether LinkedIn granted `rw_ads`, so a change can be sent). Refusals (`422`):
    `noSuchConnection` (not a LinkedIn connection), `needsReconnect` (LinkedIn refused the sign-in:
    revoked or expired), `linkedinReadFailed` (LinkedIn did not answer; the error carries the §2.57
    `failure` class and, on an outage, LinkedIn's status board).

    Args:
        connection_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListAdsLinkedinCampaignsResponse200
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
        )
    ).parsed
