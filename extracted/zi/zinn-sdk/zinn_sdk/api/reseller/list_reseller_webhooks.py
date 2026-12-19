from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_webhook_list import ResellerWebhookList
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
        "url": "/v1/reseller/webhook-subscriptions",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerWebhookList | None:
    if response.status_code == 200:
        response_200 = ResellerWebhookList.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerWebhookList]:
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
) -> Response[Error | ResellerWebhookList]:
    """Your billing panel's webhook endpoints, and every event type you may ask for.

     The push half of `GET /v1/reseller/services`: when a client's site changes state on our side (we
    suspended or released it, it was deleted, its package changed, it was paused or released at its pre-
    bought allowance limit, it finished or failed provisioning, a domain was registered, transferred or
    is expiring) we POST it to your panel so the panel never shows a state we have already changed.
    Delivery is at least once: de-duplicate on `X-Zinn-Delivery` (`<subscription id>:<event id>`, the
    same on every retry of one delivery). The body is our webhook envelope (`{id, type, topic, org_id,
    subject, text, html, data}`, its `id` = that delivery id) and the event is its `data`: `{id: <event
    id>, type, occurred_at, data: {service_id, client_org_id, status,...}}`, so the service is
    `data.data.service_id`. `GET /v1/reseller/services` stays the authoritative catch-up, so run it
    daily as a reconcile and a missed webhook heals. Never returns a signing secret. Requires
    `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerWebhookList]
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
) -> Error | ResellerWebhookList | None:
    """Your billing panel's webhook endpoints, and every event type you may ask for.

     The push half of `GET /v1/reseller/services`: when a client's site changes state on our side (we
    suspended or released it, it was deleted, its package changed, it was paused or released at its pre-
    bought allowance limit, it finished or failed provisioning, a domain was registered, transferred or
    is expiring) we POST it to your panel so the panel never shows a state we have already changed.
    Delivery is at least once: de-duplicate on `X-Zinn-Delivery` (`<subscription id>:<event id>`, the
    same on every retry of one delivery). The body is our webhook envelope (`{id, type, topic, org_id,
    subject, text, html, data}`, its `id` = that delivery id) and the event is its `data`: `{id: <event
    id>, type, occurred_at, data: {service_id, client_org_id, status,...}}`, so the service is
    `data.data.service_id`. `GET /v1/reseller/services` stays the authoritative catch-up, so run it
    daily as a reconcile and a missed webhook heals. Never returns a signing secret. Requires
    `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerWebhookList
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerWebhookList]:
    """Your billing panel's webhook endpoints, and every event type you may ask for.

     The push half of `GET /v1/reseller/services`: when a client's site changes state on our side (we
    suspended or released it, it was deleted, its package changed, it was paused or released at its pre-
    bought allowance limit, it finished or failed provisioning, a domain was registered, transferred or
    is expiring) we POST it to your panel so the panel never shows a state we have already changed.
    Delivery is at least once: de-duplicate on `X-Zinn-Delivery` (`<subscription id>:<event id>`, the
    same on every retry of one delivery). The body is our webhook envelope (`{id, type, topic, org_id,
    subject, text, html, data}`, its `id` = that delivery id) and the event is its `data`: `{id: <event
    id>, type, occurred_at, data: {service_id, client_org_id, status,...}}`, so the service is
    `data.data.service_id`. `GET /v1/reseller/services` stays the authoritative catch-up, so run it
    daily as a reconcile and a missed webhook heals. Never returns a signing secret. Requires
    `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerWebhookList]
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
) -> Error | ResellerWebhookList | None:
    """Your billing panel's webhook endpoints, and every event type you may ask for.

     The push half of `GET /v1/reseller/services`: when a client's site changes state on our side (we
    suspended or released it, it was deleted, its package changed, it was paused or released at its pre-
    bought allowance limit, it finished or failed provisioning, a domain was registered, transferred or
    is expiring) we POST it to your panel so the panel never shows a state we have already changed.
    Delivery is at least once: de-duplicate on `X-Zinn-Delivery` (`<subscription id>:<event id>`, the
    same on every retry of one delivery). The body is our webhook envelope (`{id, type, topic, org_id,
    subject, text, html, data}`, its `id` = that delivery id) and the event is its `data`: `{id: <event
    id>, type, occurred_at, data: {service_id, client_org_id, status,...}}`, so the service is
    `data.data.service_id`. `GET /v1/reseller/services` stays the authoritative catch-up, so run it
    daily as a reconcile and a missed webhook heals. Never returns a signing secret. Requires
    `reseller.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerWebhookList
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
