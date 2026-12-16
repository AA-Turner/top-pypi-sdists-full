from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.decide_social_post_approval_body import DecideSocialPostApprovalBody
from ...models.error import Error
from ...models.social_approval_post import SocialApprovalPost
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: DecideSocialPostApprovalBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/posts/{post_id}/approval".format(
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
) -> Response[Error | SocialApprovalPost]:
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
    body: DecideSocialPostApprovalBody,
) -> Response[Error | SocialApprovalPost]:
    """Approve, reject, comment on, or resubmit a post. Audit-logged.

     `approve` counts once per person per round; when the count reaches the policy the post's
    channels are scheduled at the times they were given. `reject` needs a `comment` (the
    reason) and sends the channels back to draft with their times kept. `resubmit` sends a
    rejected post for approval again and restarts the count. `comment` adds a note. New copy
    on an approved post sends it back for approval.

    Args:
        post_id (UUID):
        body (DecideSocialPostApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalPost]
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
    body: DecideSocialPostApprovalBody,
) -> Error | SocialApprovalPost | None:
    """Approve, reject, comment on, or resubmit a post. Audit-logged.

     `approve` counts once per person per round; when the count reaches the policy the post's
    channels are scheduled at the times they were given. `reject` needs a `comment` (the
    reason) and sends the channels back to draft with their times kept. `resubmit` sends a
    rejected post for approval again and restarts the count. `comment` adds a note. New copy
    on an approved post sends it back for approval.

    Args:
        post_id (UUID):
        body (DecideSocialPostApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalPost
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
    body: DecideSocialPostApprovalBody,
) -> Response[Error | SocialApprovalPost]:
    """Approve, reject, comment on, or resubmit a post. Audit-logged.

     `approve` counts once per person per round; when the count reaches the policy the post's
    channels are scheduled at the times they were given. `reject` needs a `comment` (the
    reason) and sends the channels back to draft with their times kept. `resubmit` sends a
    rejected post for approval again and restarts the count. `comment` adds a note. New copy
    on an approved post sends it back for approval.

    Args:
        post_id (UUID):
        body (DecideSocialPostApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialApprovalPost]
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
    body: DecideSocialPostApprovalBody,
) -> Error | SocialApprovalPost | None:
    """Approve, reject, comment on, or resubmit a post. Audit-logged.

     `approve` counts once per person per round; when the count reaches the policy the post's
    channels are scheduled at the times they were given. `reject` needs a `comment` (the
    reason) and sends the channels back to draft with their times kept. `resubmit` sends a
    rejected post for approval again and restarts the count. `comment` adds a note. New copy
    on an approved post sends it back for approval.

    Args:
        post_id (UUID):
        body (DecideSocialPostApprovalBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialApprovalPost
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
