from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_social_inbound_hook_body import CreateSocialInboundHookBody
from ...models.error import Error
from ...models.social_inbound_hook_created import SocialInboundHookCreated
from ...types import Response


def _get_kwargs(
    *,
    body: CreateSocialInboundHookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/inbound-hooks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialInboundHookCreated | None:
    if response.status_code == 201:
        response_201 = SocialInboundHookCreated.from_dict(response.json())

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
) -> Response[Error | SocialInboundHookCreated]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialInboundHookBody,
) -> Response[Error | SocialInboundHookCreated]:
    """Make a create-a-post URL for any system (a CMS, Zapier, WordPress) that posts to chosen channels.

     Audit action `social.inbound_hook.create`. The answer carries `token` and `url` ONCE; only a hint is
    stored, so a lost URL is replaced by deleting the hook and making a new one. `mode` decides what a
    call makes: `draft` (a draft to review), `queue` (into the posting queue) or `now` (published at
    once). `connection_ids` must all be channels connected in this workspace. At most 20 hooks per
    workspace. `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) on a plan without webhooks.

    Args:
        body (CreateSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboundHookCreated]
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
    body: CreateSocialInboundHookBody,
) -> Error | SocialInboundHookCreated | None:
    """Make a create-a-post URL for any system (a CMS, Zapier, WordPress) that posts to chosen channels.

     Audit action `social.inbound_hook.create`. The answer carries `token` and `url` ONCE; only a hint is
    stored, so a lost URL is replaced by deleting the hook and making a new one. `mode` decides what a
    call makes: `draft` (a draft to review), `queue` (into the posting queue) or `now` (published at
    once). `connection_ids` must all be channels connected in this workspace. At most 20 hooks per
    workspace. `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) on a plan without webhooks.

    Args:
        body (CreateSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboundHookCreated
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialInboundHookBody,
) -> Response[Error | SocialInboundHookCreated]:
    """Make a create-a-post URL for any system (a CMS, Zapier, WordPress) that posts to chosen channels.

     Audit action `social.inbound_hook.create`. The answer carries `token` and `url` ONCE; only a hint is
    stored, so a lost URL is replaced by deleting the hook and making a new one. `mode` decides what a
    call makes: `draft` (a draft to review), `queue` (into the posting queue) or `now` (published at
    once). `connection_ids` must all be channels connected in this workspace. At most 20 hooks per
    workspace. `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) on a plan without webhooks.

    Args:
        body (CreateSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialInboundHookCreated]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: CreateSocialInboundHookBody,
) -> Error | SocialInboundHookCreated | None:
    """Make a create-a-post URL for any system (a CMS, Zapier, WordPress) that posts to chosen channels.

     Audit action `social.inbound_hook.create`. The answer carries `token` and `url` ONCE; only a hint is
    stored, so a lost URL is replaced by deleting the hook and making a new one. `mode` decides what a
    call makes: `draft` (a draft to review), `queue` (into the posting queue) or `now` (published at
    once). `connection_ids` must all be channels connected in this workspace. At most 20 hooks per
    workspace. `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) on a plan without webhooks.

    Args:
        body (CreateSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialInboundHookCreated
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
