from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.test_settle_partner_order_body import TestSettlePartnerOrderBody
from ...models.test_settle_partner_order_response_200 import TestSettlePartnerOrderResponse200
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: TestSettlePartnerOrderBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/partner-orders/{order_id}/test-settle".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | TestSettlePartnerOrderResponse200 | None:
    if response.status_code == 200:
        response_200 = TestSettlePartnerOrderResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | TestSettlePartnerOrderResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSettlePartnerOrderBody,
) -> Response[Error | TestSettlePartnerOrderResponse200]:
    """Settle a partner's TEST order at $0 so provisioning can be proved (staff, audited).

     Re-prices ONE unpaid order a partner placed for its **test customer**
    (`PartnerCustomer.test_customer`) to zero — each line discounted by its full price, tax zeroed — and
    settles it through the same payment function the hosted pay page calls, whose zero-total branch
    never reaches a gateway (and is additionally run wallet-only, so a non-zero remainder would be
    declined, never charged). The same fulfilment then runs: the site is created, or each add-on is
    purchased for its site and delivered. Refusals carry `details[0].code`: `not_found` (404),
    `not_a_partner_order`, `not_a_test_customer`, `has_real_payments` (the org has ever paid live
    money), `line_not_settleable` (a domain line, or an add-on a supplier bills us for),
    `not_pending_payment`. An order already settled at $0 is returned as it stands. Audit-logged as
    `order.test_settled` with the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        order_id (UUID):
        body (TestSettlePartnerOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestSettlePartnerOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSettlePartnerOrderBody,
) -> Error | TestSettlePartnerOrderResponse200 | None:
    """Settle a partner's TEST order at $0 so provisioning can be proved (staff, audited).

     Re-prices ONE unpaid order a partner placed for its **test customer**
    (`PartnerCustomer.test_customer`) to zero — each line discounted by its full price, tax zeroed — and
    settles it through the same payment function the hosted pay page calls, whose zero-total branch
    never reaches a gateway (and is additionally run wallet-only, so a non-zero remainder would be
    declined, never charged). The same fulfilment then runs: the site is created, or each add-on is
    purchased for its site and delivered. Refusals carry `details[0].code`: `not_found` (404),
    `not_a_partner_order`, `not_a_test_customer`, `has_real_payments` (the org has ever paid live
    money), `line_not_settleable` (a domain line, or an add-on a supplier bills us for),
    `not_pending_payment`. An order already settled at $0 is returned as it stands. Audit-logged as
    `order.test_settled` with the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        order_id (UUID):
        body (TestSettlePartnerOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestSettlePartnerOrderResponse200
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSettlePartnerOrderBody,
) -> Response[Error | TestSettlePartnerOrderResponse200]:
    """Settle a partner's TEST order at $0 so provisioning can be proved (staff, audited).

     Re-prices ONE unpaid order a partner placed for its **test customer**
    (`PartnerCustomer.test_customer`) to zero — each line discounted by its full price, tax zeroed — and
    settles it through the same payment function the hosted pay page calls, whose zero-total branch
    never reaches a gateway (and is additionally run wallet-only, so a non-zero remainder would be
    declined, never charged). The same fulfilment then runs: the site is created, or each add-on is
    purchased for its site and delivered. Refusals carry `details[0].code`: `not_found` (404),
    `not_a_partner_order`, `not_a_test_customer`, `has_real_payments` (the org has ever paid live
    money), `line_not_settleable` (a domain line, or an add-on a supplier bills us for),
    `not_pending_payment`. An order already settled at $0 is returned as it stands. Audit-logged as
    `order.test_settled` with the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        order_id (UUID):
        body (TestSettlePartnerOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | TestSettlePartnerOrderResponse200]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: TestSettlePartnerOrderBody,
) -> Error | TestSettlePartnerOrderResponse200 | None:
    """Settle a partner's TEST order at $0 so provisioning can be proved (staff, audited).

     Re-prices ONE unpaid order a partner placed for its **test customer**
    (`PartnerCustomer.test_customer`) to zero — each line discounted by its full price, tax zeroed — and
    settles it through the same payment function the hosted pay page calls, whose zero-total branch
    never reaches a gateway (and is additionally run wallet-only, so a non-zero remainder would be
    declined, never charged). The same fulfilment then runs: the site is created, or each add-on is
    purchased for its site and delivered. Refusals carry `details[0].code`: `not_found` (404),
    `not_a_partner_order`, `not_a_test_customer`, `has_real_payments` (the org has ever paid live
    money), `line_not_settleable` (a domain line, or an add-on a supplier bills us for),
    `not_pending_payment`. An order already settled at $0 is returned as it stands. Audit-logged as
    `order.test_settled` with the reason. Requires staff + `billing.entitlement.manage`.

    Args:
        order_id (UUID):
        body (TestSettlePartnerOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | TestSettlePartnerOrderResponse200
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
            body=body,
        )
    ).parsed
