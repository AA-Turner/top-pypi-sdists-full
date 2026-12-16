from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.draft_social_post_body import DraftSocialPostBody
from ...models.draft_social_post_response_200 import DraftSocialPostResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    *,
    body: DraftSocialPostBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/drafts",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> DraftSocialPostResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = DraftSocialPostResponse200.from_dict(response.json())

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
) -> Response[DraftSocialPostResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DraftSocialPostBody,
) -> Response[DraftSocialPostResponse200 | Error]:
    """Have the AI writer draft a post for each connected channel, from a title and a link.

     The composer's AI post writer as an API operation (MOBILEAPP r3). Writes nothing: the answer is copy
    to put in `createSocialPost`. One variant per connection (all of the organisation's, or
    `connection_ids`), each fitted to that channel's character limit. Spends the organisation's AI
    credits and only for an account in good standing; when it cannot write for a channel (credits used
    up, not in good standing, the model unavailable) that variant carries the plain announcement,
    `written: false` and the reason in `fallback_reason`, so it never fails for those. Gated on
    `syndication.manage`.

    Args:
        body (DraftSocialPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DraftSocialPostResponse200 | Error]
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
    body: DraftSocialPostBody,
) -> DraftSocialPostResponse200 | Error | None:
    """Have the AI writer draft a post for each connected channel, from a title and a link.

     The composer's AI post writer as an API operation (MOBILEAPP r3). Writes nothing: the answer is copy
    to put in `createSocialPost`. One variant per connection (all of the organisation's, or
    `connection_ids`), each fitted to that channel's character limit. Spends the organisation's AI
    credits and only for an account in good standing; when it cannot write for a channel (credits used
    up, not in good standing, the model unavailable) that variant carries the plain announcement,
    `written: false` and the reason in `fallback_reason`, so it never fails for those. Gated on
    `syndication.manage`.

    Args:
        body (DraftSocialPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DraftSocialPostResponse200 | Error
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: DraftSocialPostBody,
) -> Response[DraftSocialPostResponse200 | Error]:
    """Have the AI writer draft a post for each connected channel, from a title and a link.

     The composer's AI post writer as an API operation (MOBILEAPP r3). Writes nothing: the answer is copy
    to put in `createSocialPost`. One variant per connection (all of the organisation's, or
    `connection_ids`), each fitted to that channel's character limit. Spends the organisation's AI
    credits and only for an account in good standing; when it cannot write for a channel (credits used
    up, not in good standing, the model unavailable) that variant carries the plain announcement,
    `written: false` and the reason in `fallback_reason`, so it never fails for those. Gated on
    `syndication.manage`.

    Args:
        body (DraftSocialPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[DraftSocialPostResponse200 | Error]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: DraftSocialPostBody,
) -> DraftSocialPostResponse200 | Error | None:
    """Have the AI writer draft a post for each connected channel, from a title and a link.

     The composer's AI post writer as an API operation (MOBILEAPP r3). Writes nothing: the answer is copy
    to put in `createSocialPost`. One variant per connection (all of the organisation's, or
    `connection_ids`), each fitted to that channel's character limit. Spends the organisation's AI
    credits and only for an account in good standing; when it cannot write for a channel (credits used
    up, not in good standing, the model unavailable) that variant carries the plain announcement,
    `written: false` and the reason in `fallback_reason`, so it never fails for those. Gated on
    `syndication.manage`.

    Args:
        body (DraftSocialPostBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        DraftSocialPostResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
