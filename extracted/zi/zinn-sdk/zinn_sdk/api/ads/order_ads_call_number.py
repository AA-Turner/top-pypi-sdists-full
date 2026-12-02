from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_call_number import AdsCallNumber
from ...models.error import Error
from ...models.order_ads_call_number_body import OrderAdsCallNumberBody
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    *,
    body: OrderAdsCallNumberBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/call-numbers".format(
            connection_id=quote(str(connection_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsCallNumber | Error | None:
    if response.status_code == 201:
        response_201 = AdsCallNumber.from_dict(response.json())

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
) -> Response[AdsCallNumber | Error]:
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
    body: OrderAdsCallNumberBody,
) -> Response[AdsCallNumber | Error]:
    """Buy one tracking number that forwards to the customer's own number (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_ordered` (no phone number in its metadata). The
    price is the voice vendor's own answer for that number, re-read now, times the platform margin; the
    first charge (the vendor's upfront fee plus the first month, both taken by the vendor at purchase)
    is taken from the org's prepaid Zinn® credit BEFORE the order and returned if the vendor refuses it.
    Refused (422) when call tracking is not open (`callNotOpen`), the CRM source `telnyx` is not set up
    (`callNoSource`), the forward-to number is not a United States number or is one of our own tracking
    numbers (a call loop, `callForwardToNotOffered`), the account holds its cap (`callTooMany`), the
    account is not in good standing (`callAccountOnHold`), the credit is short (`callNoCredit`), the
    only credit left is AI Hosting plan-included credit, which pays for AI Hosting only
    (`callPlanCreditsOnly`, 402), the number was taken (`callNumberGone`) or its price is no longer the
    `first_month_usd_micros` the customer was shown (`callPriceChanged`, nothing charged). An order the
    vendor has not finished yet leaves the number `ordering` and starts the account's number sweep at
    once (retried until it completes); a vendor that does not answer the order leaves it `ordering` too:
    it is found by its reference, or refunded.

    Args:
        connection_id (UUID):
        body (OrderAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumber | Error]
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
    body: OrderAdsCallNumberBody,
) -> AdsCallNumber | Error | None:
    """Buy one tracking number that forwards to the customer's own number (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_ordered` (no phone number in its metadata). The
    price is the voice vendor's own answer for that number, re-read now, times the platform margin; the
    first charge (the vendor's upfront fee plus the first month, both taken by the vendor at purchase)
    is taken from the org's prepaid Zinn® credit BEFORE the order and returned if the vendor refuses it.
    Refused (422) when call tracking is not open (`callNotOpen`), the CRM source `telnyx` is not set up
    (`callNoSource`), the forward-to number is not a United States number or is one of our own tracking
    numbers (a call loop, `callForwardToNotOffered`), the account holds its cap (`callTooMany`), the
    account is not in good standing (`callAccountOnHold`), the credit is short (`callNoCredit`), the
    only credit left is AI Hosting plan-included credit, which pays for AI Hosting only
    (`callPlanCreditsOnly`, 402), the number was taken (`callNumberGone`) or its price is no longer the
    `first_month_usd_micros` the customer was shown (`callPriceChanged`, nothing charged). An order the
    vendor has not finished yet leaves the number `ordering` and starts the account's number sweep at
    once (retried until it completes); a vendor that does not answer the order leaves it `ordering` too:
    it is found by its reference, or refunded.

    Args:
        connection_id (UUID):
        body (OrderAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumber | Error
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
    body: OrderAdsCallNumberBody,
) -> Response[AdsCallNumber | Error]:
    """Buy one tracking number that forwards to the customer's own number (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_ordered` (no phone number in its metadata). The
    price is the voice vendor's own answer for that number, re-read now, times the platform margin; the
    first charge (the vendor's upfront fee plus the first month, both taken by the vendor at purchase)
    is taken from the org's prepaid Zinn® credit BEFORE the order and returned if the vendor refuses it.
    Refused (422) when call tracking is not open (`callNotOpen`), the CRM source `telnyx` is not set up
    (`callNoSource`), the forward-to number is not a United States number or is one of our own tracking
    numbers (a call loop, `callForwardToNotOffered`), the account holds its cap (`callTooMany`), the
    account is not in good standing (`callAccountOnHold`), the credit is short (`callNoCredit`), the
    only credit left is AI Hosting plan-included credit, which pays for AI Hosting only
    (`callPlanCreditsOnly`, 402), the number was taken (`callNumberGone`) or its price is no longer the
    `first_month_usd_micros` the customer was shown (`callPriceChanged`, nothing charged). An order the
    vendor has not finished yet leaves the number `ordering` and starts the account's number sweep at
    once (retried until it completes); a vendor that does not answer the order leaves it `ordering` too:
    it is found by its reference, or refunded.

    Args:
        connection_id (UUID):
        body (OrderAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsCallNumber | Error]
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
    body: OrderAdsCallNumberBody,
) -> AdsCallNumber | Error | None:
    """Buy one tracking number that forwards to the customer's own number (za-160).

     Gated on `ads.manage`; audit action `ads.call_number_ordered` (no phone number in its metadata). The
    price is the voice vendor's own answer for that number, re-read now, times the platform margin; the
    first charge (the vendor's upfront fee plus the first month, both taken by the vendor at purchase)
    is taken from the org's prepaid Zinn® credit BEFORE the order and returned if the vendor refuses it.
    Refused (422) when call tracking is not open (`callNotOpen`), the CRM source `telnyx` is not set up
    (`callNoSource`), the forward-to number is not a United States number or is one of our own tracking
    numbers (a call loop, `callForwardToNotOffered`), the account holds its cap (`callTooMany`), the
    account is not in good standing (`callAccountOnHold`), the credit is short (`callNoCredit`), the
    only credit left is AI Hosting plan-included credit, which pays for AI Hosting only
    (`callPlanCreditsOnly`, 402), the number was taken (`callNumberGone`) or its price is no longer the
    `first_month_usd_micros` the customer was shown (`callPriceChanged`, nothing charged). An order the
    vendor has not finished yet leaves the number `ordering` and starts the account's number sweep at
    once (retried until it completes); a vendor that does not answer the order leaves it `ordering` too:
    it is found by its reference, or refunded.

    Args:
        connection_id (UUID):
        body (OrderAdsCallNumberBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsCallNumber | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            client=client,
            body=body,
        )
    ).parsed
