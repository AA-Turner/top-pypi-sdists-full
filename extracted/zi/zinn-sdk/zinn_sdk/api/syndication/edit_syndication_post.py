from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.syndication_post import SyndicationPost
from ...models.syndication_post_edit import SyndicationPostEdit
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: SyndicationPostEdit,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/syndication/posts/{post_id}".format(
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SyndicationPost | None:
    if response.status_code == 200:
        response_200 = SyndicationPost.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SyndicationPost]:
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
    body: SyndicationPostEdit,
) -> Response[Error | SyndicationPost]:
    """Change a held post's copy before it goes out.

     ⛔ Refused once the post has gone out — there is nothing to edit. The channel's character limit is
    enforced here, so a customer typing 400 characters into a Bluesky box is told while they are typing.
    Gated on `syndication.manage`.

    Args:
        post_id (UUID):
        body (SyndicationPostEdit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationPost]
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
    body: SyndicationPostEdit,
) -> Error | SyndicationPost | None:
    """Change a held post's copy before it goes out.

     ⛔ Refused once the post has gone out — there is nothing to edit. The channel's character limit is
    enforced here, so a customer typing 400 characters into a Bluesky box is told while they are typing.
    Gated on `syndication.manage`.

    Args:
        post_id (UUID):
        body (SyndicationPostEdit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationPost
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
    body: SyndicationPostEdit,
) -> Response[Error | SyndicationPost]:
    """Change a held post's copy before it goes out.

     ⛔ Refused once the post has gone out — there is nothing to edit. The channel's character limit is
    enforced here, so a customer typing 400 characters into a Bluesky box is told while they are typing.
    Gated on `syndication.manage`.

    Args:
        post_id (UUID):
        body (SyndicationPostEdit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SyndicationPost]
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
    body: SyndicationPostEdit,
) -> Error | SyndicationPost | None:
    """Change a held post's copy before it goes out.

     ⛔ Refused once the post has gone out — there is nothing to edit. The channel's character limit is
    enforced here, so a customer typing 400 characters into a Bluesky box is told while they are typing.
    Gated on `syndication.manage`.

    Args:
        post_id (UUID):
        body (SyndicationPostEdit):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SyndicationPost
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
