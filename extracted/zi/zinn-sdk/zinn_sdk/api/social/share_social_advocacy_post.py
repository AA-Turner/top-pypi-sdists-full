from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.share_social_advocacy_post_body import ShareSocialAdvocacyPostBody
from ...models.social_advocacy_shared import SocialAdvocacyShared
from ...types import Response


def _get_kwargs(
    post_id: UUID,
    *,
    body: ShareSocialAdvocacyPostBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/advocacy/posts/{post_id}/shares".format(
            post_id=quote(str(post_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialAdvocacyShared | None:
    if response.status_code == 200:
        response_200 = SocialAdvocacyShared.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = SocialAdvocacyShared.from_dict(response.json())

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialAdvocacyShared]:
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
    body: ShareSocialAdvocacyPostBody,
) -> Response[Error | SocialAdvocacyShared]:
    """The caller shares one approved post from their own account. Counted once per post, person and
    network; returns the network's own share page with the post filled in (null for copy).

     Any member who can read the workspace may share. Zinn® Social publishes nothing: the share page
    opens on the network, signed in as the member. An API key is refused (a share is a person's). 201
    when the share was counted now, 200 when it already was.

    Args:
        post_id (UUID):
        body (ShareSocialAdvocacyPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAdvocacyShared]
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
    body: ShareSocialAdvocacyPostBody,
) -> Error | SocialAdvocacyShared | None:
    """The caller shares one approved post from their own account. Counted once per post, person and
    network; returns the network's own share page with the post filled in (null for copy).

     Any member who can read the workspace may share. Zinn® Social publishes nothing: the share page
    opens on the network, signed in as the member. An API key is refused (a share is a person's). 201
    when the share was counted now, 200 when it already was.

    Args:
        post_id (UUID):
        body (ShareSocialAdvocacyPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAdvocacyShared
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
    body: ShareSocialAdvocacyPostBody,
) -> Response[Error | SocialAdvocacyShared]:
    """The caller shares one approved post from their own account. Counted once per post, person and
    network; returns the network's own share page with the post filled in (null for copy).

     Any member who can read the workspace may share. Zinn® Social publishes nothing: the share page
    opens on the network, signed in as the member. An API key is refused (a share is a person's). 201
    when the share was counted now, 200 when it already was.

    Args:
        post_id (UUID):
        body (ShareSocialAdvocacyPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAdvocacyShared]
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
    body: ShareSocialAdvocacyPostBody,
) -> Error | SocialAdvocacyShared | None:
    """The caller shares one approved post from their own account. Counted once per post, person and
    network; returns the network's own share page with the post filled in (null for copy).

     Any member who can read the workspace may share. Zinn® Social publishes nothing: the share page
    opens on the network, signed in as the member. An API key is refused (a share is a person's). 201
    when the share was counted now, 200 when it already was.

    Args:
        post_id (UUID):
        body (ShareSocialAdvocacyPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAdvocacyShared
    """

    return (
        await asyncio_detailed(
            post_id=post_id,
            client=client,
            body=body,
        )
    ).parsed
