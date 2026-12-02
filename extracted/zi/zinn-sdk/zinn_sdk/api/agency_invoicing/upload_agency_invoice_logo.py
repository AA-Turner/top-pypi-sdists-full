from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.agency_invoice_logo import AgencyInvoiceLogo
from ...models.error import Error
from ...models.upload_agency_invoice_logo_body import UploadAgencyInvoiceLogoBody
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: UploadAgencyInvoiceLogoBody,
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
        "url": "/v1/agency-invoicing/logo",
        "params": params,
    }

    _kwargs["files"] = body.to_multipart()

    headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AgencyInvoiceLogo | Error | None:
    if response.status_code == 201:
        response_201 = AgencyInvoiceLogo.from_dict(response.json())

        return response_201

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
) -> Response[AgencyInvoiceLogo | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyInvoiceLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoiceLogo | Error]:
    """Upload the logo your invoices carry.

     ⛔ Its own door, and `POST /v1/branding/logo` cannot serve it: that one stores the mark for a white-
    labelled **panel**, demands `reseller.manage`, and refuses unless white-label is on the plan — with
    the message *"a logo here would appear nowhere"*. On a panel that is right. On an invoice it is
    false: the document is your own paper and carries your mark whatever your plan says. ⭐ The image is
    vetted and stored content-addressed; the digest returned is what the PDF inlines as a `data:` URI,
    which is what keeps the render offline. Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyInvoiceLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceLogo | Error]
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
    body: UploadAgencyInvoiceLogoBody,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoiceLogo | Error | None:
    """Upload the logo your invoices carry.

     ⛔ Its own door, and `POST /v1/branding/logo` cannot serve it: that one stores the mark for a white-
    labelled **panel**, demands `reseller.manage`, and refuses unless white-label is on the plan — with
    the message *"a logo here would appear nowhere"*. On a panel that is right. On an invoice it is
    false: the document is your own paper and carries your mark whatever your plan says. ⭐ The image is
    vetted and stored content-addressed; the digest returned is what the PDF inlines as a `data:` URI,
    which is what keeps the render offline. Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyInvoiceLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceLogo | Error
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: UploadAgencyInvoiceLogoBody,
    org_id: UUID | Unset = UNSET,
) -> Response[AgencyInvoiceLogo | Error]:
    """Upload the logo your invoices carry.

     ⛔ Its own door, and `POST /v1/branding/logo` cannot serve it: that one stores the mark for a white-
    labelled **panel**, demands `reseller.manage`, and refuses unless white-label is on the plan — with
    the message *"a logo here would appear nowhere"*. On a panel that is right. On an invoice it is
    false: the document is your own paper and carries your mark whatever your plan says. ⭐ The image is
    vetted and stored content-addressed; the digest returned is what the PDF inlines as a `data:` URI,
    which is what keeps the render offline. Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyInvoiceLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AgencyInvoiceLogo | Error]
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
    body: UploadAgencyInvoiceLogoBody,
    org_id: UUID | Unset = UNSET,
) -> AgencyInvoiceLogo | Error | None:
    """Upload the logo your invoices carry.

     ⛔ Its own door, and `POST /v1/branding/logo` cannot serve it: that one stores the mark for a white-
    labelled **panel**, demands `reseller.manage`, and refuses unless white-label is on the plan — with
    the message *"a logo here would appear nowhere"*. On a panel that is right. On an invoice it is
    false: the document is your own paper and carries your mark whatever your plan says. ⭐ The image is
    vetted and stored content-addressed; the digest returned is what the PDF inlines as a `data:` URI,
    which is what keeps the render offline. Requires `agency.invoicing.manage`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (UploadAgencyInvoiceLogoBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AgencyInvoiceLogo | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
