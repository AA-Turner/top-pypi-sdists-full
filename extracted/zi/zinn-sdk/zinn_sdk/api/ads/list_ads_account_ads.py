from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_account_ads import AdsAccountAds
from ...models.error import Error
from ...models.list_ads_account_ads_status import ListAdsAccountAdsStatus
from ...types import UNSET, Response, Unset


def _get_kwargs(
    connection_id: UUID,
    *,
    status: ListAdsAccountAdsStatus | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_status: str | Unset = UNSET
    if not isinstance(status, Unset):
        json_status = status.value

    params["status"] = json_status

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/ads/connections/{connection_id}/ads".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsAccountAds | Error | None:
    if response.status_code == 200:
        response_200 = AdsAccountAds.from_dict(response.json())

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
) -> Response[AdsAccountAds | Error]:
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
    status: ListAdsAccountAdsStatus | Unset = UNSET,
) -> Response[AdsAccountAds | Error]:
    """The account's campaigns, ad groups and ads, read from Google now (ADMGMT1).

     Gated on `ads.view`. Everything not removed, every page (three Google Ads reads, counted on the
    connection's op meter). `?status=paused` lists only the paused ads — the preview of "Delete all
    paused ads". A Microsoft Advertising account is refused with `422 msAdManageNotOffered` (words that
    name Microsoft); a disconnected one `422 disconnected`; a connection whose access ended `422
    needsReconnect`.

    Args:
        connection_id (UUID):
        status (ListAdsAccountAdsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountAds | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        status=status,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    status: ListAdsAccountAdsStatus | Unset = UNSET,
) -> AdsAccountAds | Error | None:
    """The account's campaigns, ad groups and ads, read from Google now (ADMGMT1).

     Gated on `ads.view`. Everything not removed, every page (three Google Ads reads, counted on the
    connection's op meter). `?status=paused` lists only the paused ads — the preview of "Delete all
    paused ads". A Microsoft Advertising account is refused with `422 msAdManageNotOffered` (words that
    name Microsoft); a disconnected one `422 disconnected`; a connection whose access ended `422
    needsReconnect`.

    Args:
        connection_id (UUID):
        status (ListAdsAccountAdsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountAds | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        status=status,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    status: ListAdsAccountAdsStatus | Unset = UNSET,
) -> Response[AdsAccountAds | Error]:
    """The account's campaigns, ad groups and ads, read from Google now (ADMGMT1).

     Gated on `ads.view`. Everything not removed, every page (three Google Ads reads, counted on the
    connection's op meter). `?status=paused` lists only the paused ads — the preview of "Delete all
    paused ads". A Microsoft Advertising account is refused with `422 msAdManageNotOffered` (words that
    name Microsoft); a disconnected one `422 disconnected`; a connection whose access ended `422
    needsReconnect`.

    Args:
        connection_id (UUID):
        status (ListAdsAccountAdsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsAccountAds | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        status=status,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    status: ListAdsAccountAdsStatus | Unset = UNSET,
) -> AdsAccountAds | Error | None:
    """The account's campaigns, ad groups and ads, read from Google now (ADMGMT1).

     Gated on `ads.view`. Everything not removed, every page (three Google Ads reads, counted on the
    connection's op meter). `?status=paused` lists only the paused ads — the preview of "Delete all
    paused ads". A Microsoft Advertising account is refused with `422 msAdManageNotOffered` (words that
    name Microsoft); a disconnected one `422 disconnected`; a connection whose access ended `422
    needsReconnect`.

    Args:
        connection_id (UUID):
        status (ListAdsAccountAdsStatus | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsAccountAds | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            status=status,
        )
    ).parsed
