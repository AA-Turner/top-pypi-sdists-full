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
        "method": "post",
        "url": "/v1/certificates/orders/{order_id}/renew".format(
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
) -> Response[CertificateOrder | Error]:
    """Start the successor order for an expiring certificate.

     ⛔⛔ **A renewal is a FRESH ORDER with a FRESH VALIDATION, not a flag.** The authority re-issues
    against a new CSR and re-runs domain control, so this creates a `pending` successor seeded from the
    expiring order and **spends nothing**. The customer then supplies a CSR to `submitCertificateOrder`
    exactly as they did the first time, which is the call that charges. Anything modelling renewal as an
    auto-renew toggle silently produces orders nobody validates — paid for, `awaiting_validation`, and
    never issued.

    ⭐ **Idempotent**, so it answers `200` rather than `201`: a double-click, a retried activity and an
    impatient customer all reach this, and it returns the existing live successor rather than buying a
    second certificate. Requires `billing.payment.manage`.

    ⚠️ An organisation that is not in good standing is refused **with a reason** (§2.46), never silently
    — the existing certificate keeps working until it expires either way, and "my renew button does
    nothing" is indistinguishable from a broken product.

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
    """Start the successor order for an expiring certificate.

     ⛔⛔ **A renewal is a FRESH ORDER with a FRESH VALIDATION, not a flag.** The authority re-issues
    against a new CSR and re-runs domain control, so this creates a `pending` successor seeded from the
    expiring order and **spends nothing**. The customer then supplies a CSR to `submitCertificateOrder`
    exactly as they did the first time, which is the call that charges. Anything modelling renewal as an
    auto-renew toggle silently produces orders nobody validates — paid for, `awaiting_validation`, and
    never issued.

    ⭐ **Idempotent**, so it answers `200` rather than `201`: a double-click, a retried activity and an
    impatient customer all reach this, and it returns the existing live successor rather than buying a
    second certificate. Requires `billing.payment.manage`.

    ⚠️ An organisation that is not in good standing is refused **with a reason** (§2.46), never silently
    — the existing certificate keeps working until it expires either way, and "my renew button does
    nothing" is indistinguishable from a broken product.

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
    """Start the successor order for an expiring certificate.

     ⛔⛔ **A renewal is a FRESH ORDER with a FRESH VALIDATION, not a flag.** The authority re-issues
    against a new CSR and re-runs domain control, so this creates a `pending` successor seeded from the
    expiring order and **spends nothing**. The customer then supplies a CSR to `submitCertificateOrder`
    exactly as they did the first time, which is the call that charges. Anything modelling renewal as an
    auto-renew toggle silently produces orders nobody validates — paid for, `awaiting_validation`, and
    never issued.

    ⭐ **Idempotent**, so it answers `200` rather than `201`: a double-click, a retried activity and an
    impatient customer all reach this, and it returns the existing live successor rather than buying a
    second certificate. Requires `billing.payment.manage`.

    ⚠️ An organisation that is not in good standing is refused **with a reason** (§2.46), never silently
    — the existing certificate keeps working until it expires either way, and "my renew button does
    nothing" is indistinguishable from a broken product.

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
    """Start the successor order for an expiring certificate.

     ⛔⛔ **A renewal is a FRESH ORDER with a FRESH VALIDATION, not a flag.** The authority re-issues
    against a new CSR and re-runs domain control, so this creates a `pending` successor seeded from the
    expiring order and **spends nothing**. The customer then supplies a CSR to `submitCertificateOrder`
    exactly as they did the first time, which is the call that charges. Anything modelling renewal as an
    auto-renew toggle silently produces orders nobody validates — paid for, `awaiting_validation`, and
    never issued.

    ⭐ **Idempotent**, so it answers `200` rather than `201`: a double-click, a retried activity and an
    impatient customer all reach this, and it returns the existing live successor rather than buying a
    second certificate. Requires `billing.payment.manage`.

    ⚠️ An organisation that is not in good standing is refused **with a reason** (§2.46), never silently
    — the existing certificate keeps working until it expires either way, and "my renew button does
    nothing" is indistinguishable from a broken product.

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
