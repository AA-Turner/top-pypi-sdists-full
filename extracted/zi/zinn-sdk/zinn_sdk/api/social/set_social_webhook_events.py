from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.set_social_webhook_events_body import SetSocialWebhookEventsBody
from ...models.social_webhook_endpoint import SocialWebhookEndpoint
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: SetSocialWebhookEventsBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/social/webhooks/{connection_id}".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialWebhookEndpoint | None:
    if response.status_code == 200:
        response_200 = SocialWebhookEndpoint.from_dict(response.json())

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
) -> Response[Error | SocialWebhookEndpoint]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetSocialWebhookEventsBody,
) -> Response[Error | SocialWebhookEndpoint]:
    """Choose which Zinn® Social events a webhook endpoint receives.

     Audit action `social.webhook_events`. `events` is a subset of `post.scheduled`, `post.published`,
    `post.failed` and `connection.needs_reconnect`; an empty list turns Zinn® Social events off for the
    endpoint, anything else is a `422`. A non-empty list on a plan without webhooks is a `422`
    `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`). `404` when the connection is not one of this
    organisation's webhook connections. Nothing is sent until the endpoint is verified.

    Args:
        connection_id (UUID):
        body (SetSocialWebhookEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialWebhookEndpoint]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetSocialWebhookEventsBody,
) -> Error | SocialWebhookEndpoint | None:
    """Choose which Zinn® Social events a webhook endpoint receives.

     Audit action `social.webhook_events`. `events` is a subset of `post.scheduled`, `post.published`,
    `post.failed` and `connection.needs_reconnect`; an empty list turns Zinn® Social events off for the
    endpoint, anything else is a `422`. A non-empty list on a plan without webhooks is a `422`
    `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`). `404` when the connection is not one of this
    organisation's webhook connections. Nothing is sent until the endpoint is verified.

    Args:
        connection_id (UUID):
        body (SetSocialWebhookEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialWebhookEndpoint
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetSocialWebhookEventsBody,
) -> Response[Error | SocialWebhookEndpoint]:
    """Choose which Zinn® Social events a webhook endpoint receives.

     Audit action `social.webhook_events`. `events` is a subset of `post.scheduled`, `post.published`,
    `post.failed` and `connection.needs_reconnect`; an empty list turns Zinn® Social events off for the
    endpoint, anything else is a `422`. A non-empty list on a plan without webhooks is a `422`
    `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`). `404` when the connection is not one of this
    organisation's webhook connections. Nothing is sent until the endpoint is verified.

    Args:
        connection_id (UUID):
        body (SetSocialWebhookEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialWebhookEndpoint]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SetSocialWebhookEventsBody,
) -> Error | SocialWebhookEndpoint | None:
    """Choose which Zinn® Social events a webhook endpoint receives.

     Audit action `social.webhook_events`. `events` is a subset of `post.scheduled`, `post.published`,
    `post.failed` and `connection.needs_reconnect`; an empty list turns Zinn® Social events off for the
    endpoint, anything else is a `422`. A non-empty list on a plan without webhooks is a `422`
    `PLAN_LIMIT` (`refusal.social.webhooksNeedPro`). `404` when the connection is not one of this
    organisation's webhook connections. Nothing is sent until the endpoint is verified.

    Args:
        connection_id (UUID):
        body (SetSocialWebhookEventsBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialWebhookEndpoint
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
