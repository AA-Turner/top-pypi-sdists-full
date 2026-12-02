from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_invoice_branding import ResellerInvoiceBranding
from ...models.reseller_invoice_branding_write import ResellerInvoiceBrandingWrite
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: ResellerInvoiceBrandingWrite,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/reseller/brand/invoice",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerInvoiceBranding | None:
    if response.status_code == 200:
        response_200 = ResellerInvoiceBranding.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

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
) -> Response[Error | ResellerInvoiceBranding]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerInvoiceBrandingWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerInvoiceBranding]:
    """Set how your invoices read.

     Requires `reseller.manage`.

    ⭐ These are printed on **your** invoices, under your company, your VAT number and your number series
    — so the payment details are yours. Your clients are charged on your own payment gateway and you are
    the merchant of record for them.

    ⛔ **Changing these does not change invoices already issued**, and must not: every value is frozen
    onto each document when it is raised. Restating where last month's invoice was payable would be a
    different demand for money under the same number.

    Refused with 422 when your clients are still invoiced under Zinn Digital®.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerInvoiceBrandingWrite): The sentences you control on your own invoices. All
            optional; send an empty string to clear one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerInvoiceBranding]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerInvoiceBrandingWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerInvoiceBranding | None:
    """Set how your invoices read.

     Requires `reseller.manage`.

    ⭐ These are printed on **your** invoices, under your company, your VAT number and your number series
    — so the payment details are yours. Your clients are charged on your own payment gateway and you are
    the merchant of record for them.

    ⛔ **Changing these does not change invoices already issued**, and must not: every value is frozen
    onto each document when it is raised. Restating where last month's invoice was payable would be a
    different demand for money under the same number.

    Refused with 422 when your clients are still invoiced under Zinn Digital®.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerInvoiceBrandingWrite): The sentences you control on your own invoices. All
            optional; send an empty string to clear one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerInvoiceBranding
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerInvoiceBrandingWrite,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ResellerInvoiceBranding]:
    """Set how your invoices read.

     Requires `reseller.manage`.

    ⭐ These are printed on **your** invoices, under your company, your VAT number and your number series
    — so the payment details are yours. Your clients are charged on your own payment gateway and you are
    the merchant of record for them.

    ⛔ **Changing these does not change invoices already issued**, and must not: every value is frozen
    onto each document when it is raised. Restating where last month's invoice was payable would be a
    different demand for money under the same number.

    Refused with 422 when your clients are still invoiced under Zinn Digital®.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerInvoiceBrandingWrite): The sentences you control on your own invoices. All
            optional; send an empty string to clear one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerInvoiceBranding]
    """

    kwargs = _get_kwargs(
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ResellerInvoiceBrandingWrite,
    org_id: UUID | Unset = UNSET,
) -> Error | ResellerInvoiceBranding | None:
    """Set how your invoices read.

     Requires `reseller.manage`.

    ⭐ These are printed on **your** invoices, under your company, your VAT number and your number series
    — so the payment details are yours. Your clients are charged on your own payment gateway and you are
    the merchant of record for them.

    ⛔ **Changing these does not change invoices already issued**, and must not: every value is frozen
    onto each document when it is raised. Restating where last month's invoice was payable would be a
    different demand for money under the same number.

    Refused with 422 when your clients are still invoiced under Zinn Digital®.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerInvoiceBrandingWrite): The sentences you control on your own invoices. All
            optional; send an empty string to clear one.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerInvoiceBranding
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
