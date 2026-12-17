from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_saved_reply import SocialSavedReply
from ...models.social_saved_reply_patch import SocialSavedReplyPatch
from ...types import Response


def _get_kwargs(
    reply_id: UUID,
    *,
    body: SocialSavedReplyPatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/social/inbox/saved-replies/{reply_id}".format(
            reply_id=quote(str(reply_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialSavedReply | None:
    if response.status_code == 200:
        response_200 = SocialSavedReply.from_dict(response.json())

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
) -> Response[Error | SocialSavedReply]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialSavedReplyPatch,
) -> Response[Error | SocialSavedReply]:
    """Rename or rewrite one saved reply.

    Args:
        reply_id (UUID):
        body (SocialSavedReplyPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialSavedReply]
    """

    kwargs = _get_kwargs(
        reply_id=reply_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialSavedReplyPatch,
) -> Error | SocialSavedReply | None:
    """Rename or rewrite one saved reply.

    Args:
        reply_id (UUID):
        body (SocialSavedReplyPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialSavedReply
    """

    return sync_detailed(
        reply_id=reply_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialSavedReplyPatch,
) -> Response[Error | SocialSavedReply]:
    """Rename or rewrite one saved reply.

    Args:
        reply_id (UUID):
        body (SocialSavedReplyPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialSavedReply]
    """

    kwargs = _get_kwargs(
        reply_id=reply_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    reply_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SocialSavedReplyPatch,
) -> Error | SocialSavedReply | None:
    """Rename or rewrite one saved reply.

    Args:
        reply_id (UUID):
        body (SocialSavedReplyPatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialSavedReply
    """

    return (
        await asyncio_detailed(
            reply_id=reply_id,
            client=client,
            body=body,
        )
    ).parsed
