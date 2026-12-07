from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.render_site_mode_preview_response_200 import RenderSiteModePreviewResponse200
from ...models.site_mode_preview_request import SiteModePreviewRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SiteModePreviewRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/site-mode/preview",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RenderSiteModePreviewResponse200 | None:
    if response.status_code == 200:
        response_200 = RenderSiteModePreviewResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | RenderSiteModePreviewResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModePreviewRequest,
) -> Response[Error | RenderSiteModePreviewResponse200]:
    """Render the coming-soon / maintenance page for the form's current values.

     COMINGSOON r1: the page exactly as a visitor would get it (design, words, logo, colour, countdown)
    before anything is saved. Nothing is stored. A refused value is the same `422` as saving it.
    `sites.view`.

    Args:
        body (SiteModePreviewRequest): The site-mode form's current values, rendered without
            saving (`renderSiteModePreview`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenderSiteModePreviewResponse200]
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
    body: SiteModePreviewRequest,
) -> Error | RenderSiteModePreviewResponse200 | None:
    """Render the coming-soon / maintenance page for the form's current values.

     COMINGSOON r1: the page exactly as a visitor would get it (design, words, logo, colour, countdown)
    before anything is saved. Nothing is stored. A refused value is the same `422` as saving it.
    `sites.view`.

    Args:
        body (SiteModePreviewRequest): The site-mode form's current values, rendered without
            saving (`renderSiteModePreview`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenderSiteModePreviewResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModePreviewRequest,
) -> Response[Error | RenderSiteModePreviewResponse200]:
    """Render the coming-soon / maintenance page for the form's current values.

     COMINGSOON r1: the page exactly as a visitor would get it (design, words, logo, colour, countdown)
    before anything is saved. Nothing is stored. A refused value is the same `422` as saving it.
    `sites.view`.

    Args:
        body (SiteModePreviewRequest): The site-mode form's current values, rendered without
            saving (`renderSiteModePreview`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RenderSiteModePreviewResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SiteModePreviewRequest,
) -> Error | RenderSiteModePreviewResponse200 | None:
    """Render the coming-soon / maintenance page for the form's current values.

     COMINGSOON r1: the page exactly as a visitor would get it (design, words, logo, colour, countdown)
    before anything is saved. Nothing is stored. A refused value is the same `422` as saving it.
    `sites.view`.

    Args:
        body (SiteModePreviewRequest): The site-mode form's current values, rendered without
            saving (`renderSiteModePreview`).

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RenderSiteModePreviewResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
