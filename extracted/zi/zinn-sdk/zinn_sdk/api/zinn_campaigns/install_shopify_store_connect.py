from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_shopify_store_connect_body import InstallShopifyStoreConnectBody
from ...models.install_shopify_store_connect_response_201 import InstallShopifyStoreConnectResponse201
from ...types import Response


def _get_kwargs(
    *,
    body: InstallShopifyStoreConnectBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/shopify/install",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | InstallShopifyStoreConnectResponse201 | None:
    if response.status_code == 201:
        response_201 = InstallShopifyStoreConnectResponse201.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | InstallShopifyStoreConnectResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InstallShopifyStoreConnectBody,
) -> Response[Error | InstallShopifyStoreConnectResponse201]:
    """Start connecting a Shopify store to Zinn® Campaigns (ANS-117 slice 4).

     Needs `email_marketing.manage` in `org_id` (or the only org the member manages). `shop` is the
    store's `*.myshopify.com` host (or the part before it). Keeps a single-use, ten-minute state row
    binding the shop to the org and answers the Shopify approval URL (scopes
    `read_orders,read_customers`, offline token); the dashboard sends the browser there. 422
    `shopInvalid` for an address that is not a Shopify store; 503 `shopifyUnavailable` when the house
    Shopify app credential cannot be read. Audit action `store_connect.shopify_install`.

    Args:
        body (InstallShopifyStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallShopifyStoreConnectResponse201]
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
    body: InstallShopifyStoreConnectBody,
) -> Error | InstallShopifyStoreConnectResponse201 | None:
    """Start connecting a Shopify store to Zinn® Campaigns (ANS-117 slice 4).

     Needs `email_marketing.manage` in `org_id` (or the only org the member manages). `shop` is the
    store's `*.myshopify.com` host (or the part before it). Keeps a single-use, ten-minute state row
    binding the shop to the org and answers the Shopify approval URL (scopes
    `read_orders,read_customers`, offline token); the dashboard sends the browser there. 422
    `shopInvalid` for an address that is not a Shopify store; 503 `shopifyUnavailable` when the house
    Shopify app credential cannot be read. Audit action `store_connect.shopify_install`.

    Args:
        body (InstallShopifyStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallShopifyStoreConnectResponse201
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: InstallShopifyStoreConnectBody,
) -> Response[Error | InstallShopifyStoreConnectResponse201]:
    """Start connecting a Shopify store to Zinn® Campaigns (ANS-117 slice 4).

     Needs `email_marketing.manage` in `org_id` (or the only org the member manages). `shop` is the
    store's `*.myshopify.com` host (or the part before it). Keeps a single-use, ten-minute state row
    binding the shop to the org and answers the Shopify approval URL (scopes
    `read_orders,read_customers`, offline token); the dashboard sends the browser there. 422
    `shopInvalid` for an address that is not a Shopify store; 503 `shopifyUnavailable` when the house
    Shopify app credential cannot be read. Audit action `store_connect.shopify_install`.

    Args:
        body (InstallShopifyStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | InstallShopifyStoreConnectResponse201]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: InstallShopifyStoreConnectBody,
) -> Error | InstallShopifyStoreConnectResponse201 | None:
    """Start connecting a Shopify store to Zinn® Campaigns (ANS-117 slice 4).

     Needs `email_marketing.manage` in `org_id` (or the only org the member manages). `shop` is the
    store's `*.myshopify.com` host (or the part before it). Keeps a single-use, ten-minute state row
    binding the shop to the org and answers the Shopify approval URL (scopes
    `read_orders,read_customers`, offline token); the dashboard sends the browser there. 422
    `shopInvalid` for an address that is not a Shopify store; 503 `shopifyUnavailable` when the house
    Shopify app credential cannot be read. Audit action `store_connect.shopify_install`.

    Args:
        body (InstallShopifyStoreConnectBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | InstallShopifyStoreConnectResponse201
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
