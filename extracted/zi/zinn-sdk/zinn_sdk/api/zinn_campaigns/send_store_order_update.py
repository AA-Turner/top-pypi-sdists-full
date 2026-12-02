from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_order_update_booked import StoreOrderUpdateBooked
from ...models.store_order_update_input import StoreOrderUpdateInput
from ...types import Response


def _get_kwargs(
    ref: str,
    *,
    body: StoreOrderUpdateInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/orders/{ref}/updates".format(
            ref=quote(str(ref), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreOrderUpdateBooked | None:
    if response.status_code == 202:
        response_202 = StoreOrderUpdateBooked.from_dict(response.json())

        return response_202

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | StoreOrderUpdateBooked]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: StoreOrderUpdateInput,
) -> Response[Error | StoreOrderUpdateBooked]:
    """The store plugin sends one order's shopper an update from an approved template.

     Store token only. Feeds the plugin's `zinn-ou/send-order-update` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). `kind` is one of the approved, translated templates (never free
    text); the text goes to the order's own shopper, in their language, from the order's last event (a
    phone number is never taken from the request). The update is a new event sent by the same durable
    workflow as `ingestStoreEvents`, so every Campaigns guard applies: the shopper's order-updates
    consent, the line and channel switches, good standing, the STOP opt-out, the spike pause, the own
    sender and prepaid credit. Its outcome is read back with `getStoreOrderMessages`. `request_id` is
    the idempotency key for the order, whatever the `kind`: a repeat (even with another `kind`) books
    nothing and answers the FIRST update with `duplicate: true`. 403 when the account is on hold
    (nothing is booked), 404 when the engine has no event for the order, 429 after five staff-sent
    updates to one order in a day, 503 when the workflow service is down (the booking is kept; a retry
    with the same `request_id` starts it).

    Args:
        ref (str):
        body (StoreOrderUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreOrderUpdateBooked]
    """

    kwargs = _get_kwargs(
        ref=ref,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: StoreOrderUpdateInput,
) -> Error | StoreOrderUpdateBooked | None:
    """The store plugin sends one order's shopper an update from an approved template.

     Store token only. Feeds the plugin's `zinn-ou/send-order-update` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). `kind` is one of the approved, translated templates (never free
    text); the text goes to the order's own shopper, in their language, from the order's last event (a
    phone number is never taken from the request). The update is a new event sent by the same durable
    workflow as `ingestStoreEvents`, so every Campaigns guard applies: the shopper's order-updates
    consent, the line and channel switches, good standing, the STOP opt-out, the spike pause, the own
    sender and prepaid credit. Its outcome is read back with `getStoreOrderMessages`. `request_id` is
    the idempotency key for the order, whatever the `kind`: a repeat (even with another `kind`) books
    nothing and answers the FIRST update with `duplicate: true`. 403 when the account is on hold
    (nothing is booked), 404 when the engine has no event for the order, 429 after five staff-sent
    updates to one order in a day, 503 when the workflow service is down (the booking is kept; a retry
    with the same `request_id` starts it).

    Args:
        ref (str):
        body (StoreOrderUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreOrderUpdateBooked
    """

    return sync_detailed(
        ref=ref,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: StoreOrderUpdateInput,
) -> Response[Error | StoreOrderUpdateBooked]:
    """The store plugin sends one order's shopper an update from an approved template.

     Store token only. Feeds the plugin's `zinn-ou/send-order-update` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). `kind` is one of the approved, translated templates (never free
    text); the text goes to the order's own shopper, in their language, from the order's last event (a
    phone number is never taken from the request). The update is a new event sent by the same durable
    workflow as `ingestStoreEvents`, so every Campaigns guard applies: the shopper's order-updates
    consent, the line and channel switches, good standing, the STOP opt-out, the spike pause, the own
    sender and prepaid credit. Its outcome is read back with `getStoreOrderMessages`. `request_id` is
    the idempotency key for the order, whatever the `kind`: a repeat (even with another `kind`) books
    nothing and answers the FIRST update with `duplicate: true`. 403 when the account is on hold
    (nothing is booked), 404 when the engine has no event for the order, 429 after five staff-sent
    updates to one order in a day, 503 when the workflow service is down (the booking is kept; a retry
    with the same `request_id` starts it).

    Args:
        ref (str):
        body (StoreOrderUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreOrderUpdateBooked]
    """

    kwargs = _get_kwargs(
        ref=ref,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
    body: StoreOrderUpdateInput,
) -> Error | StoreOrderUpdateBooked | None:
    """The store plugin sends one order's shopper an update from an approved template.

     Store token only. Feeds the plugin's `zinn-ou/send-order-update` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). `kind` is one of the approved, translated templates (never free
    text); the text goes to the order's own shopper, in their language, from the order's last event (a
    phone number is never taken from the request). The update is a new event sent by the same durable
    workflow as `ingestStoreEvents`, so every Campaigns guard applies: the shopper's order-updates
    consent, the line and channel switches, good standing, the STOP opt-out, the spike pause, the own
    sender and prepaid credit. Its outcome is read back with `getStoreOrderMessages`. `request_id` is
    the idempotency key for the order, whatever the `kind`: a repeat (even with another `kind`) books
    nothing and answers the FIRST update with `duplicate: true`. 403 when the account is on hold
    (nothing is booked), 404 when the engine has no event for the order, 429 after five staff-sent
    updates to one order in a day, 503 when the workflow service is down (the booking is kept; a retry
    with the same `request_id` starts it).

    Args:
        ref (str):
        body (StoreOrderUpdateInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreOrderUpdateBooked
    """

    return (
        await asyncio_detailed(
            ref=ref,
            client=client,
            body=body,
        )
    ).parsed
