from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.generate_post_images import GeneratePostImages
from ...models.generated_image_result import GeneratedImageResult
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: GeneratePostImages,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ai/images/posts/{post_id}".format(
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GeneratedImageResult | None:
    if response.status_code == 201:
        response_201 = GeneratedImageResult.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GeneratedImageResult]:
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
    body: GeneratePostImages,
) -> Response[Error | GeneratedImageResult]:
    """Generate a featured image and in-post images for a content post.

     Generates the images **and writes the `<img>` placeholders into the post body**, in one transaction.
    ⛔ Those are deliberately not two endpoints: one that generated images and left the body alone would
    produce rows in a table, nothing on a page, and a dashboard reporting success.

    Alt text is generated and stored in the source language and **localised to the destination site's
    language when the post is published** (§2.19) — one post goes to many sites, so the language is a
    property of the site, not of the draft.

    The response carries `unmet`: anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped. Requires `links.edit`.

    Args:
        post_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (GeneratePostImages): The image policy for one generation run — the same shape a
            recipe carries.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GeneratedImageResult]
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
    body: GeneratePostImages,
) -> Error | GeneratedImageResult | None:
    """Generate a featured image and in-post images for a content post.

     Generates the images **and writes the `<img>` placeholders into the post body**, in one transaction.
    ⛔ Those are deliberately not two endpoints: one that generated images and left the body alone would
    produce rows in a table, nothing on a page, and a dashboard reporting success.

    Alt text is generated and stored in the source language and **localised to the destination site's
    language when the post is published** (§2.19) — one post goes to many sites, so the language is a
    property of the site, not of the draft.

    The response carries `unmet`: anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped. Requires `links.edit`.

    Args:
        post_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (GeneratePostImages): The image policy for one generation run — the same shape a
            recipe carries.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GeneratedImageResult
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
    body: GeneratePostImages,
) -> Response[Error | GeneratedImageResult]:
    """Generate a featured image and in-post images for a content post.

     Generates the images **and writes the `<img>` placeholders into the post body**, in one transaction.
    ⛔ Those are deliberately not two endpoints: one that generated images and left the body alone would
    produce rows in a table, nothing on a page, and a dashboard reporting success.

    Alt text is generated and stored in the source language and **localised to the destination site's
    language when the post is published** (§2.19) — one post goes to many sites, so the language is a
    property of the site, not of the draft.

    The response carries `unmet`: anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped. Requires `links.edit`.

    Args:
        post_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (GeneratePostImages): The image policy for one generation run — the same shape a
            recipe carries.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GeneratedImageResult]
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
    body: GeneratePostImages,
) -> Error | GeneratedImageResult | None:
    """Generate a featured image and in-post images for a content post.

     Generates the images **and writes the `<img>` placeholders into the post body**, in one transaction.
    ⛔ Those are deliberately not two endpoints: one that generated images and left the body alone would
    produce rows in a table, nothing on a page, and a dashboard reporting success.

    Alt text is generated and stored in the source language and **localised to the destination site's
    language when the post is published** (§2.19) — one post goes to many sites, so the language is a
    property of the site, not of the draft.

    The response carries `unmet`: anything the chosen provider could not honour, in words for the
    customer. Nothing is silently dropped. Requires `links.edit`.

    Args:
        post_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (GeneratePostImages): The image policy for one generation run — the same shape a
            recipe carries.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GeneratedImageResult
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
