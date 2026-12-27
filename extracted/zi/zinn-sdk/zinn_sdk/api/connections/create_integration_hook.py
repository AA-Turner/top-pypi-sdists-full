from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.integration_hook import IntegrationHook
from ...models.integration_hook_create import IntegrationHookCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: IntegrationHookCreate,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/integrations/hooks",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | IntegrationHook | None:
    if response.status_code == 201:
        response_201 = IntegrationHook.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | IntegrationHook]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IntegrationHookCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | IntegrationHook]:
    """Subscribe a Zapier, Make or n8n hook URL to one event.

     Returns the signing secret ONCE, in this body and nowhere else. The hook is live at once (no
    verification POST). `target_url` must be `https://`, resolve to a public address (judged again when
    each delivery's socket opens) and be at most 2,000 characters; one organization holds at most 100
    hooks. Subscribing the same `(event, target_url)` again answers the existing hook with a NEW secret
    and switches it back on. Every delivery is a POST of `{id, event, occurred_at, org_id, data}`
    carrying `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` (de-duplicate on it) and `X-Zinn-Event`. Failed deliveries are retried
    with backoff (1, 5, 25, 125, 625 minutes). Events: `deploy.done`, `deploy.failed`, `site.down`,
    `lead.created`, `campaign.reply`. Requires `connections.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IntegrationHookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IntegrationHook]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: IntegrationHookCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | IntegrationHook | None:
    """Subscribe a Zapier, Make or n8n hook URL to one event.

     Returns the signing secret ONCE, in this body and nowhere else. The hook is live at once (no
    verification POST). `target_url` must be `https://`, resolve to a public address (judged again when
    each delivery's socket opens) and be at most 2,000 characters; one organization holds at most 100
    hooks. Subscribing the same `(event, target_url)` again answers the existing hook with a NEW secret
    and switches it back on. Every delivery is a POST of `{id, event, occurred_at, org_id, data}`
    carrying `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` (de-duplicate on it) and `X-Zinn-Event`. Failed deliveries are retried
    with backoff (1, 5, 25, 125, 625 minutes). Events: `deploy.done`, `deploy.failed`, `site.down`,
    `lead.created`, `campaign.reply`. Requires `connections.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IntegrationHookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IntegrationHook
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: IntegrationHookCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | IntegrationHook]:
    """Subscribe a Zapier, Make or n8n hook URL to one event.

     Returns the signing secret ONCE, in this body and nowhere else. The hook is live at once (no
    verification POST). `target_url` must be `https://`, resolve to a public address (judged again when
    each delivery's socket opens) and be at most 2,000 characters; one organization holds at most 100
    hooks. Subscribing the same `(event, target_url)` again answers the existing hook with a NEW secret
    and switches it back on. Every delivery is a POST of `{id, event, occurred_at, org_id, data}`
    carrying `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` (de-duplicate on it) and `X-Zinn-Event`. Failed deliveries are retried
    with backoff (1, 5, 25, 125, 625 minutes). Events: `deploy.done`, `deploy.failed`, `site.down`,
    `lead.created`, `campaign.reply`. Requires `connections.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IntegrationHookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | IntegrationHook]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: IntegrationHookCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | IntegrationHook | None:
    """Subscribe a Zapier, Make or n8n hook URL to one event.

     Returns the signing secret ONCE, in this body and nowhere else. The hook is live at once (no
    verification POST). `target_url` must be `https://`, resolve to a public address (judged again when
    each delivery's socket opens) and be at most 2,000 characters; one organization holds at most 100
    hooks. Subscribing the same `(event, target_url)` again answers the existing hook with a NEW secret
    and switches it back on. Every delivery is a POST of `{id, event, occurred_at, org_id, data}`
    carrying `X-Zinn-Signature` (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-
    Timestamp`, `X-Zinn-Delivery` (de-duplicate on it) and `X-Zinn-Event`. Failed deliveries are retried
    with backoff (1, 5, 25, 125, 625 minutes). Events: `deploy.done`, `deploy.failed`, `site.down`,
    `lead.created`, `campaign.reply`. Requires `connections.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (IntegrationHookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | IntegrationHook
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
