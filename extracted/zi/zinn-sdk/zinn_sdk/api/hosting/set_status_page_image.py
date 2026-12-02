from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_status_page_image_body import SetStatusPageImageBody
from ...models.set_status_page_image_kind import SetStatusPageImageKind
from ...models.status_page import StatusPage
from ...types import Response


def _get_kwargs(
    page_id: UUID,
    kind: SetStatusPageImageKind,
    *,
    body: SetStatusPageImageBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/uptime/status-pages/{page_id}/{kind}".format(
            page_id=quote(str(page_id), safe=""),
            kind=quote(str(kind), safe=""),
        ),
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusPage | None:
    if response.status_code == 200:
        response_200 = StatusPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | StatusPage]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    page_id: UUID,
    kind: SetStatusPageImageKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetStatusPageImageBody,
) -> Response[Error | StatusPage]:
    """Upload the page's logo or favicon (PNG, JPEG, WebP or GIF, up to 256 KB).

     Vetted and stored by us and served from the page's own address, so the page never loads an image
    from anywhere else. SVG is refused (it can carry scripts).

    Args:
        page_id (UUID):
        kind (SetStatusPageImageKind):
        body (SetStatusPageImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        kind=kind,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    page_id: UUID,
    kind: SetStatusPageImageKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetStatusPageImageBody,
) -> Error | StatusPage | None:
    """Upload the page's logo or favicon (PNG, JPEG, WebP or GIF, up to 256 KB).

     Vetted and stored by us and served from the page's own address, so the page never loads an image
    from anywhere else. SVG is refused (it can carry scripts).

    Args:
        page_id (UUID):
        kind (SetStatusPageImageKind):
        body (SetStatusPageImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return sync_detailed(
        page_id=page_id,
        kind=kind,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    page_id: UUID,
    kind: SetStatusPageImageKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetStatusPageImageBody,
) -> Response[Error | StatusPage]:
    """Upload the page's logo or favicon (PNG, JPEG, WebP or GIF, up to 256 KB).

     Vetted and stored by us and served from the page's own address, so the page never loads an image
    from anywhere else. SVG is refused (it can carry scripts).

    Args:
        page_id (UUID):
        kind (SetStatusPageImageKind):
        body (SetStatusPageImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPage]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        kind=kind,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    page_id: UUID,
    kind: SetStatusPageImageKind,
    *,
    client: AuthenticatedClient | Client,
    body: SetStatusPageImageBody,
) -> Error | StatusPage | None:
    """Upload the page's logo or favicon (PNG, JPEG, WebP or GIF, up to 256 KB).

     Vetted and stored by us and served from the page's own address, so the page never loads an image
    from anywhere else. SVG is refused (it can carry scripts).

    Args:
        page_id (UUID):
        kind (SetStatusPageImageKind):
        body (SetStatusPageImageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPage
    """

    return (
        await asyncio_detailed(
            page_id=page_id,
            kind=kind,
            client=client,
            body=body,
        )
    ).parsed
