from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.call_social_inbound_hook_body import CallSocialInboundHookBody
from ...models.call_social_inbound_hook_response_200 import CallSocialInboundHookResponse200
from ...models.call_social_inbound_hook_response_201 import CallSocialInboundHookResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    token: str,
    *,
    body: CallSocialInboundHookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/hooks/{token}".format(
            token=quote(str(token), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error | None:
    if response.status_code == 200:
        response_200 = CallSocialInboundHookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = CallSocialInboundHookResponse201.from_dict(response.json())

        return response_201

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
) -> Response[CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CallSocialInboundHookBody,
) -> Response[CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error]:
    """PUBLIC. Create a Zinn® Social post on the hook's channels from any system.

     No sign-in: the token in the path is the credential (256 bits; 600 calls an hour per client
    address). The post is made as the hook's `mode` says (`draft`, `queue` or `now`) on every channel
    the hook names that is still connected. `404` for an unknown or removed token (one answer for both).
    `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) when the workspace's plan no longer includes
    webhooks: the hook stays and works again when the plan does. `source: wordpress` marks a post sent
    by the Zinn® WordPress plugin (Zinn® Connector, "Post to Zinn® Social on publish"); with `source:
    wordpress` a `source_ref` already used in the workspace is answered `200` with the post made the
    first time (`duplicate: true`) and no new post, so a retried send never doubles.

    Args:
        token (str):
        body (CallSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CallSocialInboundHookBody,
) -> CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error | None:
    """PUBLIC. Create a Zinn® Social post on the hook's channels from any system.

     No sign-in: the token in the path is the credential (256 bits; 600 calls an hour per client
    address). The post is made as the hook's `mode` says (`draft`, `queue` or `now`) on every channel
    the hook names that is still connected. `404` for an unknown or removed token (one answer for both).
    `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) when the workspace's plan no longer includes
    webhooks: the hook stays and works again when the plan does. `source: wordpress` marks a post sent
    by the Zinn® WordPress plugin (Zinn® Connector, "Post to Zinn® Social on publish"); with `source:
    wordpress` a `source_ref` already used in the workspace is answered `200` with the post made the
    first time (`duplicate: true`) and no new post, so a retried send never doubles.

    Args:
        token (str):
        body (CallSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error
    """

    return sync_detailed(
        token=token,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CallSocialInboundHookBody,
) -> Response[CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error]:
    """PUBLIC. Create a Zinn® Social post on the hook's channels from any system.

     No sign-in: the token in the path is the credential (256 bits; 600 calls an hour per client
    address). The post is made as the hook's `mode` says (`draft`, `queue` or `now`) on every channel
    the hook names that is still connected. `404` for an unknown or removed token (one answer for both).
    `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) when the workspace's plan no longer includes
    webhooks: the hook stays and works again when the plan does. `source: wordpress` marks a post sent
    by the Zinn® WordPress plugin (Zinn® Connector, "Post to Zinn® Social on publish"); with `source:
    wordpress` a `source_ref` already used in the workspace is answered `200` with the post made the
    first time (`duplicate: true`) and no new post, so a retried send never doubles.

    Args:
        token (str):
        body (CallSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error]
    """

    kwargs = _get_kwargs(
        token=token,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    token: str,
    *,
    client: AuthenticatedClient | Client,
    body: CallSocialInboundHookBody,
) -> CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error | None:
    """PUBLIC. Create a Zinn® Social post on the hook's channels from any system.

     No sign-in: the token in the path is the credential (256 bits; 600 calls an hour per client
    address). The post is made as the hook's `mode` says (`draft`, `queue` or `now`) on every channel
    the hook names that is still connected. `404` for an unknown or removed token (one answer for both).
    `422` `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`) when the workspace's plan no longer includes
    webhooks: the hook stays and works again when the plan does. `source: wordpress` marks a post sent
    by the Zinn® WordPress plugin (Zinn® Connector, "Post to Zinn® Social on publish"); with `source:
    wordpress` a `source_ref` already used in the workspace is answered `200` with the post made the
    first time (`duplicate: true`) and no new post, so a retried send never doubles.

    Args:
        token (str):
        body (CallSocialInboundHookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CallSocialInboundHookResponse200 | CallSocialInboundHookResponse201 | Error
    """

    return (
        await asyncio_detailed(
            token=token,
            client=client,
            body=body,
        )
    ).parsed
