from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_advocacy_post import SocialAdvocacyPost
from ...models.social_advocacy_post_in import SocialAdvocacyPostIn
from ...types import Response


def _get_kwargs(
    *,
    body: SocialAdvocacyPostIn,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/advocacy/posts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialAdvocacyPost | None:
    if response.status_code == 201:
        response_201 = SocialAdvocacyPost.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialAdvocacyPost]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialAdvocacyPostIn,
) -> Response[Error | SocialAdvocacyPost]:
    """Approve a post for staff to share (Pro and Agency, 200 per workspace). Publishes nothing and spends
    no credits.

    Args:
        body (SocialAdvocacyPostIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAdvocacyPost]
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
    body: SocialAdvocacyPostIn,
) -> Error | SocialAdvocacyPost | None:
    """Approve a post for staff to share (Pro and Agency, 200 per workspace). Publishes nothing and spends
    no credits.

    Args:
        body (SocialAdvocacyPostIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAdvocacyPost
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialAdvocacyPostIn,
) -> Response[Error | SocialAdvocacyPost]:
    """Approve a post for staff to share (Pro and Agency, 200 per workspace). Publishes nothing and spends
    no credits.

    Args:
        body (SocialAdvocacyPostIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialAdvocacyPost]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialAdvocacyPostIn,
) -> Error | SocialAdvocacyPost | None:
    """Approve a post for staff to share (Pro and Agency, 200 per workspace). Publishes nothing and spends
    no credits.

    Args:
        body (SocialAdvocacyPostIn):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialAdvocacyPost
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
