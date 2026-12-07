from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.receive_shopify_store_webhook_body import ReceiveShopifyStoreWebhookBody
from ...models.receive_shopify_store_webhook_response_200 import ReceiveShopifyStoreWebhookResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveShopifyStoreWebhookBody,
    x_shopify_hmac_sha_256: str,
    x_shopify_topic: str,
    x_shopify_shop_domain: str,
    x_shopify_webhook_id: str,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    headers["X-Shopify-Hmac-Sha256"] = str(x_shopify_hmac_sha_256)

    headers["X-Shopify-Topic"] = str(x_shopify_topic)

    headers["X-Shopify-Shop-Domain"] = str(x_shopify_shop_domain)

    headers["X-Shopify-Webhook-Id"] = str(x_shopify_webhook_id)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/store-connect/shopify/webhooks",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ReceiveShopifyStoreWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveShopifyStoreWebhookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ReceiveShopifyStoreWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveShopifyStoreWebhookBody,
    x_shopify_hmac_sha_256: str,
    x_shopify_topic: str,
    x_shopify_shop_domain: str,
    x_shopify_webhook_id: str,
) -> Response[Error | ReceiveShopifyStoreWebhookResponse200]:
    """Every Shopify webhook for a connected store (HMAC-verified, idempotent).

     ⛔ **No session**: server to server from Shopify. `X-Shopify-Hmac-Sha256` must be the base64 HMAC-
    SHA256 of the RAW body under the app secret, else 401. The event key is `shopify:<X-Shopify-Webhook-
    Id>`, so Shopify's retries insert nothing. `orders/create` → `order_placed` (ends cart flows),
    `orders/paid` → `payment_confirmed` (post-purchase flows), `checkouts/update` with an e-mail and no
    `completed_at` → `cart_abandoned`, `customers/create` → `customer_subscribed` (a contact only when
    the customer's `email_marketing_consent.state` is `subscribed`), `app/uninstalled` → the connection
    is revoked and its token deleted. The privacy topics (`customers/data_request`, `customers/redact`,
    `shop/redact`) answer 200. An unknown or disconnected shop answers 200 and records nothing. 503 when
    the flow engine is down: the row stays PENDING and Shopify's retry starts it.

    Args:
        x_shopify_hmac_sha_256 (str):
        x_shopify_topic (str):
        x_shopify_shop_domain (str):
        x_shopify_webhook_id (str):
        body (ReceiveShopifyStoreWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReceiveShopifyStoreWebhookResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_shopify_hmac_sha_256=x_shopify_hmac_sha_256,
        x_shopify_topic=x_shopify_topic,
        x_shopify_shop_domain=x_shopify_shop_domain,
        x_shopify_webhook_id=x_shopify_webhook_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveShopifyStoreWebhookBody,
    x_shopify_hmac_sha_256: str,
    x_shopify_topic: str,
    x_shopify_shop_domain: str,
    x_shopify_webhook_id: str,
) -> Error | ReceiveShopifyStoreWebhookResponse200 | None:
    """Every Shopify webhook for a connected store (HMAC-verified, idempotent).

     ⛔ **No session**: server to server from Shopify. `X-Shopify-Hmac-Sha256` must be the base64 HMAC-
    SHA256 of the RAW body under the app secret, else 401. The event key is `shopify:<X-Shopify-Webhook-
    Id>`, so Shopify's retries insert nothing. `orders/create` → `order_placed` (ends cart flows),
    `orders/paid` → `payment_confirmed` (post-purchase flows), `checkouts/update` with an e-mail and no
    `completed_at` → `cart_abandoned`, `customers/create` → `customer_subscribed` (a contact only when
    the customer's `email_marketing_consent.state` is `subscribed`), `app/uninstalled` → the connection
    is revoked and its token deleted. The privacy topics (`customers/data_request`, `customers/redact`,
    `shop/redact`) answer 200. An unknown or disconnected shop answers 200 and records nothing. 503 when
    the flow engine is down: the row stays PENDING and Shopify's retry starts it.

    Args:
        x_shopify_hmac_sha_256 (str):
        x_shopify_topic (str):
        x_shopify_shop_domain (str):
        x_shopify_webhook_id (str):
        body (ReceiveShopifyStoreWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReceiveShopifyStoreWebhookResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
        x_shopify_hmac_sha_256=x_shopify_hmac_sha_256,
        x_shopify_topic=x_shopify_topic,
        x_shopify_shop_domain=x_shopify_shop_domain,
        x_shopify_webhook_id=x_shopify_webhook_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveShopifyStoreWebhookBody,
    x_shopify_hmac_sha_256: str,
    x_shopify_topic: str,
    x_shopify_shop_domain: str,
    x_shopify_webhook_id: str,
) -> Response[Error | ReceiveShopifyStoreWebhookResponse200]:
    """Every Shopify webhook for a connected store (HMAC-verified, idempotent).

     ⛔ **No session**: server to server from Shopify. `X-Shopify-Hmac-Sha256` must be the base64 HMAC-
    SHA256 of the RAW body under the app secret, else 401. The event key is `shopify:<X-Shopify-Webhook-
    Id>`, so Shopify's retries insert nothing. `orders/create` → `order_placed` (ends cart flows),
    `orders/paid` → `payment_confirmed` (post-purchase flows), `checkouts/update` with an e-mail and no
    `completed_at` → `cart_abandoned`, `customers/create` → `customer_subscribed` (a contact only when
    the customer's `email_marketing_consent.state` is `subscribed`), `app/uninstalled` → the connection
    is revoked and its token deleted. The privacy topics (`customers/data_request`, `customers/redact`,
    `shop/redact`) answer 200. An unknown or disconnected shop answers 200 and records nothing. 503 when
    the flow engine is down: the row stays PENDING and Shopify's retry starts it.

    Args:
        x_shopify_hmac_sha_256 (str):
        x_shopify_topic (str):
        x_shopify_shop_domain (str):
        x_shopify_webhook_id (str):
        body (ReceiveShopifyStoreWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ReceiveShopifyStoreWebhookResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
        x_shopify_hmac_sha_256=x_shopify_hmac_sha_256,
        x_shopify_topic=x_shopify_topic,
        x_shopify_shop_domain=x_shopify_shop_domain,
        x_shopify_webhook_id=x_shopify_webhook_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveShopifyStoreWebhookBody,
    x_shopify_hmac_sha_256: str,
    x_shopify_topic: str,
    x_shopify_shop_domain: str,
    x_shopify_webhook_id: str,
) -> Error | ReceiveShopifyStoreWebhookResponse200 | None:
    """Every Shopify webhook for a connected store (HMAC-verified, idempotent).

     ⛔ **No session**: server to server from Shopify. `X-Shopify-Hmac-Sha256` must be the base64 HMAC-
    SHA256 of the RAW body under the app secret, else 401. The event key is `shopify:<X-Shopify-Webhook-
    Id>`, so Shopify's retries insert nothing. `orders/create` → `order_placed` (ends cart flows),
    `orders/paid` → `payment_confirmed` (post-purchase flows), `checkouts/update` with an e-mail and no
    `completed_at` → `cart_abandoned`, `customers/create` → `customer_subscribed` (a contact only when
    the customer's `email_marketing_consent.state` is `subscribed`), `app/uninstalled` → the connection
    is revoked and its token deleted. The privacy topics (`customers/data_request`, `customers/redact`,
    `shop/redact`) answer 200. An unknown or disconnected shop answers 200 and records nothing. 503 when
    the flow engine is down: the row stays PENDING and Shopify's retry starts it.

    Args:
        x_shopify_hmac_sha_256 (str):
        x_shopify_topic (str):
        x_shopify_shop_domain (str):
        x_shopify_webhook_id (str):
        body (ReceiveShopifyStoreWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ReceiveShopifyStoreWebhookResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            x_shopify_hmac_sha_256=x_shopify_hmac_sha_256,
            x_shopify_topic=x_shopify_topic,
            x_shopify_shop_domain=x_shopify_shop_domain,
            x_shopify_webhook_id=x_shopify_webhook_id,
        )
    ).parsed
