from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.post_placement import PostPlacement
from ...models.post_placement_create import PostPlacementCreate
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: PostPlacementCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/content/posts/{post_id}/placements".format(
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PostPlacement | None:
    if response.status_code == 201:
        response_201 = PostPlacement.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PostPlacement]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PostPlacementCreate,
) -> Response[Error | PostPlacement]:
    """Schedule this post onto one of your sites.

     Publishes the post to that site, in that WordPress category, at that time — V1's `PostTask`. The
    category is a **name**, not a term id, because a term id is per-site and one post goes to many
    sites. Refused with 409 if the post is already scheduled or live on that site: publishing the same
    content twice to one site is a duplicate-content footprint on the line whose premise is not leaving
    one. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (PostPlacementCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacement]
    """

    kwargs = _get_kwargs(
        post_id=post_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PostPlacementCreate,
) -> Error | PostPlacement | None:
    """Schedule this post onto one of your sites.

     Publishes the post to that site, in that WordPress category, at that time — V1's `PostTask`. The
    category is a **name**, not a term id, because a term id is per-site and one post goes to many
    sites. Refused with 409 if the post is already scheduled or live on that site: publishing the same
    content twice to one site is a duplicate-content footprint on the line whose premise is not leaving
    one. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (PostPlacementCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacement
    """

    return sync_detailed(
        post_id=post_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PostPlacementCreate,
) -> Response[Error | PostPlacement]:
    """Schedule this post onto one of your sites.

     Publishes the post to that site, in that WordPress category, at that time — V1's `PostTask`. The
    category is a **name**, not a term id, because a term id is per-site and one post goes to many
    sites. Refused with 409 if the post is already scheduled or live on that site: publishing the same
    content twice to one site is a duplicate-content footprint on the line whose premise is not leaving
    one. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (PostPlacementCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacement]
    """

    kwargs = _get_kwargs(
        post_id=post_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PostPlacementCreate,
) -> Error | PostPlacement | None:
    """Schedule this post onto one of your sites.

     Publishes the post to that site, in that WordPress category, at that time — V1's `PostTask`. The
    category is a **name**, not a term id, because a term id is per-site and one post goes to many
    sites. Refused with 409 if the post is already scheduled or live on that site: publishing the same
    content twice to one site is a duplicate-content footprint on the line whose premise is not leaving
    one. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (PostPlacementCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacement
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
