from http import HTTPStatus
from typing import Any, cast

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.receive_campaigns_telnyx_inbound_body import ReceiveCampaignsTelnyxInboundBody
from ...models.receive_campaigns_telnyx_inbound_response_200 import ReceiveCampaignsTelnyxInboundResponse200
from ...types import Response


def _get_kwargs(
    *,
    body: ReceiveCampaignsTelnyxInboundBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/webhooks/campaigns/telnyx",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Any | ReceiveCampaignsTelnyxInboundResponse200 | None:
    if response.status_code == 200:
        response_200 = ReceiveCampaignsTelnyxInboundResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = cast(Any, None)
        return response_400

    if response.status_code == 401:
        response_401 = cast(Any, None)
        return response_401

    if response.status_code == 503:
        response_503 = cast(Any, None)
        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Any | ReceiveCampaignsTelnyxInboundResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsTelnyxInboundBody,
) -> Response[Any | ReceiveCampaignsTelnyxInboundResponse200]:
    """Inbound SMS replies (STOP / START) and delivery receipts from our SMS vendor.

     **Unauthenticated by design**: the vendor's Ed25519 signature over `timestamp|raw body` (`telnyx-
    signature-ed25519`, `telnyx-timestamp`), checked with the public key held in the Campaigns settings,
    is the authentication — `401` when it does not verify or is older than five minutes, `503` while no
    key is configured (never accepted unverified). A `message.received` whose whole text is a STOP word
    opts the number out of SMS for every account holding it as a contact; START removes those reply opt-
    outs. A `message.finalized` records the delivery receipt (`delivered`, `failed` with the vendor's
    error code, or `unconfirmed`) on the paid message with that vendor id; an unknown status is left
    awaiting. Anything else is acknowledged and ignored. Redelivery is a no-op.

    Args:
        body (ReceiveCampaignsTelnyxInboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveCampaignsTelnyxInboundResponse200]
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
    body: ReceiveCampaignsTelnyxInboundBody,
) -> Any | ReceiveCampaignsTelnyxInboundResponse200 | None:
    """Inbound SMS replies (STOP / START) and delivery receipts from our SMS vendor.

     **Unauthenticated by design**: the vendor's Ed25519 signature over `timestamp|raw body` (`telnyx-
    signature-ed25519`, `telnyx-timestamp`), checked with the public key held in the Campaigns settings,
    is the authentication — `401` when it does not verify or is older than five minutes, `503` while no
    key is configured (never accepted unverified). A `message.received` whose whole text is a STOP word
    opts the number out of SMS for every account holding it as a contact; START removes those reply opt-
    outs. A `message.finalized` records the delivery receipt (`delivered`, `failed` with the vendor's
    error code, or `unconfirmed`) on the paid message with that vendor id; an unknown status is left
    awaiting. Anything else is acknowledged and ignored. Redelivery is a no-op.

    Args:
        body (ReceiveCampaignsTelnyxInboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveCampaignsTelnyxInboundResponse200
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsTelnyxInboundBody,
) -> Response[Any | ReceiveCampaignsTelnyxInboundResponse200]:
    """Inbound SMS replies (STOP / START) and delivery receipts from our SMS vendor.

     **Unauthenticated by design**: the vendor's Ed25519 signature over `timestamp|raw body` (`telnyx-
    signature-ed25519`, `telnyx-timestamp`), checked with the public key held in the Campaigns settings,
    is the authentication — `401` when it does not verify or is older than five minutes, `503` while no
    key is configured (never accepted unverified). A `message.received` whose whole text is a STOP word
    opts the number out of SMS for every account holding it as a contact; START removes those reply opt-
    outs. A `message.finalized` records the delivery receipt (`delivered`, `failed` with the vendor's
    error code, or `unconfirmed`) on the paid message with that vendor id; an unknown status is left
    awaiting. Anything else is acknowledged and ignored. Redelivery is a no-op.

    Args:
        body (ReceiveCampaignsTelnyxInboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Any | ReceiveCampaignsTelnyxInboundResponse200]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ReceiveCampaignsTelnyxInboundBody,
) -> Any | ReceiveCampaignsTelnyxInboundResponse200 | None:
    """Inbound SMS replies (STOP / START) and delivery receipts from our SMS vendor.

     **Unauthenticated by design**: the vendor's Ed25519 signature over `timestamp|raw body` (`telnyx-
    signature-ed25519`, `telnyx-timestamp`), checked with the public key held in the Campaigns settings,
    is the authentication — `401` when it does not verify or is older than five minutes, `503` while no
    key is configured (never accepted unverified). A `message.received` whose whole text is a STOP word
    opts the number out of SMS for every account holding it as a contact; START removes those reply opt-
    outs. A `message.finalized` records the delivery receipt (`delivered`, `failed` with the vendor's
    error code, or `unconfirmed`) on the paid message with that vendor id; an unknown status is left
    awaiting. Anything else is acknowledged and ignored. Redelivery is a no-op.

    Args:
        body (ReceiveCampaignsTelnyxInboundBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Any | ReceiveCampaignsTelnyxInboundResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
