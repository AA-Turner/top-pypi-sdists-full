from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.certificate_order import CertificateOrder
from ...models.error import Error
from ...models.submit_certificate_order_body import SubmitCertificateOrderBody
from ...types import Response


def _get_kwargs(
    order_id: UUID,
    *,
    body: SubmitCertificateOrderBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/certificates/orders/{order_id}/submit".format(
            order_id=quote(str(order_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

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
    body: SubmitCertificateOrderBody,
) -> Response[CertificateOrder | Error]:
    """Buy the certificate. This spends money.

     ⛔⛔ **This is the call that charges.** It is a separate endpoint from the one that creates the order
    precisely so a client cannot buy while a form is half filled in.

    ⛔⛔ **The CSR is required and is checked three times** — here, in the service and in the driver. That
    is not belt-and-braces: the authority accepts an order **without** one, charges for it, and issues
    nothing. Two such orders were created against our own account on 2026-08-29 by a probe reading
    validation errors, and the giveaway is how unlike a purchase they look — no common name, no issue
    date (`docs/272` §9).

    ⭐ A customer-generated CSR is the better path and the one to encourage: the private key then never
    leaves their machine. Answers `503` when the authority could not be reached — in which case the
    order is recorded and reconciled rather than lost.

    ⛔⛔ **Paid first (F22).** Answers `422` with `refusal.certificates.payFirst` until the order in
    `payment_order` is paid (captured or settled; a zero-total order counts). ⛔⛔ **Never buys twice.**
    The order is claimed before the authority is asked and the claim is never released, so a re-submit
    after an unconfirmed attempt (a timeout, a double click) answers `503` and asks the authority
    nothing.

    ⛔⛔ **A paid order that cannot be bought is HELD, never failed, cancelled or refunded.** A supplier
    error after the claim (a timeout, a refusal, an unknown product), or an account no longer in good
    standing, moves the order to `held`, raises ONE staff alert and asks the authority nothing more;
    staff settle it with `releaseAdminCertificateOrder`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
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
    body: SubmitCertificateOrderBody,
) -> CertificateOrder | Error | None:
    """Buy the certificate. This spends money.

     ⛔⛔ **This is the call that charges.** It is a separate endpoint from the one that creates the order
    precisely so a client cannot buy while a form is half filled in.

    ⛔⛔ **The CSR is required and is checked three times** — here, in the service and in the driver. That
    is not belt-and-braces: the authority accepts an order **without** one, charges for it, and issues
    nothing. Two such orders were created against our own account on 2026-08-29 by a probe reading
    validation errors, and the giveaway is how unlike a purchase they look — no common name, no issue
    date (`docs/272` §9).

    ⭐ A customer-generated CSR is the better path and the one to encourage: the private key then never
    leaves their machine. Answers `503` when the authority could not be reached — in which case the
    order is recorded and reconciled rather than lost.

    ⛔⛔ **Paid first (F22).** Answers `422` with `refusal.certificates.payFirst` until the order in
    `payment_order` is paid (captured or settled; a zero-total order counts). ⛔⛔ **Never buys twice.**
    The order is claimed before the authority is asked and the claim is never released, so a re-submit
    after an unconfirmed attempt (a timeout, a double click) answers `503` and asks the authority
    nothing.

    ⛔⛔ **A paid order that cannot be bought is HELD, never failed, cancelled or refunded.** A supplier
    error after the claim (a timeout, a refusal, an unknown product), or an account no longer in good
    standing, moves the order to `held`, raises ONE staff alert and asks the authority nothing more;
    staff settle it with `releaseAdminCertificateOrder`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CertificateOrder | Error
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
    body: SubmitCertificateOrderBody,
) -> Response[CertificateOrder | Error]:
    """Buy the certificate. This spends money.

     ⛔⛔ **This is the call that charges.** It is a separate endpoint from the one that creates the order
    precisely so a client cannot buy while a form is half filled in.

    ⛔⛔ **The CSR is required and is checked three times** — here, in the service and in the driver. That
    is not belt-and-braces: the authority accepts an order **without** one, charges for it, and issues
    nothing. Two such orders were created against our own account on 2026-08-29 by a probe reading
    validation errors, and the giveaway is how unlike a purchase they look — no common name, no issue
    date (`docs/272` §9).

    ⭐ A customer-generated CSR is the better path and the one to encourage: the private key then never
    leaves their machine. Answers `503` when the authority could not be reached — in which case the
    order is recorded and reconciled rather than lost.

    ⛔⛔ **Paid first (F22).** Answers `422` with `refusal.certificates.payFirst` until the order in
    `payment_order` is paid (captured or settled; a zero-total order counts). ⛔⛔ **Never buys twice.**
    The order is claimed before the authority is asked and the claim is never released, so a re-submit
    after an unconfirmed attempt (a timeout, a double click) answers `503` and asks the authority
    nothing.

    ⛔⛔ **A paid order that cannot be bought is HELD, never failed, cancelled or refunded.** A supplier
    error after the claim (a timeout, a refusal, an unknown product), or an account no longer in good
    standing, moves the order to `held`, raises ONE staff alert and asks the authority nothing more;
    staff settle it with `releaseAdminCertificateOrder`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitCertificateOrderBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CertificateOrder | Error]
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
    body: SubmitCertificateOrderBody,
) -> CertificateOrder | Error | None:
    """Buy the certificate. This spends money.

     ⛔⛔ **This is the call that charges.** It is a separate endpoint from the one that creates the order
    precisely so a client cannot buy while a form is half filled in.

    ⛔⛔ **The CSR is required and is checked three times** — here, in the service and in the driver. That
    is not belt-and-braces: the authority accepts an order **without** one, charges for it, and issues
    nothing. Two such orders were created against our own account on 2026-08-29 by a probe reading
    validation errors, and the giveaway is how unlike a purchase they look — no common name, no issue
    date (`docs/272` §9).

    ⭐ A customer-generated CSR is the better path and the one to encourage: the private key then never
    leaves their machine. Answers `503` when the authority could not be reached — in which case the
    order is recorded and reconciled rather than lost.

    ⛔⛔ **Paid first (F22).** Answers `422` with `refusal.certificates.payFirst` until the order in
    `payment_order` is paid (captured or settled; a zero-total order counts). ⛔⛔ **Never buys twice.**
    The order is claimed before the authority is asked and the claim is never released, so a re-submit
    after an unconfirmed attempt (a timeout, a double click) answers `503` and asks the authority
    nothing.

    ⛔⛔ **A paid order that cannot be bought is HELD, never failed, cancelled or refunded.** A supplier
    error after the claim (a timeout, a refusal, an unknown product), or an account no longer in good
    standing, moves the order to `held`, raises ONE staff alert and asks the authority nothing more;
    staff settle it with `releaseAdminCertificateOrder`. Requires `billing.payment.manage`.

    Args:
        order_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SubmitCertificateOrderBody):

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
            body=body,
        )
    ).parsed
