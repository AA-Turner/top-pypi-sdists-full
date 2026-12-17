from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_videos import SocialVideos
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/videos",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialVideos | None:
    if response.status_code == 200:
        response_200 = SocialVideos.from_dict(response.json())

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
) -> Response[Error | SocialVideos]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialVideos]:
    """The workspace's AI videos, the credits one costs, and whether the plan includes them.

     Lists the newest 50 AI video projects of the organisation (`queued`, `rendering`, `done`, `failed`),
    each with its finished clip's URL once `done`. `credits_quote` is what ONE generation costs from the
    workspace's AI credits (0 when it runs on the customer's own AI key) and is shown before Generate.
    `allowed` is false on a plan without AI video (Creator, Pro and Agency include it); clips already
    made stay in the media library.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideos]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialVideos | None:
    """The workspace's AI videos, the credits one costs, and whether the plan includes them.

     Lists the newest 50 AI video projects of the organisation (`queued`, `rendering`, `done`, `failed`),
    each with its finished clip's URL once `done`. `credits_quote` is what ONE generation costs from the
    workspace's AI credits (0 when it runs on the customer's own AI key) and is shown before Generate.
    `allowed` is false on a plan without AI video (Creator, Pro and Agency include it); clips already
    made stay in the media library.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideos
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialVideos]:
    """The workspace's AI videos, the credits one costs, and whether the plan includes them.

     Lists the newest 50 AI video projects of the organisation (`queued`, `rendering`, `done`, `failed`),
    each with its finished clip's URL once `done`. `credits_quote` is what ONE generation costs from the
    workspace's AI credits (0 when it runs on the customer's own AI key) and is shown before Generate.
    `allowed` is false on a plan without AI video (Creator, Pro and Agency include it); clips already
    made stay in the media library.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialVideos]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialVideos | None:
    """The workspace's AI videos, the credits one costs, and whether the plan includes them.

     Lists the newest 50 AI video projects of the organisation (`queued`, `rendering`, `done`, `failed`),
    each with its finished clip's URL once `done`. `credits_quote` is what ONE generation costs from the
    workspace's AI credits (0 when it runs on the customer's own AI key) and is shown before Generate.
    `allowed` is false on a plan without AI video (Creator, Pro and Agency include it); clips already
    made stay in the media library.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialVideos
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
