from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.orphan_payment_refund_input import OrphanPaymentRefundInput
from ...models.refund_orphan_payment_response_200 import RefundOrphanPaymentResponse200
from ...types import Response


def _get_kwargs(
    orphan_id: UUID,
    *,
    body: OrphanPaymentRefundInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orphan-payments/{orphan_id}/refund".format(
            orphan_id=quote(str(orphan_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | RefundOrphanPaymentResponse200 | None:
    if response.status_code == 200:
        response_200 = RefundOrphanPaymentResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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
) -> Response[Error | RefundOrphanPaymentResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrphanPaymentRefundInput,
) -> Response[Error | RefundOrphanPaymentResponse200]:
    """Refund an unmatched payment at the provider that took it (staff, audited).

     Refunds the full amount through the same provider (a PayPal subscription charge as a v1 sale
    refund), after cancelling its provider subscription first when `cancel_subscription` is true (the
    default). A provider refusal is a `422` and leaves the row open: no money moved. Idempotent on the
    row. A `surplus` row is never refunded to its source: `422 refusal.orphanPayment.surplusCreditOnly`
    (refunds are account credit only; use link). Requires staff + `billing.refund`; audited as
    `orphan_payment.refunded`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentRefundInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundOrphanPaymentResponse200]
    """

    kwargs = _get_kwargs(
        orphan_id=orphan_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrphanPaymentRefundInput,
) -> Error | RefundOrphanPaymentResponse200 | None:
    """Refund an unmatched payment at the provider that took it (staff, audited).

     Refunds the full amount through the same provider (a PayPal subscription charge as a v1 sale
    refund), after cancelling its provider subscription first when `cancel_subscription` is true (the
    default). A provider refusal is a `422` and leaves the row open: no money moved. Idempotent on the
    row. A `surplus` row is never refunded to its source: `422 refusal.orphanPayment.surplusCreditOnly`
    (refunds are account credit only; use link). Requires staff + `billing.refund`; audited as
    `orphan_payment.refunded`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentRefundInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundOrphanPaymentResponse200
    """

    return sync_detailed(
        orphan_id=orphan_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrphanPaymentRefundInput,
) -> Response[Error | RefundOrphanPaymentResponse200]:
    """Refund an unmatched payment at the provider that took it (staff, audited).

     Refunds the full amount through the same provider (a PayPal subscription charge as a v1 sale
    refund), after cancelling its provider subscription first when `cancel_subscription` is true (the
    default). A provider refusal is a `422` and leaves the row open: no money moved. Idempotent on the
    row. A `surplus` row is never refunded to its source: `422 refusal.orphanPayment.surplusCreditOnly`
    (refunds are account credit only; use link). Requires staff + `billing.refund`; audited as
    `orphan_payment.refunded`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentRefundInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | RefundOrphanPaymentResponse200]
    """

    kwargs = _get_kwargs(
        orphan_id=orphan_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    orphan_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrphanPaymentRefundInput,
) -> Error | RefundOrphanPaymentResponse200 | None:
    """Refund an unmatched payment at the provider that took it (staff, audited).

     Refunds the full amount through the same provider (a PayPal subscription charge as a v1 sale
    refund), after cancelling its provider subscription first when `cancel_subscription` is true (the
    default). A provider refusal is a `422` and leaves the row open: no money moved. Idempotent on the
    row. A `surplus` row is never refunded to its source: `422 refusal.orphanPayment.surplusCreditOnly`
    (refunds are account credit only; use link). Requires staff + `billing.refund`; audited as
    `orphan_payment.refunded`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentRefundInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | RefundOrphanPaymentResponse200
    """

    return (
        await asyncio_detailed(
            orphan_id=orphan_id,
            client=client,
            body=body,
        )
    ).parsed
