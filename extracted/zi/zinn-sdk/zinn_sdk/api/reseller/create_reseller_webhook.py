from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_webhook import PartnerWebhook
from ...models.partner_webhook_create import PartnerWebhookCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: PartnerWebhookCreate,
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
        "url": "/v1/reseller/webhook-subscriptions",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | PartnerWebhook | None:
    if response.status_code == 201:
        response_201 = PartnerWebhook.from_dict(response.json())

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
) -> Response[Error | PartnerWebhook]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerWebhookCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PartnerWebhook]:
    """Subscribe your billing panel's endpoint to your clients' service events.

     Returns the signing secret ONCE. The subscription starts `unverified` and receives only a signed
    verification POST; answer it 2xx and it becomes `active`. Every POST carries `X-Zinn-Signature`
    (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-Timestamp`, `X-Zinn-Delivery` and
    `X-Zinn-Event`; refuse a timestamp more than five minutes old and a delivery id you have already
    handled. Failed deliveries are retried with backoff (1, 5, 25, 125, 625 minutes). A `site.suspended`
    event says `releasable_by_reseller: false` for a hold we placed (abuse, arrears, the allowance
    limit), which `POST /v1/reseller/services/{siteId}/unsuspend` refuses. A `site.region_moved` event
    is sent when a region move (`POST /v1/sites/{siteId}/region-move`) has cut over and visitors are
    served from the new city; its `data` carries `region` (where the site runs now) and
    `previous_region`, and no `status`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `reseller.provision`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhook]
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
    body: PartnerWebhookCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | PartnerWebhook | None:
    """Subscribe your billing panel's endpoint to your clients' service events.

     Returns the signing secret ONCE. The subscription starts `unverified` and receives only a signed
    verification POST; answer it 2xx and it becomes `active`. Every POST carries `X-Zinn-Signature`
    (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-Timestamp`, `X-Zinn-Delivery` and
    `X-Zinn-Event`; refuse a timestamp more than five minutes old and a delivery id you have already
    handled. Failed deliveries are retried with backoff (1, 5, 25, 125, 625 minutes). A `site.suspended`
    event says `releasable_by_reseller: false` for a hold we placed (abuse, arrears, the allowance
    limit), which `POST /v1/reseller/services/{siteId}/unsuspend` refuses. A `site.region_moved` event
    is sent when a region move (`POST /v1/sites/{siteId}/region-move`) has cut over and visitors are
    served from the new city; its `data` carries `region` (where the site runs now) and
    `previous_region`, and no `status`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `reseller.provision`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhook
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: PartnerWebhookCreate,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | PartnerWebhook]:
    """Subscribe your billing panel's endpoint to your clients' service events.

     Returns the signing secret ONCE. The subscription starts `unverified` and receives only a signed
    verification POST; answer it 2xx and it becomes `active`. Every POST carries `X-Zinn-Signature`
    (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-Timestamp`, `X-Zinn-Delivery` and
    `X-Zinn-Event`; refuse a timestamp more than five minutes old and a delivery id you have already
    handled. Failed deliveries are retried with backoff (1, 5, 25, 125, 625 minutes). A `site.suspended`
    event says `releasable_by_reseller: false` for a hold we placed (abuse, arrears, the allowance
    limit), which `POST /v1/reseller/services/{siteId}/unsuspend` refuses. A `site.region_moved` event
    is sent when a region move (`POST /v1/sites/{siteId}/region-move`) has cut over and visitors are
    served from the new city; its `data` carries `region` (where the site runs now) and
    `previous_region`, and no `status`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `reseller.provision`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerWebhook]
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
    body: PartnerWebhookCreate,
    org_id: UUID | Unset = UNSET,
) -> Error | PartnerWebhook | None:
    """Subscribe your billing panel's endpoint to your clients' service events.

     Returns the signing secret ONCE. The subscription starts `unverified` and receives only a signed
    verification POST; answer it 2xx and it becomes `active`. Every POST carries `X-Zinn-Signature`
    (`sha256=` HMAC over `"<X-Zinn-Timestamp>.<raw body>"`), `X-Zinn-Timestamp`, `X-Zinn-Delivery` and
    `X-Zinn-Event`; refuse a timestamp more than five minutes old and a delivery id you have already
    handled. Failed deliveries are retried with backoff (1, 5, 25, 125, 625 minutes). A `site.suspended`
    event says `releasable_by_reseller: false` for a hold we placed (abuse, arrears, the allowance
    limit), which `POST /v1/reseller/services/{siteId}/unsuspend` refuses. A `site.region_moved` event
    is sent when a region move (`POST /v1/sites/{siteId}/region-move`) has cut over and visitors are
    served from the new city; its `data` carries `region` (where the site runs now) and
    `previous_region`, and no `status`. Re-subscribing an endpoint you already have re-keys and re-
    verifies it. Requires `reseller.provision`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (PartnerWebhookCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerWebhook
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
