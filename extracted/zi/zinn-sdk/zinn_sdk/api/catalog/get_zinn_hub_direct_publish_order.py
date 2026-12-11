from http import HTTPStatus
from typing import Any
from urllib.parse import quote

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.zinn_hub_direct_publish_order import ZinnHubDirectPublishOrder
from ...types import Response


def _get_kwargs(
    order_id: str,
    *,
    x_partner_key: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Partner-Key"] = str(x_partner_key)

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/partner/zinnhub/direct-publish-orders/{order_id}".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ZinnHubDirectPublishOrder | None:
    if response.status_code == 200:
        response_200 = ZinnHubDirectPublishOrder.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ZinnHubDirectPublishOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: str,
    *,
    client: AuthenticatedClient | Client,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishOrder]:
    """The state and live URL of a Zinn Hub® direct-publish order.

     `live_url` is set once the vendor has published and our link check passed (`state=live`). Same
    `X-Partner-Key` as the order post.

    Args:
        order_id (str):
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishOrder]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        x_partner_key=x_partner_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: str,
    *,
    client: AuthenticatedClient | Client,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishOrder | None:
    """The state and live URL of a Zinn Hub® direct-publish order.

     `live_url` is set once the vendor has published and our link check passed (`state=live`). Same
    `X-Partner-Key` as the order post.

    Args:
        order_id (str):
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishOrder
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        x_partner_key=x_partner_key,
    ).parsed


async def asyncio_detailed(
    order_id: str,
    *,
    client: AuthenticatedClient | Client,
    x_partner_key: str,
) -> Response[Error | ZinnHubDirectPublishOrder]:
    """The state and live URL of a Zinn Hub® direct-publish order.

     `live_url` is set once the vendor has published and our link check passed (`state=live`). Same
    `X-Partner-Key` as the order post.

    Args:
        order_id (str):
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ZinnHubDirectPublishOrder]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        x_partner_key=x_partner_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: str,
    *,
    client: AuthenticatedClient | Client,
    x_partner_key: str,
) -> Error | ZinnHubDirectPublishOrder | None:
    """The state and live URL of a Zinn Hub® direct-publish order.

     `live_url` is set once the vendor has published and our link check passed (`state=live`). Same
    `X-Partner-Key` as the order post.

    Args:
        order_id (str):
        x_partner_key (str):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ZinnHubDirectPublishOrder
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            x_partner_key=x_partner_key,
        )
    ).parsed
