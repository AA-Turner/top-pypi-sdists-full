from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.dispute_partner_seo_autopilot_order_body import DisputePartnerSeoAutopilotOrderBody
from ...models.error import Error
from ...models.partner_seo_autopilot_order import PartnerSeoAutopilotOrder
from ...types import Response


def _get_kwargs(
    external_id: str,
    order_id: UUID,
    *,
    body: DisputePartnerSeoAutopilotOrderBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/customers/{external_id}/seo-autopilot-orders/{order_id}/dispute".format(
            external_id=quote(str(external_id), safe=""),
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerSeoAutopilotOrder | None:
    if response.status_code == 201:
        response_201 = PartnerSeoAutopilotOrder.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 404:
        response_404 = Error.from_dict(response.json())

        return response_404

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | PartnerSeoAutopilotOrder]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DisputePartnerSeoAutopilotOrderBody,
) -> Response[Error | PartnerSeoAutopilotOrder]:
    """Dispute a delivered or held SEO add-on order (staff review it).

     You refund your own buyer in your own credit; we never move money. Our staff are alerted and review
    the dispute: accepted gives a credit that comes off your next statement (same currency, at most the
    billed amount less earlier credits on the order); rejected sets `dispute.status_reason`. One open
    dispute per order; the window is 90 days from the order. Announced on the feed as
    `seo_order.dispute_opened` and, once decided, `seo_order.dispute_resolved`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):
        body (DisputePartnerSeoAutopilotOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DisputePartnerSeoAutopilotOrderBody,
) -> Error | PartnerSeoAutopilotOrder | None:
    """Dispute a delivered or held SEO add-on order (staff review it).

     You refund your own buyer in your own credit; we never move money. Our staff are alerted and review
    the dispute: accepted gives a credit that comes off your next statement (same currency, at most the
    billed amount less earlier credits on the order); rejected sets `dispute.status_reason`. One open
    dispute per order; the window is 90 days from the order. Announced on the feed as
    `seo_order.dispute_opened` and, once decided, `seo_order.dispute_resolved`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):
        body (DisputePartnerSeoAutopilotOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder
    """

    return sync_detailed(
        external_id=external_id,
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DisputePartnerSeoAutopilotOrderBody,
) -> Response[Error | PartnerSeoAutopilotOrder]:
    """Dispute a delivered or held SEO add-on order (staff review it).

     You refund your own buyer in your own credit; we never move money. Our staff are alerted and review
    the dispute: accepted gives a credit that comes off your next statement (same currency, at most the
    billed amount less earlier credits on the order); rejected sets `dispute.status_reason`. One open
    dispute per order; the window is 90 days from the order. Announced on the feed as
    `seo_order.dispute_opened` and, once decided, `seo_order.dispute_resolved`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):
        body (DisputePartnerSeoAutopilotOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerSeoAutopilotOrder]
    """

    kwargs = _get_kwargs(
        external_id=external_id,
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    external_id: str,
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: DisputePartnerSeoAutopilotOrderBody,
) -> Error | PartnerSeoAutopilotOrder | None:
    """Dispute a delivered or held SEO add-on order (staff review it).

     You refund your own buyer in your own credit; we never move money. Our staff are alerted and review
    the dispute: accepted gives a credit that comes off your next statement (same currency, at most the
    billed amount less earlier credits on the order); rejected sets `dispute.status_reason`. One open
    dispute per order; the window is 90 days from the order. Announced on the feed as
    `seo_order.dispute_opened` and, once decided, `seo_order.dispute_resolved`. Requires
    `partner.seo_autopilot`.

    Args:
        external_id (str):
        order_id (UUID):
        body (DisputePartnerSeoAutopilotOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerSeoAutopilotOrder
    """

    return (
        await asyncio_detailed(
            external_id=external_id,
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
