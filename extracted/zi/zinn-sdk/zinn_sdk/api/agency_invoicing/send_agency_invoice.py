from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoice_send_result import AgencyInvoiceSendResult
from ...models.error import Error
from ...models.send_agency_invoice_body import SendAgencyInvoiceBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    invoice_id: UUID,
    *,
    body: SendAgencyInvoiceBody | Unset = UNSET,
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
        "method": "post",
        "url": "/v1/agency-invoicing/invoices/{invoice_id}/send".format(
            invoice_id=quote(str(invoice_id), safe=""),
        ),
        "params": params,
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoiceSendResult | Error | None:
    if response.status_code == 200:
        response_200 = AgencyInvoiceSendResult.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[AgencyInvoiceSendResult | Error]:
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
    body: SendAgencyInvoiceBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoiceSendResult | Error]:
    """Email the invoice to your client, with the PDF attached.

     Issues it first if it is still a draft. Leaves on YOUR mail account when you have connected one,
    otherwise on ours with your address as Reply-To and a line saying who issued it. The PDF is attached
    as bytes rather than linked — a link would expire, and it would put our storage hostname in front of
    your client. Requires `agency.invoicing.manage`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendAgencyInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceSendResult | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendAgencyInvoiceBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoiceSendResult | Error | None:
    """Email the invoice to your client, with the PDF attached.

     Issues it first if it is still a draft. Leaves on YOUR mail account when you have connected one,
    otherwise on ours with your address as Reply-To and a line saying who issued it. The PDF is attached
    as bytes rather than linked — a link would expire, and it would put our storage hostname in front of
    your client. Requires `agency.invoicing.manage`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendAgencyInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceSendResult | Error
    """

    return sync_detailed(
        invoice_id=invoice_id,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendAgencyInvoiceBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoiceSendResult | Error]:
    """Email the invoice to your client, with the PDF attached.

     Issues it first if it is still a draft. Leaves on YOUR mail account when you have connected one,
    otherwise on ours with your address as Reply-To and a line saying who issued it. The PDF is attached
    as bytes rather than linked — a link would expire, and it would put our storage hostname in front of
    your client. Requires `agency.invoicing.manage`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendAgencyInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceSendResult | Error]
    """

    kwargs = _get_kwargs(
        invoice_id=invoice_id,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    invoice_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SendAgencyInvoiceBody | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoiceSendResult | Error | None:
    """Email the invoice to your client, with the PDF attached.

     Issues it first if it is still a draft. Leaves on YOUR mail account when you have connected one,
    otherwise on ours with your address as Reply-To and a line saying who issued it. The PDF is attached
    as bytes rather than linked — a link would expire, and it would put our storage hostname in front of
    your client. Requires `agency.invoicing.manage`.

    Args:
        invoice_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SendAgencyInvoiceBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceSendResult | Error
    """

    return (
        await asyncio_detailed(
            invoice_id=invoice_id,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
