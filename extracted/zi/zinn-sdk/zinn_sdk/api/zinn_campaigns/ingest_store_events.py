from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_event_batch import StoreEventBatch
from ...models.store_events_accepted import StoreEventsAccepted
from ...types import Response


def _get_kwargs(
    *,
    body: StoreEventBatch,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/events",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreEventsAccepted | None:
    if response.status_code == 202:
        response_202 = StoreEventsAccepted.from_dict(response.json())

        return response_202

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StoreEventsAccepted]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreEventBatch,
) -> Response[Error | StoreEventsAccepted]:
    """The store plugin posts order events; each new one sends the shopper an update in their language.

     Store token only (`Authorization: Bearer zou_…`). A batch of 1-100 events (docs/1297 §4.4). `id` is
    the plugin's idempotency key (`<site_uuid>:<integration>:<order>:<kind>:<seq>`): a known key inserts
    nothing and never sends twice (`duplicates`). Each new event starts one durable send that picks the
    language (the shopper's `locale`, then the store's first language, then English), checks the
    shopper's order-updates consent and every Campaigns guard (line and channel switches, good standing,
    STOP opt-out, spike pause, own sender, prepaid credit), and records its outcome on the event. A kind
    with no template is stored and skipped. 503 when the workflow service is down: the rows are kept and
    a retry of the same batch starts them. Zinn® Campaigns flows (docs/1052 §11.9a): `cart_abandoned`,
    `product_viewed` and `payment_confirmed` enrol the org's active flows of trigger `cart_abandoned`,
    `product_viewed` and `post_purchase` when `marketing_consent` was ticked for e-mail at or before
    `occurred_at` (or the contact already holds an e-mail consent by then); `cart_recovered` ends an
    open cart flow; `order_placed` and `payment_confirmed` end open cart and browse flows. The shopper's
    `customer.email` finds the contact and is not kept on the event. A suppressed or unsubscribed
    shopper is never enrolled.

    Args:
        body (StoreEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreEventsAccepted]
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
    body: StoreEventBatch,
) -> Error | StoreEventsAccepted | None:
    """The store plugin posts order events; each new one sends the shopper an update in their language.

     Store token only (`Authorization: Bearer zou_…`). A batch of 1-100 events (docs/1297 §4.4). `id` is
    the plugin's idempotency key (`<site_uuid>:<integration>:<order>:<kind>:<seq>`): a known key inserts
    nothing and never sends twice (`duplicates`). Each new event starts one durable send that picks the
    language (the shopper's `locale`, then the store's first language, then English), checks the
    shopper's order-updates consent and every Campaigns guard (line and channel switches, good standing,
    STOP opt-out, spike pause, own sender, prepaid credit), and records its outcome on the event. A kind
    with no template is stored and skipped. 503 when the workflow service is down: the rows are kept and
    a retry of the same batch starts them. Zinn® Campaigns flows (docs/1052 §11.9a): `cart_abandoned`,
    `product_viewed` and `payment_confirmed` enrol the org's active flows of trigger `cart_abandoned`,
    `product_viewed` and `post_purchase` when `marketing_consent` was ticked for e-mail at or before
    `occurred_at` (or the contact already holds an e-mail consent by then); `cart_recovered` ends an
    open cart flow; `order_placed` and `payment_confirmed` end open cart and browse flows. The shopper's
    `customer.email` finds the contact and is not kept on the event. A suppressed or unsubscribed
    shopper is never enrolled.

    Args:
        body (StoreEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreEventsAccepted
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: StoreEventBatch,
) -> Response[Error | StoreEventsAccepted]:
    """The store plugin posts order events; each new one sends the shopper an update in their language.

     Store token only (`Authorization: Bearer zou_…`). A batch of 1-100 events (docs/1297 §4.4). `id` is
    the plugin's idempotency key (`<site_uuid>:<integration>:<order>:<kind>:<seq>`): a known key inserts
    nothing and never sends twice (`duplicates`). Each new event starts one durable send that picks the
    language (the shopper's `locale`, then the store's first language, then English), checks the
    shopper's order-updates consent and every Campaigns guard (line and channel switches, good standing,
    STOP opt-out, spike pause, own sender, prepaid credit), and records its outcome on the event. A kind
    with no template is stored and skipped. 503 when the workflow service is down: the rows are kept and
    a retry of the same batch starts them. Zinn® Campaigns flows (docs/1052 §11.9a): `cart_abandoned`,
    `product_viewed` and `payment_confirmed` enrol the org's active flows of trigger `cart_abandoned`,
    `product_viewed` and `post_purchase` when `marketing_consent` was ticked for e-mail at or before
    `occurred_at` (or the contact already holds an e-mail consent by then); `cart_recovered` ends an
    open cart flow; `order_placed` and `payment_confirmed` end open cart and browse flows. The shopper's
    `customer.email` finds the contact and is not kept on the event. A suppressed or unsubscribed
    shopper is never enrolled.

    Args:
        body (StoreEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreEventsAccepted]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: StoreEventBatch,
) -> Error | StoreEventsAccepted | None:
    """The store plugin posts order events; each new one sends the shopper an update in their language.

     Store token only (`Authorization: Bearer zou_…`). A batch of 1-100 events (docs/1297 §4.4). `id` is
    the plugin's idempotency key (`<site_uuid>:<integration>:<order>:<kind>:<seq>`): a known key inserts
    nothing and never sends twice (`duplicates`). Each new event starts one durable send that picks the
    language (the shopper's `locale`, then the store's first language, then English), checks the
    shopper's order-updates consent and every Campaigns guard (line and channel switches, good standing,
    STOP opt-out, spike pause, own sender, prepaid credit), and records its outcome on the event. A kind
    with no template is stored and skipped. 503 when the workflow service is down: the rows are kept and
    a retry of the same batch starts them. Zinn® Campaigns flows (docs/1052 §11.9a): `cart_abandoned`,
    `product_viewed` and `payment_confirmed` enrol the org's active flows of trigger `cart_abandoned`,
    `product_viewed` and `post_purchase` when `marketing_consent` was ticked for e-mail at or before
    `occurred_at` (or the contact already holds an e-mail consent by then); `cart_recovered` ends an
    open cart flow; `order_placed` and `payment_confirmed` end open cart and browse flows. The shopper's
    `customer.email` finds the contact and is not kept on the event. A suppressed or unsubscribed
    shopper is never enrolled.

    Args:
        body (StoreEventBatch):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreEventsAccepted
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
