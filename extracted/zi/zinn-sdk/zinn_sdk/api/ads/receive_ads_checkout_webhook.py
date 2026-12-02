from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_checkout_webhook_error import AdsCheckoutWebhookError
from ...models.receive_ads_checkout_webhook_body import ReceiveAdsCheckoutWebhookBody
from ...models.receive_ads_checkout_webhook_response_200 import ReceiveAdsCheckoutWebhookResponse200
from ...types import Response


def _get_kwargs(
    source_id: UUID,
    *,
    body: ReceiveAdsCheckoutWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/ads-checkout/{source_id}".format(
            source_id=quote(str(source_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveAdsCheckoutWebhookResponse200.from_dict(response.json())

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
) -> Response[AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsCheckoutWebhookBody,
) -> Response[AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200]:
    """A checkout provider's signed delivery (Stripe, Paddle, Freemius).

     Unauthenticated: the provider's signature over the raw body is the authentication (Stripe `Stripe-
    Signature`, Paddle `Paddle-Signature`, Freemius `X-Signature`), verified with the source's secret
    from Vault. Sales and trials become outcomes (idempotent per the provider's id, which is also the
    upload's transaction id); refunds mark the sale refunded; events of the other mode (test vs live)
    and types not acted on answer 200. New outcomes start the server-side push to the ad network within
    about two minutes. `404` unknown or switched-off source, `400` missing or bad signature, `413` body
    over 1 MiB, `503` the secret could not be read (retry).

    Args:
        source_id (UUID):
        body (ReceiveAdsCheckoutWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200]
    """

    kwargs = _get_kwargs(
        source_id=source_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsCheckoutWebhookBody,
) -> AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200 | None:
    """A checkout provider's signed delivery (Stripe, Paddle, Freemius).

     Unauthenticated: the provider's signature over the raw body is the authentication (Stripe `Stripe-
    Signature`, Paddle `Paddle-Signature`, Freemius `X-Signature`), verified with the source's secret
    from Vault. Sales and trials become outcomes (idempotent per the provider's id, which is also the
    upload's transaction id); refunds mark the sale refunded; events of the other mode (test vs live)
    and types not acted on answer 200. New outcomes start the server-side push to the ad network within
    about two minutes. `404` unknown or switched-off source, `400` missing or bad signature, `413` body
    over 1 MiB, `503` the secret could not be read (retry).

    Args:
        source_id (UUID):
        body (ReceiveAdsCheckoutWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200
    """

    return sync_detailed(
        source_id=source_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsCheckoutWebhookBody,
) -> Response[AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200]:
    """A checkout provider's signed delivery (Stripe, Paddle, Freemius).

     Unauthenticated: the provider's signature over the raw body is the authentication (Stripe `Stripe-
    Signature`, Paddle `Paddle-Signature`, Freemius `X-Signature`), verified with the source's secret
    from Vault. Sales and trials become outcomes (idempotent per the provider's id, which is also the
    upload's transaction id); refunds mark the sale refunded; events of the other mode (test vs live)
    and types not acted on answer 200. New outcomes start the server-side push to the ad network within
    about two minutes. `404` unknown or switched-off source, `400` missing or bad signature, `413` body
    over 1 MiB, `503` the secret could not be read (retry).

    Args:
        source_id (UUID):
        body (ReceiveAdsCheckoutWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200]
    """

    kwargs = _get_kwargs(
        source_id=source_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    source_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveAdsCheckoutWebhookBody,
) -> AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200 | None:
    """A checkout provider's signed delivery (Stripe, Paddle, Freemius).

     Unauthenticated: the provider's signature over the raw body is the authentication (Stripe `Stripe-
    Signature`, Paddle `Paddle-Signature`, Freemius `X-Signature`), verified with the source's secret
    from Vault. Sales and trials become outcomes (idempotent per the provider's id, which is also the
    upload's transaction id); refunds mark the sale refunded; events of the other mode (test vs live)
    and types not acted on answer 200. New outcomes start the server-side push to the ad network within
    about two minutes. `404` unknown or switched-off source, `400` missing or bad signature, `413` body
    over 1 MiB, `503` the secret could not be read (retry).

    Args:
        source_id (UUID):
        body (ReceiveAdsCheckoutWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCheckoutWebhookError | ReceiveAdsCheckoutWebhookResponse200
    """

    return (
        await asyncio_detailed(
            source_id=source_id,
            client=client,
            body=body,
        )
    ).parsed
