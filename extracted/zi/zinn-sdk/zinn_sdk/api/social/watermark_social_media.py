from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_media_asset import SocialMediaAsset
from ...models.watermark_social_media_body import WatermarkSocialMediaBody
from ...types import Response


def _get_kwargs(
    asset_id: UUID,
    *,
    body: WatermarkSocialMediaBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/media/{asset_id}/watermark".format(
            asset_id=quote(str(asset_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialMediaAsset | None:
    if response.status_code == 201:
        response_201 = SocialMediaAsset.from_dict(response.json())

        return response_201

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialMediaAsset]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    asset_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WatermarkSocialMediaBody,
) -> Response[Error | SocialMediaAsset]:
    """Make a watermarked copy of a library image.

     row 31. Writes a NEW asset (the original is unchanged) with a line of text, a logo from the same
    library, or both, in a corner, the centre or tiled, at the given opacity. JPEG, PNG and WebP only
    (an animated GIF would lose its frames). No credit is spent. The copy's `attribution.watermark_of`
    names the original.

    Args:
        asset_id (UUID):
        body (WatermarkSocialMediaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMediaAsset]
    """

    kwargs = _get_kwargs(
        asset_id=asset_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    asset_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WatermarkSocialMediaBody,
) -> Error | SocialMediaAsset | None:
    """Make a watermarked copy of a library image.

     row 31. Writes a NEW asset (the original is unchanged) with a line of text, a logo from the same
    library, or both, in a corner, the centre or tiled, at the given opacity. JPEG, PNG and WebP only
    (an animated GIF would lose its frames). No credit is spent. The copy's `attribution.watermark_of`
    names the original.

    Args:
        asset_id (UUID):
        body (WatermarkSocialMediaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMediaAsset
    """

    return sync_detailed(
        asset_id=asset_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    asset_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WatermarkSocialMediaBody,
) -> Response[Error | SocialMediaAsset]:
    """Make a watermarked copy of a library image.

     row 31. Writes a NEW asset (the original is unchanged) with a line of text, a logo from the same
    library, or both, in a corner, the centre or tiled, at the given opacity. JPEG, PNG and WebP only
    (an animated GIF would lose its frames). No credit is spent. The copy's `attribution.watermark_of`
    names the original.

    Args:
        asset_id (UUID):
        body (WatermarkSocialMediaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMediaAsset]
    """

    kwargs = _get_kwargs(
        asset_id=asset_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    asset_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: WatermarkSocialMediaBody,
) -> Error | SocialMediaAsset | None:
    """Make a watermarked copy of a library image.

     row 31. Writes a NEW asset (the original is unchanged) with a line of text, a logo from the same
    library, or both, in a corner, the centre or tiled, at the given opacity. JPEG, PNG and WebP only
    (an animated GIF would lose its frames). No credit is spent. The copy's `attribution.watermark_of`
    names the original.

    Args:
        asset_id (UUID):
        body (WatermarkSocialMediaBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMediaAsset
    """

    return (
        await asyncio_detailed(
            asset_id=asset_id,
            client=client,
            body=body,
        )
    ).parsed
