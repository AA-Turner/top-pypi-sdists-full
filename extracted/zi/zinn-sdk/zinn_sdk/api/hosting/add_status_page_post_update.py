from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.status_page_post import StatusPagePost
from ...models.status_page_post_update_input import StatusPagePostUpdateInput
from ...types import Response


def _get_kwargs(
    page_id: UUID,
    post_id: UUID,
    *,
    body: StatusPagePostUpdateInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/uptime/status-pages/{page_id}/posts/{post_id}/updates".format(
            page_id=quote(str(page_id), safe=""),
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | StatusPagePost | None:
    if response.status_code == 201:
        response_201 = StatusPagePost.from_dict(response.json())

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
) -> Response[Error | StatusPagePost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    page_id: UUID,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StatusPagePostUpdateInput,
) -> Response[Error | StatusPagePost]:
    """Add an update to a post's timeline; the post moves to the update's state.

    Args:
        page_id (UUID):
        post_id (UUID):
        body (StatusPagePostUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPagePost]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        post_id=post_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    page_id: UUID,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StatusPagePostUpdateInput,
) -> Error | StatusPagePost | None:
    """Add an update to a post's timeline; the post moves to the update's state.

    Args:
        page_id (UUID):
        post_id (UUID):
        body (StatusPagePostUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPagePost
    """

    return sync_detailed(
        page_id=page_id,
        post_id=post_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    page_id: UUID,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StatusPagePostUpdateInput,
) -> Response[Error | StatusPagePost]:
    """Add an update to a post's timeline; the post moves to the update's state.

    Args:
        page_id (UUID):
        post_id (UUID):
        body (StatusPagePostUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StatusPagePost]
    """

    kwargs = _get_kwargs(
        page_id=page_id,
        post_id=post_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    page_id: UUID,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: StatusPagePostUpdateInput,
) -> Error | StatusPagePost | None:
    """Add an update to a post's timeline; the post moves to the update's state.

    Args:
        page_id (UUID):
        post_id (UUID):
        body (StatusPagePostUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StatusPagePost
    """

    return (
        await asyncio_detailed(
            page_id=page_id,
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
