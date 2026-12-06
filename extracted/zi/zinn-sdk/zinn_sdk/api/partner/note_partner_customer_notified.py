from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.partner_customer_notified import PartnerCustomerNotified
from ...models.partner_customer_notified_request import PartnerCustomerNotifiedRequest
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    line_id: UUID,
    *,
    body: PartnerCustomerNotifiedRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/partner/orders/{order_id}/lines/{line_id}/customer-notified".format(
            order_id=quote(str(order_id), safe=""),
            line_id=quote(str(line_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | PartnerCustomerNotified | None:
    if response.status_code == 200:
        response_200 = PartnerCustomerNotified.from_dict(response.json())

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
) -> Response[Error | PartnerCustomerNotified]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerNotifiedRequest,
) -> Response[Error | PartnerCustomerNotified]:
    """Report that you told your customer about a held order line.

     Call this after you have told **your own** customer that one of their order lines is on hold, in
    answer to `partner.order_fulfilment_failed`, `partner.domain_transfer_failed` or
    `partner.domain_registration_failed`. Requires `partner.domains`.

    Until you call it, our staff see only that **you** were told (the webhook was delivered), never that
    the customer was. Once it is recorded, the hold reads *"Customer told by partner at …"*.

    **It is a record, never an action.** Nothing is retried, released, refunded or cancelled: a held
    line stays held until we deliver it.

    **It is idempotent.** The first report is kept; a repeat returns `200` with what was first recorded,
    so a retry after a timeout is safe. A line that is not (or no longer) on hold is also a `200`, with
    `held: false` and nothing recorded.

    The tenancy fence is the one `cancelPartnerOrder` uses: an order in an org you do not reach, or a
    line that is not on that order, is a `404` carrying `details[].code = unknown_reference`; an order
    you did not place is a `422` carrying `not_yours`. A `sent_at` in the future, or an unknown
    `channel`, is a `422`. An order whose customer account no longer exists here is a `409` carrying
    `details[].code = account_gone`, and nothing is recorded.

    Args:
        order_id (UUID):
        line_id (UUID):
        body (PartnerCustomerNotifiedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerCustomerNotified]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerNotifiedRequest,
) -> Error | PartnerCustomerNotified | None:
    """Report that you told your customer about a held order line.

     Call this after you have told **your own** customer that one of their order lines is on hold, in
    answer to `partner.order_fulfilment_failed`, `partner.domain_transfer_failed` or
    `partner.domain_registration_failed`. Requires `partner.domains`.

    Until you call it, our staff see only that **you** were told (the webhook was delivered), never that
    the customer was. Once it is recorded, the hold reads *"Customer told by partner at …"*.

    **It is a record, never an action.** Nothing is retried, released, refunded or cancelled: a held
    line stays held until we deliver it.

    **It is idempotent.** The first report is kept; a repeat returns `200` with what was first recorded,
    so a retry after a timeout is safe. A line that is not (or no longer) on hold is also a `200`, with
    `held: false` and nothing recorded.

    The tenancy fence is the one `cancelPartnerOrder` uses: an order in an org you do not reach, or a
    line that is not on that order, is a `404` carrying `details[].code = unknown_reference`; an order
    you did not place is a `422` carrying `not_yours`. A `sent_at` in the future, or an unknown
    `channel`, is a `422`. An order whose customer account no longer exists here is a `409` carrying
    `details[].code = account_gone`, and nothing is recorded.

    Args:
        order_id (UUID):
        line_id (UUID):
        body (PartnerCustomerNotifiedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerCustomerNotified
    """

    return sync_detailed(
        order_id=order_id,
        line_id=line_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerNotifiedRequest,
) -> Response[Error | PartnerCustomerNotified]:
    """Report that you told your customer about a held order line.

     Call this after you have told **your own** customer that one of their order lines is on hold, in
    answer to `partner.order_fulfilment_failed`, `partner.domain_transfer_failed` or
    `partner.domain_registration_failed`. Requires `partner.domains`.

    Until you call it, our staff see only that **you** were told (the webhook was delivered), never that
    the customer was. Once it is recorded, the hold reads *"Customer told by partner at …"*.

    **It is a record, never an action.** Nothing is retried, released, refunded or cancelled: a held
    line stays held until we deliver it.

    **It is idempotent.** The first report is kept; a repeat returns `200` with what was first recorded,
    so a retry after a timeout is safe. A line that is not (or no longer) on hold is also a `200`, with
    `held: false` and nothing recorded.

    The tenancy fence is the one `cancelPartnerOrder` uses: an order in an org you do not reach, or a
    line that is not on that order, is a `404` carrying `details[].code = unknown_reference`; an order
    you did not place is a `422` carrying `not_yours`. A `sent_at` in the future, or an unknown
    `channel`, is a `422`. An order whose customer account no longer exists here is a `409` carrying
    `details[].code = account_gone`, and nothing is recorded.

    Args:
        order_id (UUID):
        line_id (UUID):
        body (PartnerCustomerNotifiedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | PartnerCustomerNotified]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
        line_id=line_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    line_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: PartnerCustomerNotifiedRequest,
) -> Error | PartnerCustomerNotified | None:
    """Report that you told your customer about a held order line.

     Call this after you have told **your own** customer that one of their order lines is on hold, in
    answer to `partner.order_fulfilment_failed`, `partner.domain_transfer_failed` or
    `partner.domain_registration_failed`. Requires `partner.domains`.

    Until you call it, our staff see only that **you** were told (the webhook was delivered), never that
    the customer was. Once it is recorded, the hold reads *"Customer told by partner at …"*.

    **It is a record, never an action.** Nothing is retried, released, refunded or cancelled: a held
    line stays held until we deliver it.

    **It is idempotent.** The first report is kept; a repeat returns `200` with what was first recorded,
    so a retry after a timeout is safe. A line that is not (or no longer) on hold is also a `200`, with
    `held: false` and nothing recorded.

    The tenancy fence is the one `cancelPartnerOrder` uses: an order in an org you do not reach, or a
    line that is not on that order, is a `404` carrying `details[].code = unknown_reference`; an order
    you did not place is a `422` carrying `not_yours`. A `sent_at` in the future, or an unknown
    `channel`, is a `422`. An order whose customer account no longer exists here is a `409` carrying
    `details[].code = account_gone`, and nothing is recorded.

    Args:
        order_id (UUID):
        line_id (UUID):
        body (PartnerCustomerNotifiedRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | PartnerCustomerNotified
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            line_id=line_id,
            client=client,
            body=body,
        )
    ).parsed
