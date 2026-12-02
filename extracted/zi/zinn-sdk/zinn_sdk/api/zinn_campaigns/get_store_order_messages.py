from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.store_order_messages import StoreOrderMessages
from ...types import Response


def _get_kwargs(
    ref: str,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/store-connect/orders/{ref}/messages".format(
            ref=quote(str(ref), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | StoreOrderMessages | None:
    if response.status_code == 200:
        response_200 = StoreOrderMessages.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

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
) -> Response[Error | StoreOrderMessages]:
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
) -> Response[Error | StoreOrderMessages]:
    """The store plugin reads one order's update history (sent, not sent and why, failed).

     Store token only. Feeds the plugin's `zinn-ou/get-order-messages` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). Every update the engine handled for this ONE order of the token's
    ONE store, newest first, at most 50: another store's events, even of the same organisation and with
    the same order ref, are never returned. `reason` is the refusal code of an update not sent
    (`noConsent`, `accountOnHold`, …) or the failure class of one that failed (`provider_outage` when
    the messaging vendor was at fault, `our_fault` when we were, `permanent`, …). The shopper's number
    is masked to its last three digits. `templates` lists the approved kinds `sendStoreOrderUpdate`
    takes.

    Args:
        ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreOrderMessages]
    """

    kwargs = _get_kwargs(
        ref=ref,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StoreOrderMessages | None:
    """The store plugin reads one order's update history (sent, not sent and why, failed).

     Store token only. Feeds the plugin's `zinn-ou/get-order-messages` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). Every update the engine handled for this ONE order of the token's
    ONE store, newest first, at most 50: another store's events, even of the same organisation and with
    the same order ref, are never returned. `reason` is the refusal code of an update not sent
    (`noConsent`, `accountOnHold`, …) or the failure class of one that failed (`provider_outage` when
    the messaging vendor was at fault, `our_fault` when we were, `permanent`, …). The shopper's number
    is masked to its last three digits. `templates` lists the approved kinds `sendStoreOrderUpdate`
    takes.

    Args:
        ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreOrderMessages
    """

    return sync_detailed(
        ref=ref,
        client=client,
    ).parsed


async def asyncio_detailed(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | StoreOrderMessages]:
    """The store plugin reads one order's update history (sent, not sent and why, failed).

     Store token only. Feeds the plugin's `zinn-ou/get-order-messages` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). Every update the engine handled for this ONE order of the token's
    ONE store, newest first, at most 50: another store's events, even of the same organisation and with
    the same order ref, are never returned. `reason` is the refusal code of an update not sent
    (`noConsent`, `accountOnHold`, …) or the failure class of one that failed (`provider_outage` when
    the messaging vendor was at fault, `our_fault` when we were, `permanent`, …). The shopper's number
    is masked to its last three digits. `templates` lists the approved kinds `sendStoreOrderUpdate`
    takes.

    Args:
        ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | StoreOrderMessages]
    """

    kwargs = _get_kwargs(
        ref=ref,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    ref: str,
    *,
    client: AuthenticatedClient | Client,
) -> Error | StoreOrderMessages | None:
    """The store plugin reads one order's update history (sent, not sent and why, failed).

     Store token only. Feeds the plugin's `zinn-ou/get-order-messages` ability (docs/1297 §22.3,
    `edit_shop_orders` in WordPress). Every update the engine handled for this ONE order of the token's
    ONE store, newest first, at most 50: another store's events, even of the same organisation and with
    the same order ref, are never returned. `reason` is the refusal code of an update not sent
    (`noConsent`, `accountOnHold`, …) or the failure class of one that failed (`provider_outage` when
    the messaging vendor was at fault, `our_fault` when we were, `permanent`, …). The shopper's number
    is masked to its last three digits. `templates` lists the approved kinds `sendStoreOrderUpdate`
    takes.

    Args:
        ref (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | StoreOrderMessages
    """

    return (
        await asyncio_detailed(
            ref=ref,
            client=client,
        )
    ).parsed
