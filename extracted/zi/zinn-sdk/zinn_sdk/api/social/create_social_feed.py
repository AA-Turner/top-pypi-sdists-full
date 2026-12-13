from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_feed import SocialFeed
from ...models.social_feed_create import SocialFeedCreate
from ...types import Response


def _get_kwargs(
    *,
    body: SocialFeedCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/feeds",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialFeed | None:
    if response.status_code == 201:
        response_201 = SocialFeed.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SocialFeed]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedCreate,
) -> Response[Error | SocialFeed]:
    """Watch an RSS or Atom feed and turn each NEW item into a post on the chosen channels.

     The first good read records every item already in the feed as seen and posts nothing, so
    adding a feed never floods the channels with its back catalogue. Each later new item becomes
    a draft (`mode=draft`, the default), a queued post at the next queue slot (`queue`) or a post
    sent at once (`now`); when a queued or immediate post cannot be composed it falls back to a
    draft. The feed is read about every few minutes with a conditional GET.

    Args:
        body (SocialFeedCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialFeed]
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
    body: SocialFeedCreate,
) -> Error | SocialFeed | None:
    """Watch an RSS or Atom feed and turn each NEW item into a post on the chosen channels.

     The first good read records every item already in the feed as seen and posts nothing, so
    adding a feed never floods the channels with its back catalogue. Each later new item becomes
    a draft (`mode=draft`, the default), a queued post at the next queue slot (`queue`) or a post
    sent at once (`now`); when a queued or immediate post cannot be composed it falls back to a
    draft. The feed is read about every few minutes with a conditional GET.

    Args:
        body (SocialFeedCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialFeed
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedCreate,
) -> Response[Error | SocialFeed]:
    """Watch an RSS or Atom feed and turn each NEW item into a post on the chosen channels.

     The first good read records every item already in the feed as seen and posts nothing, so
    adding a feed never floods the channels with its back catalogue. Each later new item becomes
    a draft (`mode=draft`, the default), a queued post at the next queue slot (`queue`) or a post
    sent at once (`now`); when a queued or immediate post cannot be composed it falls back to a
    draft. The feed is read about every few minutes with a conditional GET.

    Args:
        body (SocialFeedCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialFeed]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedCreate,
) -> Error | SocialFeed | None:
    """Watch an RSS or Atom feed and turn each NEW item into a post on the chosen channels.

     The first good read records every item already in the feed as seen and posts nothing, so
    adding a feed never floods the channels with its back catalogue. Each later new item becomes
    a draft (`mode=draft`, the default), a queued post at the next queue slot (`queue`) or a post
    sent at once (`now`); when a queued or immediate post cannot be composed it falls back to a
    draft. The feed is read about every few minutes with a conditional GET.

    Args:
        body (SocialFeedCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialFeed
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
