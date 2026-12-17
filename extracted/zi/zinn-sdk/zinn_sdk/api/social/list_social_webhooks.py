from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_webhooks import SocialWebhooks
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/social/webhooks",
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SocialWebhooks | None:
    if response.status_code == 200:
        response_200 = SocialWebhooks.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialWebhooks]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialWebhooks]:
    """The workspace's webhook endpoints, the Zinn® Social events each one receives, and its inbound
    create-a-post hooks.

     Lists every organisation-level webhook notification connection (created at `POST /v1/notification-
    connections` with `kind: webhook`: HTTPS only, a signing secret we mint, verified by a real test
    POST) with the Zinn® Social events it is subscribed to, plus the inbound hooks (never their tokens).
    The event shapes are this spec's top-level `webhooks` section (`post.scheduled`, `post.published`,
    `post.failed`, `connection.needs_reconnect`). Every delivery is signed `X-Zinn-Signature:
    sha256=<hmac-sha256 over "<X-Zinn-Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it)
    and `X-Zinn-Event`, is retried after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. `allowed` is false on a plan without webhooks (Pro and Agency include
    them); saved choices stay and resume when the plan does.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialWebhooks]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialWebhooks | None:
    """The workspace's webhook endpoints, the Zinn® Social events each one receives, and its inbound
    create-a-post hooks.

     Lists every organisation-level webhook notification connection (created at `POST /v1/notification-
    connections` with `kind: webhook`: HTTPS only, a signing secret we mint, verified by a real test
    POST) with the Zinn® Social events it is subscribed to, plus the inbound hooks (never their tokens).
    The event shapes are this spec's top-level `webhooks` section (`post.scheduled`, `post.published`,
    `post.failed`, `connection.needs_reconnect`). Every delivery is signed `X-Zinn-Signature:
    sha256=<hmac-sha256 over "<X-Zinn-Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it)
    and `X-Zinn-Event`, is retried after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. `allowed` is false on a plan without webhooks (Pro and Agency include
    them); saved choices stay and resume when the plan does.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialWebhooks
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | SocialWebhooks]:
    """The workspace's webhook endpoints, the Zinn® Social events each one receives, and its inbound
    create-a-post hooks.

     Lists every organisation-level webhook notification connection (created at `POST /v1/notification-
    connections` with `kind: webhook`: HTTPS only, a signing secret we mint, verified by a real test
    POST) with the Zinn® Social events it is subscribed to, plus the inbound hooks (never their tokens).
    The event shapes are this spec's top-level `webhooks` section (`post.scheduled`, `post.published`,
    `post.failed`, `connection.needs_reconnect`). Every delivery is signed `X-Zinn-Signature:
    sha256=<hmac-sha256 over "<X-Zinn-Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it)
    and `X-Zinn-Event`, is retried after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. `allowed` is false on a plan without webhooks (Pro and Agency include
    them); saved choices stay and resume when the plan does.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialWebhooks]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Error | SocialWebhooks | None:
    """The workspace's webhook endpoints, the Zinn® Social events each one receives, and its inbound
    create-a-post hooks.

     Lists every organisation-level webhook notification connection (created at `POST /v1/notification-
    connections` with `kind: webhook`: HTTPS only, a signing secret we mint, verified by a real test
    POST) with the Zinn® Social events it is subscribed to, plus the inbound hooks (never their tokens).
    The event shapes are this spec's top-level `webhooks` section (`post.scheduled`, `post.published`,
    `post.failed`, `connection.needs_reconnect`). Every delivery is signed `X-Zinn-Signature:
    sha256=<hmac-sha256 over "<X-Zinn-Timestamp>.<raw body>">`, carries `X-Zinn-Delivery` (dedupe on it)
    and `X-Zinn-Event`, is retried after a failure and appears in `GET /v1/notification-
    connections/{id}/deliveries`. `allowed` is false on a plan without webhooks (Pro and Agency include
    them); saved choices stay and resume when the plan does.

    Args:
        org_id (UUID | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialWebhooks
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
