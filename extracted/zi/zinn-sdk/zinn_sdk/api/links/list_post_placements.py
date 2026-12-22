from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.post_placement_page import PostPlacementPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    post_id: UUID,
    *,
    limit: int | Unset = 200,
    offset: int | Unset = 0,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["limit"] = limit

    params["offset"] = offset

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/content/posts/{post_id}/placements".format(
            post_id=quote(str(post_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PostPlacementPage | None:
    if response.status_code == 200:
        response_200 = PostPlacementPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | PostPlacementPage]:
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
    limit: int | Unset = 200,
    offset: int | Unset = 0,
) -> Response[Error | PostPlacementPage]:
    """Where this post is scheduled or live.

     Every placement of this post, newest first — which sites it is going to, when, and what happened.
    Gated on `links.view`. Pages with `offset` and `limit`; with no `limit` one page holds up to 200,
    and `has_more` says whether more remain.

    Args:
        post_id (UUID):
        limit (int | Unset):  Default: 200.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacementPage]
    """

    kwargs = _get_kwargs(
        post_id=post_id,
        limit=limit,
        offset=offset,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 200,
    offset: int | Unset = 0,
) -> Error | PostPlacementPage | None:
    """Where this post is scheduled or live.

     Every placement of this post, newest first — which sites it is going to, when, and what happened.
    Gated on `links.view`. Pages with `offset` and `limit`; with no `limit` one page holds up to 200,
    and `has_more` says whether more remain.

    Args:
        post_id (UUID):
        limit (int | Unset):  Default: 200.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacementPage
    """

    return sync_detailed(
        post_id=post_id,
        client=client,
        limit=limit,
        offset=offset,
    ).parsed


async def asyncio_detailed(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 200,
    offset: int | Unset = 0,
) -> Response[Error | PostPlacementPage]:
    """Where this post is scheduled or live.

     Every placement of this post, newest first — which sites it is going to, when, and what happened.
    Gated on `links.view`. Pages with `offset` and `limit`; with no `limit` one page holds up to 200,
    and `has_more` says whether more remain.

    Args:
        post_id (UUID):
        limit (int | Unset):  Default: 200.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PostPlacementPage]
    """

    kwargs = _get_kwargs(
        post_id=post_id,
        limit=limit,
        offset=offset,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    limit: int | Unset = 200,
    offset: int | Unset = 0,
) -> Error | PostPlacementPage | None:
    """Where this post is scheduled or live.

     Every placement of this post, newest first — which sites it is going to, when, and what happened.
    Gated on `links.view`. Pages with `offset` and `limit`; with no `limit` one page holds up to 200,
    and `has_more` says whether more remain.

    Args:
        post_id (UUID):
        limit (int | Unset):  Default: 200.
        offset (int | Unset):  Default: 0.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PostPlacementPage
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            limit=limit,
            offset=offset,
        )
    ).parsed
