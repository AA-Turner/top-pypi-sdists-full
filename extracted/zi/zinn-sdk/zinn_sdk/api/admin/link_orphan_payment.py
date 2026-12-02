from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.link_orphan_payment_response_200 import LinkOrphanPaymentResponse200
from ...models.orphan_payment_link_input import OrphanPaymentLinkInput
from ...types import Response


def _get_kwargs(
    orphan_id: UUID,
    *,
    body: OrphanPaymentLinkInput,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/orphan-payments/{orphan_id}/link".format(
            orphan_id=quote(str(orphan_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LinkOrphanPaymentResponse200 | None:
    if response.status_code == 200:
        response_200 = LinkOrphanPaymentResponse200.from_dict(response.json())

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
) -> Response[Error | LinkOrphanPaymentResponse200]:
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
    body: OrphanPaymentLinkInput,
) -> Response[Error | LinkOrphanPaymentResponse200]:
    """Credit an unmatched payment to a customer's wallet (staff, audited).

     Closes the row as `linked` and credits the named, non-closed customer's wallet with the payment's
    amount, once (idempotent on the row). `422` with `refusal.orphanPayment.*` when the account is
    closed, unknown, or the amount is unknown; `409` when the row already has a decision. A `surplus`
    row credits only the account whose order it paid (`422 refusal.orphanPayment.surplusOrgMismatch`),
    the provider-confirmed amount, once (keyed on the provider payment). Requires staff +
    `billing.payment.manage`; audited as `orphan_payment.linked`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentLinkInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkOrphanPaymentResponse200]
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
    body: OrphanPaymentLinkInput,
) -> Error | LinkOrphanPaymentResponse200 | None:
    """Credit an unmatched payment to a customer's wallet (staff, audited).

     Closes the row as `linked` and credits the named, non-closed customer's wallet with the payment's
    amount, once (idempotent on the row). `422` with `refusal.orphanPayment.*` when the account is
    closed, unknown, or the amount is unknown; `409` when the row already has a decision. A `surplus`
    row credits only the account whose order it paid (`422 refusal.orphanPayment.surplusOrgMismatch`),
    the provider-confirmed amount, once (keyed on the provider payment). Requires staff +
    `billing.payment.manage`; audited as `orphan_payment.linked`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentLinkInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkOrphanPaymentResponse200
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
    body: OrphanPaymentLinkInput,
) -> Response[Error | LinkOrphanPaymentResponse200]:
    """Credit an unmatched payment to a customer's wallet (staff, audited).

     Closes the row as `linked` and credits the named, non-closed customer's wallet with the payment's
    amount, once (idempotent on the row). `422` with `refusal.orphanPayment.*` when the account is
    closed, unknown, or the amount is unknown; `409` when the row already has a decision. A `surplus`
    row credits only the account whose order it paid (`422 refusal.orphanPayment.surplusOrgMismatch`),
    the provider-confirmed amount, once (keyed on the provider payment). Requires staff +
    `billing.payment.manage`; audited as `orphan_payment.linked`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentLinkInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LinkOrphanPaymentResponse200]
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
    body: OrphanPaymentLinkInput,
) -> Error | LinkOrphanPaymentResponse200 | None:
    """Credit an unmatched payment to a customer's wallet (staff, audited).

     Closes the row as `linked` and credits the named, non-closed customer's wallet with the payment's
    amount, once (idempotent on the row). `422` with `refusal.orphanPayment.*` when the account is
    closed, unknown, or the amount is unknown; `409` when the row already has a decision. A `surplus`
    row credits only the account whose order it paid (`422 refusal.orphanPayment.surplusOrgMismatch`),
    the provider-confirmed amount, once (keyed on the provider payment). Requires staff +
    `billing.payment.manage`; audited as `orphan_payment.linked`.

    Args:
        orphan_id (UUID):
        body (OrphanPaymentLinkInput):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LinkOrphanPaymentResponse200
    """

    return (
        await asyncio_detailed(
            orphan_id=orphan_id,
            client=client,
            body=body,
        )
    ).parsed
