from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_public_social_approval_body import DecidePublicSocialApprovalBody
from ...models.error import Error
from ...models.social_approval_post import SocialApprovalPost
from ...types import Response


def _get_kwargs(
    token: str,
    post_id: UUID,
    *,
    body: DecidePublicSocialApprovalBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/public/social-approvals/{token}/posts/{post_id}".format(
            token=quote(str(token), safe=""),
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialApprovalPost | None:
    if response.status_code == 200:
        response_200 = SocialApprovalPost.from_dict(response.json())

        return response_200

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
) -> Response[Error | SocialApprovalPost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecidePublicSocialApprovalBody,
) -> Response[Error | SocialApprovalPost]:
    """The client approves, rejects (with a reason) or comments on a waiting post.

    Args:
        token (str):
        post_id (UUID):
        body (DecidePublicSocialApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalPost]
    """

    kwargs = _get_kwargs(
        token=token,
        post_id=post_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecidePublicSocialApprovalBody,
) -> Error | SocialApprovalPost | None:
    """The client approves, rejects (with a reason) or comments on a waiting post.

    Args:
        token (str):
        post_id (UUID):
        body (DecidePublicSocialApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalPost
    """

    return sync_detailed(
        token=token,
        post_id=post_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecidePublicSocialApprovalBody,
) -> Response[Error | SocialApprovalPost]:
    """The client approves, rejects (with a reason) or comments on a waiting post.

    Args:
        token (str):
        post_id (UUID):
        body (DecidePublicSocialApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalPost]
    """

    kwargs = _get_kwargs(
        token=token,
        post_id=post_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    post_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DecidePublicSocialApprovalBody,
) -> Error | SocialApprovalPost | None:
    """The client approves, rejects (with a reason) or comments on a waiting post.

    Args:
        token (str):
        post_id (UUID):
        body (DecidePublicSocialApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalPost
    """

    return (
        await asyncio_detailed(
            token=token,
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
