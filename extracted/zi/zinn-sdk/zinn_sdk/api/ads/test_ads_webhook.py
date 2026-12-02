from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.test_ads_webhook_body import TestAdsWebhookBody
from ...models.test_ads_webhook_response_202 import TestAdsWebhookResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: TestAdsWebhookBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/webhooks/{connection_id}/test".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TestAdsWebhookResponse202 | None:
    if response.status_code == 202:
        response_202 = TestAdsWebhookResponse202.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | TestAdsWebhookResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestAdsWebhookBody,
) -> Response[Error | TestAdsWebhookResponse202]:
    """Send one signed example of a Zinn® Ads event to a webhook endpoint (za-192).

     Gated on `ads.manage`; audit action `ads.webhook_test`. Queues one example `event` (marked `"test":
    true`, ids all zero) to the endpoint; the delivery sweep sends it within a minute, signed exactly
    like a real event, and it appears in the endpoint's delivery log. A `422`
    `refusal.adsconnect.webhookBadEvent` for an unknown event and
    `refusal.adsconnect.webhookNotVerified` for an endpoint not verified yet (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (TestAdsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestAdsWebhookResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestAdsWebhookBody,
) -> Error | TestAdsWebhookResponse202 | None:
    """Send one signed example of a Zinn® Ads event to a webhook endpoint (za-192).

     Gated on `ads.manage`; audit action `ads.webhook_test`. Queues one example `event` (marked `"test":
    true`, ids all zero) to the endpoint; the delivery sweep sends it within a minute, signed exactly
    like a real event, and it appears in the endpoint's delivery log. A `422`
    `refusal.adsconnect.webhookBadEvent` for an unknown event and
    `refusal.adsconnect.webhookNotVerified` for an endpoint not verified yet (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (TestAdsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestAdsWebhookResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestAdsWebhookBody,
) -> Response[Error | TestAdsWebhookResponse202]:
    """Send one signed example of a Zinn® Ads event to a webhook endpoint (za-192).

     Gated on `ads.manage`; audit action `ads.webhook_test`. Queues one example `event` (marked `"test":
    true`, ids all zero) to the endpoint; the delivery sweep sends it within a minute, signed exactly
    like a real event, and it appears in the endpoint's delivery log. A `422`
    `refusal.adsconnect.webhookBadEvent` for an unknown event and
    `refusal.adsconnect.webhookNotVerified` for an endpoint not verified yet (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (TestAdsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestAdsWebhookResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestAdsWebhookBody,
) -> Error | TestAdsWebhookResponse202 | None:
    """Send one signed example of a Zinn® Ads event to a webhook endpoint (za-192).

     Gated on `ads.manage`; audit action `ads.webhook_test`. Queues one example `event` (marked `"test":
    true`, ids all zero) to the endpoint; the delivery sweep sends it within a minute, signed exactly
    like a real event, and it appears in the endpoint's delivery log. A `422`
    `refusal.adsconnect.webhookBadEvent` for an unknown event and
    `refusal.adsconnect.webhookNotVerified` for an endpoint not verified yet (FIX-REFUSED).

    Args:
        connection_id (UUID):
        body (TestAdsWebhookBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestAdsWebhookResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
