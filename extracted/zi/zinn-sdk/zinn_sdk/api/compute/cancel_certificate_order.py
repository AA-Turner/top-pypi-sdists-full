from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.certificate_order import CertificateOrder
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    order_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/certificates/orders/{order_id}".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CertificateOrder | Error | None:
    if response.status_code == 200:
        response_200 = CertificateOrder.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[CertificateOrder | Error]:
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
) -> Response[CertificateOrder | Error]:
    """Cancel an order inside the authority's refund window.

     ⛔⛔ Answers `503` and leaves the order **unchanged** if the authority cannot be reached. Reporting a
    cancellation we did not achieve would remove the order from every screen while the charge stands.

    ⛔⛔ **A paid order is never cancelled here.** An order whose checkout order is paid, whose purchase
    has been claimed, or which is `held` for staff answers `409` with `refusal.certificates.cancelPaid`
    and changes nothing (refunds are Zinn® credit, by staff). An unpaid order cancels its unpaid
    checkout order too; while a payment for it is still confirming the answer is `409` with
    `refusal.commerce.orderPaymentConfirmingCancel`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CertificateOrder | Error | None:
    """Cancel an order inside the authority's refund window.

     ⛔⛔ Answers `503` and leaves the order **unchanged** if the authority cannot be reached. Reporting a
    cancellation we did not achieve would remove the order from every screen while the charge stands.

    ⛔⛔ **A paid order is never cancelled here.** An order whose checkout order is paid, whose purchase
    has been claimed, or which is `held` for staff answers `409` with `refusal.certificates.cancelPaid`
    and changes nothing (refunds are Zinn® credit, by staff). An unpaid order cancels its unpaid
    checkout order too; while a payment for it is still confirming the answer is `409` with
    `refusal.commerce.orderPaymentConfirmingCancel`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateOrder | Error
    """

    return sync_detailed(
        order_id=order_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CertificateOrder | Error]:
    """Cancel an order inside the authority's refund window.

     ⛔⛔ Answers `503` and leaves the order **unchanged** if the authority cannot be reached. Reporting a
    cancellation we did not achieve would remove the order from every screen while the charge stands.

    ⛔⛔ **A paid order is never cancelled here.** An order whose checkout order is paid, whose purchase
    has been claimed, or which is `held` for staff answers `409` with `refusal.certificates.cancelPaid`
    and changes nothing (refunds are Zinn® credit, by staff). An unpaid order cancels its unpaid
    checkout order too; while a payment for it is still confirming the answer is `409` with
    `refusal.commerce.orderPaymentConfirmingCancel`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
    """

    kwargs = _get_kwargs(
        order_id=order_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    order_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CertificateOrder | Error | None:
    """Cancel an order inside the authority's refund window.

     ⛔⛔ Answers `503` and leaves the order **unchanged** if the authority cannot be reached. Reporting a
    cancellation we did not achieve would remove the order from every screen while the charge stands.

    ⛔⛔ **A paid order is never cancelled here.** An order whose checkout order is paid, whose purchase
    has been claimed, or which is `held` for staff answers `409` with `refusal.certificates.cancelPaid`
    and changes nothing (refunds are Zinn® credit, by staff). An unpaid order cancels its unpaid
    checkout order too; while a payment for it is still confirming the answer is `409` with
    `refusal.commerce.orderPaymentConfirmingCancel`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateOrder | Error
    """

    return (
        await asyncio_detailed(
            order_id=order_id,
            client=client,
        )
    ).parsed
