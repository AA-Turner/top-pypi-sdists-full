from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.content_post import ContentPost
from ...models.content_post_update import ContentPostUpdate
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: ContentPostUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/content/posts/{post_id}".format(
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> ContentPost | Error | None:
    if response.status_code == 200:
        response_200 = ContentPost.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[ContentPost | Error]:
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
    body: ContentPostUpdate,
) -> Response[ContentPost | Error]:
    """Change the saved copy of a post.

     Send only the fields to change. A site where the post is still scheduled gets the new text when it
    publishes; a page that is already live keeps the text it was published with. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (ContentPostUpdate): A field that is left out keeps what is saved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentPost | Error]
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
    body: ContentPostUpdate,
) -> ContentPost | Error | None:
    """Change the saved copy of a post.

     Send only the fields to change. A site where the post is still scheduled gets the new text when it
    publishes; a page that is already live keeps the text it was published with. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (ContentPostUpdate): A field that is left out keeps what is saved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentPost | Error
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
    body: ContentPostUpdate,
) -> Response[ContentPost | Error]:
    """Change the saved copy of a post.

     Send only the fields to change. A site where the post is still scheduled gets the new text when it
    publishes; a page that is already live keeps the text it was published with. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (ContentPostUpdate): A field that is left out keeps what is saved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ContentPost | Error]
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
    body: ContentPostUpdate,
) -> ContentPost | Error | None:
    """Change the saved copy of a post.

     Send only the fields to change. A site where the post is still scheduled gets the new text when it
    publishes; a page that is already live keeps the text it was published with. Gated on `links.edit`.

    Args:
        post_id (UUID):
        body (ContentPostUpdate): A field that is left out keeps what is saved.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ContentPost | Error
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
