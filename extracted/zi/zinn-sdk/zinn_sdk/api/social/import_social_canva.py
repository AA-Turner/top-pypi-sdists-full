from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_canva_import_request import SocialCanvaImportRequest
from ...models.social_media_asset import SocialMediaAsset
from ...types import Response


def _get_kwargs(
    *,
    body: SocialCanvaImportRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/canva/import",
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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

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
    *,
    client: AuthenticatedClient | Client,
    body: SocialCanvaImportRequest,
) -> Response[Error | SocialMediaAsset]:
    """Render one Canva design to PNG and add it to the organisation's media library.

     The export is requested from Canva by `design_id` and only Canva's export host is
    downloaded; the caller never supplies a URL. Images over 10 MB are refused (`TOOLARGE`).
    The new item carries `attribution` `{source: canva, design_id, title}`. Audit-logged.
    Needs `syndication:manage`.

    Args:
        body (SocialCanvaImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMediaAsset]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SocialCanvaImportRequest,
) -> Error | SocialMediaAsset | None:
    """Render one Canva design to PNG and add it to the organisation's media library.

     The export is requested from Canva by `design_id` and only Canva's export host is
    downloaded; the caller never supplies a URL. Images over 10 MB are refused (`TOOLARGE`).
    The new item carries `attribution` `{source: canva, design_id, title}`. Audit-logged.
    Needs `syndication:manage`.

    Args:
        body (SocialCanvaImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMediaAsset
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialCanvaImportRequest,
) -> Response[Error | SocialMediaAsset]:
    """Render one Canva design to PNG and add it to the organisation's media library.

     The export is requested from Canva by `design_id` and only Canva's export host is
    downloaded; the caller never supplies a URL. Images over 10 MB are refused (`TOOLARGE`).
    The new item carries `attribution` `{source: canva, design_id, title}`. Audit-logged.
    Needs `syndication:manage`.

    Args:
        body (SocialCanvaImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMediaAsset]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialCanvaImportRequest,
) -> Error | SocialMediaAsset | None:
    """Render one Canva design to PNG and add it to the organisation's media library.

     The export is requested from Canva by `design_id` and only Canva's export host is
    downloaded; the caller never supplies a URL. Images over 10 MB are refused (`TOOLARGE`).
    The new item carries `attribution` `{source: canva, design_id, title}`. Audit-logged.
    Needs `syndication:manage`.

    Args:
        body (SocialCanvaImportRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMediaAsset
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
