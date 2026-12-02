from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoice_pdf_link import AgencyInvoicePdfLink
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    invoice_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params["locale"] = locale

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/agency-invoicing/invoices/{invoice_id}/pdf".format(
            invoice_id=quote(str(invoice_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoicePdfLink | Error | None:
    if response.status_code == 200:
        response_200 = AgencyInvoicePdfLink.from_dict(response.json())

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
) -> Response[AgencyInvoicePdfLink | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[AgencyInvoicePdfLink | Error]:
    """A short-lived download URL for the invoice PDF.

     Rendered from the frozen snapshot, so the same invoice re-rendered years from now is the same
    document. ⛔ The renderer follows no external reference of any kind: your logo is inlined from bytes
    we hold. Requires `agency.invoicing.view`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicePdfLink | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        org_id=org_id,
        locale=locale,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> AgencyInvoicePdfLink | Error | None:
    """A short-lived download URL for the invoice PDF.

     Rendered from the frozen snapshot, so the same invoice re-rendered years from now is the same
    document. ⛔ The renderer follows no external reference of any kind: your logo is inlined from bytes
    we hold. Requires `agency.invoicing.view`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicePdfLink | Error
    """

    return sync_detailed(
        invoice_id=invoice_id,
        client=client,
        org_id=org_id,
        locale=locale,
    ).parsed


async def asyncio_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> Response[AgencyInvoicePdfLink | Error]:
    """A short-lived download URL for the invoice PDF.

     Rendered from the frozen snapshot, so the same invoice re-rendered years from now is the same
    document. ⛔ The renderer follows no external reference of any kind: your logo is inlined from bytes
    we hold. Requires `agency.invoicing.view`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoicePdfLink | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        org_id=org_id,
        locale=locale,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    locale: str | Unset = UNSET,
) -> AgencyInvoicePdfLink | Error | None:
    """A short-lived download URL for the invoice PDF.

     Rendered from the frozen snapshot, so the same invoice re-rendered years from now is the same
    document. ⛔ The renderer follows no external reference of any kind: your logo is inlined from bytes
    we hold. Requires `agency.invoicing.view`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        locale (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoicePdfLink | Error
    """

    return (
        await asyncio_detailed(
            invoice_id=invoice_id,
            client=client,
            org_id=org_id,
            locale=locale,
        )
    ).parsed
