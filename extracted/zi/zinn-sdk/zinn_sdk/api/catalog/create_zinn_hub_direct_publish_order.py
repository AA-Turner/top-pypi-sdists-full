from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_hub_direct_publish_order import ZinnHubDirectPublishOrder
from ...models.zinn_hub_direct_publish_order_refusal import ZinnHubDirectPublishOrderRefusal
from ...models.zinn_hub_direct_publish_order_request import ZinnHubDirectPublishOrderRequest
from ...types import Response


def _get_kwargs(
    *,
    body: ZinnHubDirectPublishOrderRequest,
    x_partner_key: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Partner-Key"] = str(x_partner_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/zinnhub/direct-publish-orders",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal | None:
    if response.status_code == 200:
        response_200 = ZinnHubDirectPublishOrder.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ZinnHubDirectPublishOrder.from_dict(response.json())

        return response_201

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = ZinnHubDirectPublishOrderRefusal.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnHubDirectPublishOrderRequest,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal]:
    """A paid Zinn Hub® purchase of a direct-publish listing becomes the vendor order.

     Post once the buyer has PAID. V2 reads the listing by `publisher_uid` (it must still be listed, of
    the vendor-order kind), checks the price paid is at least the current listing price (a USD payment
    for a listing quoted in EUR or GBP is valued at our stored rate and must still cover it; a
    `price_changed` refusal carries the USD feed price), makes one order keyed by `order_id` and e-mails
    the vendor at once. A repeat post with the same `order_id` answers `200` with the existing order and
    orders nothing more. A held order (the mail could not go yet) stays `draft` with the reason in
    `held` and is retried by V2. Never returns the site, the vendor or our cost. Authenticated by the
    same `X-Partner-Key` as `listZinnHubDirectPublishPublishers`.

    Args:
        x_partner_key (str):
        body (ZinnHubDirectPublishOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal]
    """

    kwargs = _get_kwargs(
        body=body,
        x_partner_key=x_partner_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnHubDirectPublishOrderRequest,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal | None:
    """A paid Zinn Hub® purchase of a direct-publish listing becomes the vendor order.

     Post once the buyer has PAID. V2 reads the listing by `publisher_uid` (it must still be listed, of
    the vendor-order kind), checks the price paid is at least the current listing price (a USD payment
    for a listing quoted in EUR or GBP is valued at our stored rate and must still cover it; a
    `price_changed` refusal carries the USD feed price), makes one order keyed by `order_id` and e-mails
    the vendor at once. A repeat post with the same `order_id` answers `200` with the existing order and
    orders nothing more. A held order (the mail could not go yet) stays `draft` with the reason in
    `held` and is retried by V2. Never returns the site, the vendor or our cost. Authenticated by the
    same `X-Partner-Key` as `listZinnHubDirectPublishPublishers`.

    Args:
        x_partner_key (str):
        body (ZinnHubDirectPublishOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal
    """

    return sync_detailed(
        client=client,
        body=body,
        x_partner_key=x_partner_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnHubDirectPublishOrderRequest,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal]:
    """A paid Zinn Hub® purchase of a direct-publish listing becomes the vendor order.

     Post once the buyer has PAID. V2 reads the listing by `publisher_uid` (it must still be listed, of
    the vendor-order kind), checks the price paid is at least the current listing price (a USD payment
    for a listing quoted in EUR or GBP is valued at our stored rate and must still cover it; a
    `price_changed` refusal carries the USD feed price), makes one order keyed by `order_id` and e-mails
    the vendor at once. A repeat post with the same `order_id` answers `200` with the existing order and
    orders nothing more. A held order (the mail could not go yet) stays `draft` with the reason in
    `held` and is retried by V2. Never returns the site, the vendor or our cost. Authenticated by the
    same `X-Partner-Key` as `listZinnHubDirectPublishPublishers`.

    Args:
        x_partner_key (str):
        body (ZinnHubDirectPublishOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal]
    """

    kwargs = _get_kwargs(
        body=body,
        x_partner_key=x_partner_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ZinnHubDirectPublishOrderRequest,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal | None:
    """A paid Zinn Hub® purchase of a direct-publish listing becomes the vendor order.

     Post once the buyer has PAID. V2 reads the listing by `publisher_uid` (it must still be listed, of
    the vendor-order kind), checks the price paid is at least the current listing price (a USD payment
    for a listing quoted in EUR or GBP is valued at our stored rate and must still cover it; a
    `price_changed` refusal carries the USD feed price), makes one order keyed by `order_id` and e-mails
    the vendor at once. A repeat post with the same `order_id` answers `200` with the existing order and
    orders nothing more. A held order (the mail could not go yet) stays `draft` with the reason in
    `held` and is retried by V2. Never returns the site, the vendor or our cost. Authenticated by the
    same `X-Partner-Key` as `listZinnHubDirectPublishPublishers`.

    Args:
        x_partner_key (str):
        body (ZinnHubDirectPublishOrderRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishOrder | ZinnHubDirectPublishOrderRefusal
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_partner_key=x_partner_key,
        )
    ).parsed
