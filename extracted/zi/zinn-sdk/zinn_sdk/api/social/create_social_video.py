from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_social_video_body import CreateSocialVideoBody
from ...models.error import Error
from ...models.social_video import SocialVideo
from ...types import Response


def _get_kwargs(
    *,
    body: CreateSocialVideoBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/videos",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialVideo | None:
    if response.status_code == 202:
        response_202 = SocialVideo.from_dict(response.json())

        return response_202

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SocialVideo]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialVideoBody,
) -> Response[Error | SocialVideo]:
    """Turn a post's text or a public page into a short AI video (tall, square or wide).

     Audit action `social.video.create`. Queues one generation and answers `202` at once: the AI writes a
    3-5 scene script in `locale` from `text` (or from the page at `url`, read safely), a 1080x1920 H.264
    clip is rendered on our own servers and saved to the media library, and the credits are taken only
    once the clip exists (a failed generation costs nothing). Poll `GET /v1/social/videos`. `422`
    `PLAN_LIMIT` (`refusal.social.videoNeedsCreator`) on a plan without AI video; `422` `NO_SOURCE` with
    neither `text` nor `url`, `BAD_URL` for a non-public or non-http(s) URL, `BUSY` while three clips
    are already being made. Nothing is ever published: the clip is attached to a post like any other
    media.

    Args:
        body (CreateSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideo]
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
    body: CreateSocialVideoBody,
) -> Error | SocialVideo | None:
    """Turn a post's text or a public page into a short AI video (tall, square or wide).

     Audit action `social.video.create`. Queues one generation and answers `202` at once: the AI writes a
    3-5 scene script in `locale` from `text` (or from the page at `url`, read safely), a 1080x1920 H.264
    clip is rendered on our own servers and saved to the media library, and the credits are taken only
    once the clip exists (a failed generation costs nothing). Poll `GET /v1/social/videos`. `422`
    `PLAN_LIMIT` (`refusal.social.videoNeedsCreator`) on a plan without AI video; `422` `NO_SOURCE` with
    neither `text` nor `url`, `BAD_URL` for a non-public or non-http(s) URL, `BUSY` while three clips
    are already being made. Nothing is ever published: the clip is attached to a post like any other
    media.

    Args:
        body (CreateSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideo
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialVideoBody,
) -> Response[Error | SocialVideo]:
    """Turn a post's text or a public page into a short AI video (tall, square or wide).

     Audit action `social.video.create`. Queues one generation and answers `202` at once: the AI writes a
    3-5 scene script in `locale` from `text` (or from the page at `url`, read safely), a 1080x1920 H.264
    clip is rendered on our own servers and saved to the media library, and the credits are taken only
    once the clip exists (a failed generation costs nothing). Poll `GET /v1/social/videos`. `422`
    `PLAN_LIMIT` (`refusal.social.videoNeedsCreator`) on a plan without AI video; `422` `NO_SOURCE` with
    neither `text` nor `url`, `BAD_URL` for a non-public or non-http(s) URL, `BUSY` while three clips
    are already being made. Nothing is ever published: the clip is attached to a post like any other
    media.

    Args:
        body (CreateSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideo]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialVideoBody,
) -> Error | SocialVideo | None:
    """Turn a post's text or a public page into a short AI video (tall, square or wide).

     Audit action `social.video.create`. Queues one generation and answers `202` at once: the AI writes a
    3-5 scene script in `locale` from `text` (or from the page at `url`, read safely), a 1080x1920 H.264
    clip is rendered on our own servers and saved to the media library, and the credits are taken only
    once the clip exists (a failed generation costs nothing). Poll `GET /v1/social/videos`. `422`
    `PLAN_LIMIT` (`refusal.social.videoNeedsCreator`) on a plan without AI video; `422` `NO_SOURCE` with
    neither `text` nor `url`, `BAD_URL` for a non-public or non-http(s) URL, `BUSY` while three clips
    are already being made. Nothing is ever published: the clip is attached to a post like any other
    media.

    Args:
        body (CreateSocialVideoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideo
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
