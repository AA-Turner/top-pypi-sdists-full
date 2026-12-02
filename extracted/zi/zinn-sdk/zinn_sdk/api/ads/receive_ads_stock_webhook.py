from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_checkout_webhook_error import AdsCheckoutWebhookError
from ...models.receive_ads_stock_webhook_body import ReceiveAdsStockWebhookBody
from ...models.receive_ads_stock_webhook_response_200 import ReceiveAdsStockWebhookResponse200
from ...types import Response


def _get_kwargs(
    store_id: UUID,
    *,
    body: ReceiveAdsStockWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/ads-stock/{store_id}".format(
            store_id=quote(str(store_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveAdsStockWebhookResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = AdsCheckoutWebhookError.from_dict(response.json())

        return response_400

    if response.status_code == 404:
        response_404 = AdsCheckoutWebhookError.from_dict(response.json())

        return response_404

    if response.status_code == 413:
        response_413 = AdsCheckoutWebhookError.from_dict(response.json())

        return response_413

    if response.status_code == 503:
        response_503 = AdsCheckoutWebhookError.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsStockWebhookBody,
) -> Response[AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200]:
    """A WooCommerce "Product updated" delivery for the out-of-stock pause (za-N2).

     Unauthenticated: WooCommerce's `X-WC-Webhook-Signature` (base64 HMAC-SHA256 of the raw body) is the
    authentication, verified with the shop's derived secret before the body is read. A product whose
    `stock_status` flips to `outofstock` starts its pause after the customer's hold; back to `instock`
    or `onbackorder` starts its resume. A product link on another host, a body without stock, or an
    unchanged stock answers 200 and does nothing; a signed body whose `date_modified_gmt` is older than
    the newest already seen for the product is a replay and answers 200 (`stale`) without changing
    anything. WooCommerce's unsigned set-up ping (`webhook_id=N`) answers 200 and writes nothing; nor
    does a refused signature. `404` unknown or switched-off shop, `400` missing or bad signature, `413`
    body over 1 MB, `503` the engine key is unavailable (retry).

    Args:
        store_id (UUID):
        body (ReceiveAdsStockWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200]
    """

    kwargs = _get_kwargs(
        store_id=store_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsStockWebhookBody,
) -> AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200 | None:
    """A WooCommerce "Product updated" delivery for the out-of-stock pause (za-N2).

     Unauthenticated: WooCommerce's `X-WC-Webhook-Signature` (base64 HMAC-SHA256 of the raw body) is the
    authentication, verified with the shop's derived secret before the body is read. A product whose
    `stock_status` flips to `outofstock` starts its pause after the customer's hold; back to `instock`
    or `onbackorder` starts its resume. A product link on another host, a body without stock, or an
    unchanged stock answers 200 and does nothing; a signed body whose `date_modified_gmt` is older than
    the newest already seen for the product is a replay and answers 200 (`stale`) without changing
    anything. WooCommerce's unsigned set-up ping (`webhook_id=N`) answers 200 and writes nothing; nor
    does a refused signature. `404` unknown or switched-off shop, `400` missing or bad signature, `413`
    body over 1 MB, `503` the engine key is unavailable (retry).

    Args:
        store_id (UUID):
        body (ReceiveAdsStockWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200
    """

    return sync_detailed(
        store_id=store_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsStockWebhookBody,
) -> Response[AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200]:
    """A WooCommerce "Product updated" delivery for the out-of-stock pause (za-N2).

     Unauthenticated: WooCommerce's `X-WC-Webhook-Signature` (base64 HMAC-SHA256 of the raw body) is the
    authentication, verified with the shop's derived secret before the body is read. A product whose
    `stock_status` flips to `outofstock` starts its pause after the customer's hold; back to `instock`
    or `onbackorder` starts its resume. A product link on another host, a body without stock, or an
    unchanged stock answers 200 and does nothing; a signed body whose `date_modified_gmt` is older than
    the newest already seen for the product is a replay and answers 200 (`stale`) without changing
    anything. WooCommerce's unsigned set-up ping (`webhook_id=N`) answers 200 and writes nothing; nor
    does a refused signature. `404` unknown or switched-off shop, `400` missing or bad signature, `413`
    body over 1 MB, `503` the engine key is unavailable (retry).

    Args:
        store_id (UUID):
        body (ReceiveAdsStockWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200]
    """

    kwargs = _get_kwargs(
        store_id=store_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    store_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsStockWebhookBody,
) -> AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200 | None:
    """A WooCommerce "Product updated" delivery for the out-of-stock pause (za-N2).

     Unauthenticated: WooCommerce's `X-WC-Webhook-Signature` (base64 HMAC-SHA256 of the raw body) is the
    authentication, verified with the shop's derived secret before the body is read. A product whose
    `stock_status` flips to `outofstock` starts its pause after the customer's hold; back to `instock`
    or `onbackorder` starts its resume. A product link on another host, a body without stock, or an
    unchanged stock answers 200 and does nothing; a signed body whose `date_modified_gmt` is older than
    the newest already seen for the product is a replay and answers 200 (`stale`) without changing
    anything. WooCommerce's unsigned set-up ping (`webhook_id=N`) answers 200 and writes nothing; nor
    does a refused signature. `404` unknown or switched-off shop, `400` missing or bad signature, `413`
    body over 1 MB, `503` the engine key is unavailable (retry).

    Args:
        store_id (UUID):
        body (ReceiveAdsStockWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutWebhookError | ReceiveAdsStockWebhookResponse200
    """

    return (
        await asyncio_detailed(
            store_id=store_id,
            client=client,
            body=body,
        )
    ).parsed
