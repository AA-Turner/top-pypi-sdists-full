from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_video_response import AdsVideoResponse
from ...models.error import Error
from ...models.put_ads_video_body import PutAdsVideoBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: PutAdsVideoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/ads/connections/{connection_id}/video".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsVideoResponse | Error | None:
    if response.status_code == 200:
        response_200 = AdsVideoResponse.from_dict(response.json())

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
) -> Response[AdsVideoResponse | Error]:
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
    body: PutAdsVideoBody,
) -> Response[AdsVideoResponse | Error]:
    """Save (or clear) the customer's own YouTube channel on a Google connection (za-201).

     Gated on `ads.manage`; audit action `ads.youtube_channel_set` / `ads.youtube_channel_cleared`.
    `youtube_channel_id` is the channel ID from YouTube Studio (`UC` + 22 characters); `""` clears it.
    Nothing changes at Google: the next daily audit suggests linking each video of this channel the ads
    use (Google Ads DataLinkService), each one a person's approval with an Undo, and the channel owner
    then approves the link in YouTube Studio. A saved channel also unlocks the `reach` objective on
    Video and Demand Gen campaigns. `422 youtubeChannelInvalid` for any other value; `422
    platformNotSupported` on a connection that is not Google.

    Args:
        connection_id (UUID):
        body (PutAdsVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsVideoResponse | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutAdsVideoBody,
) -> AdsVideoResponse | Error | None:
    """Save (or clear) the customer's own YouTube channel on a Google connection (za-201).

     Gated on `ads.manage`; audit action `ads.youtube_channel_set` / `ads.youtube_channel_cleared`.
    `youtube_channel_id` is the channel ID from YouTube Studio (`UC` + 22 characters); `""` clears it.
    Nothing changes at Google: the next daily audit suggests linking each video of this channel the ads
    use (Google Ads DataLinkService), each one a person's approval with an Undo, and the channel owner
    then approves the link in YouTube Studio. A saved channel also unlocks the `reach` objective on
    Video and Demand Gen campaigns. `422 youtubeChannelInvalid` for any other value; `422
    platformNotSupported` on a connection that is not Google.

    Args:
        connection_id (UUID):
        body (PutAdsVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsVideoResponse | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutAdsVideoBody,
) -> Response[AdsVideoResponse | Error]:
    """Save (or clear) the customer's own YouTube channel on a Google connection (za-201).

     Gated on `ads.manage`; audit action `ads.youtube_channel_set` / `ads.youtube_channel_cleared`.
    `youtube_channel_id` is the channel ID from YouTube Studio (`UC` + 22 characters); `""` clears it.
    Nothing changes at Google: the next daily audit suggests linking each video of this channel the ads
    use (Google Ads DataLinkService), each one a person's approval with an Undo, and the channel owner
    then approves the link in YouTube Studio. A saved channel also unlocks the `reach` objective on
    Video and Demand Gen campaigns. `422 youtubeChannelInvalid` for any other value; `422
    platformNotSupported` on a connection that is not Google.

    Args:
        connection_id (UUID):
        body (PutAdsVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsVideoResponse | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PutAdsVideoBody,
) -> AdsVideoResponse | Error | None:
    """Save (or clear) the customer's own YouTube channel on a Google connection (za-201).

     Gated on `ads.manage`; audit action `ads.youtube_channel_set` / `ads.youtube_channel_cleared`.
    `youtube_channel_id` is the channel ID from YouTube Studio (`UC` + 22 characters); `""` clears it.
    Nothing changes at Google: the next daily audit suggests linking each video of this channel the ads
    use (Google Ads DataLinkService), each one a person's approval with an Undo, and the channel owner
    then approves the link in YouTube Studio. A saved channel also unlocks the `reach` objective on
    Video and Demand Gen campaigns. `422 youtubeChannelInvalid` for any other value; `422
    platformNotSupported` on a connection that is not Google.

    Args:
        connection_id (UUID):
        body (PutAdsVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsVideoResponse | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
