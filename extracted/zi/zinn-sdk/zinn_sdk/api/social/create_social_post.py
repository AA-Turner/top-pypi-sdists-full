from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_post import SocialPost
from ...models.social_post_create import SocialPostCreate
from ...types import Response


def _get_kwargs(
    *,
    body: SocialPostCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/posts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialPost | None:
    if response.status_code == 201:
        response_201 = SocialPost.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SocialPost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialPostCreate,
) -> Response[Error | SocialPost]:
    """Write one post with a variant per connected channel, then draft, schedule, queue or send it.

     `mode=schedule` takes each variant's `scheduled_at`; `mode=queue` drops each variant into its
    channel's next free weekly slot; `mode=now` makes it due at once; `mode=draft` keeps it unscheduled.
    The channel's character limit is enforced here. The link is optional, except on Pinterest, Reddit
    and Dev.to. Gated on `syndication.manage`.

    Args:
        body (SocialPostCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialPost]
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
    body: SocialPostCreate,
) -> Error | SocialPost | None:
    """Write one post with a variant per connected channel, then draft, schedule, queue or send it.

     `mode=schedule` takes each variant's `scheduled_at`; `mode=queue` drops each variant into its
    channel's next free weekly slot; `mode=now` makes it due at once; `mode=draft` keeps it unscheduled.
    The channel's character limit is enforced here. The link is optional, except on Pinterest, Reddit
    and Dev.to. Gated on `syndication.manage`.

    Args:
        body (SocialPostCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialPost
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialPostCreate,
) -> Response[Error | SocialPost]:
    """Write one post with a variant per connected channel, then draft, schedule, queue or send it.

     `mode=schedule` takes each variant's `scheduled_at`; `mode=queue` drops each variant into its
    channel's next free weekly slot; `mode=now` makes it due at once; `mode=draft` keeps it unscheduled.
    The channel's character limit is enforced here. The link is optional, except on Pinterest, Reddit
    and Dev.to. Gated on `syndication.manage`.

    Args:
        body (SocialPostCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialPost]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialPostCreate,
) -> Error | SocialPost | None:
    """Write one post with a variant per connected channel, then draft, schedule, queue or send it.

     `mode=schedule` takes each variant's `scheduled_at`; `mode=queue` drops each variant into its
    channel's next free weekly slot; `mode=now` makes it due at once; `mode=draft` keeps it unscheduled.
    The channel's character limit is enforced here. The link is optional, except on Pinterest, Reddit
    and Dev.to. Gated on `syndication.manage`.

    Args:
        body (SocialPostCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialPost
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
