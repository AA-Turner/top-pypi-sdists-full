from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_mention_check import SocialMentionCheck
from ...models.social_mention_check_request import SocialMentionCheckRequest
from ...types import Response


def _get_kwargs(
    *,
    body: SocialMentionCheckRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/mentions/check",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialMentionCheck | None:
    if response.status_code == 200:
        response_200 = SocialMentionCheck.from_dict(response.json())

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
) -> Response[Error | SocialMentionCheck]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialMentionCheckRequest,
) -> Response[Error | SocialMentionCheck]:
    """Check whether each @handle in a draft names a real account on each chosen network. A preview only;
    nothing is posted, stored or billed.

     Up to 20 distinct handles (`@name`, `@name.domain` for Bluesky, `@name@instance` for the
    fediverse) on up to 20 connections. Each answer is `found`, `not_found`, `unchecked`
    (the network was not asked, or did not answer in time; X is never asked because its
    user look-up is billed) or `unsupported` (the network has no account look-up). A
    connection the caller cannot see is a 404. Needs `syndication:view`.

    Args:
        body (SocialMentionCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMentionCheck]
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
    body: SocialMentionCheckRequest,
) -> Error | SocialMentionCheck | None:
    """Check whether each @handle in a draft names a real account on each chosen network. A preview only;
    nothing is posted, stored or billed.

     Up to 20 distinct handles (`@name`, `@name.domain` for Bluesky, `@name@instance` for the
    fediverse) on up to 20 connections. Each answer is `found`, `not_found`, `unchecked`
    (the network was not asked, or did not answer in time; X is never asked because its
    user look-up is billed) or `unsupported` (the network has no account look-up). A
    connection the caller cannot see is a 404. Needs `syndication:view`.

    Args:
        body (SocialMentionCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMentionCheck
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialMentionCheckRequest,
) -> Response[Error | SocialMentionCheck]:
    """Check whether each @handle in a draft names a real account on each chosen network. A preview only;
    nothing is posted, stored or billed.

     Up to 20 distinct handles (`@name`, `@name.domain` for Bluesky, `@name@instance` for the
    fediverse) on up to 20 connections. Each answer is `found`, `not_found`, `unchecked`
    (the network was not asked, or did not answer in time; X is never asked because its
    user look-up is billed) or `unsupported` (the network has no account look-up). A
    connection the caller cannot see is a 404. Needs `syndication:view`.

    Args:
        body (SocialMentionCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialMentionCheck]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialMentionCheckRequest,
) -> Error | SocialMentionCheck | None:
    """Check whether each @handle in a draft names a real account on each chosen network. A preview only;
    nothing is posted, stored or billed.

     Up to 20 distinct handles (`@name`, `@name.domain` for Bluesky, `@name@instance` for the
    fediverse) on up to 20 connections. Each answer is `found`, `not_found`, `unchecked`
    (the network was not asked, or did not answer in time; X is never asked because its
    user look-up is billed) or `unsupported` (the network has no account look-up). A
    connection the caller cannot see is a 404. Needs `syndication:view`.

    Args:
        body (SocialMentionCheckRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialMentionCheck
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
