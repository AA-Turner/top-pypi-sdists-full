from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.leads_purchase_export_format import LeadsPurchaseExportFormat
from ...types import UNSET, Response, Unset


def _get_kwargs(
    purchase_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    format_: LeadsPurchaseExportFormat | Unset = LeadsPurchaseExportFormat.CSV,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_format_: str | Unset = UNSET
    if not isinstance(format_, Unset):
        json_format_ = format_.value

    params["format"] = json_format_

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/leads/purchases/{purchase_id}/export".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | str | None:
    if response.status_code == 200:
        response_200 = response.text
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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | str]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    format_: LeadsPurchaseExportFormat | Unset = LeadsPurchaseExportFormat.CSV,
) -> Response[Error | str]:
    """Download a purchase's leads as a CSV, Excel (xlsx) or JSON file.

     Gated on `email_marketing.view`. Columns `email`, `company`, `domain`, `country`, `niches` (space
    separated), `is_role` (`yes`/`no`), `source`, `acquired_at`. In CSV a cell a spreadsheet would run
    as a formula starts with `'`; xlsx cells are plain text (never formulas); JSON is `{purchase_id,
    columns, data}` with one object per lead. Streamed, so any order size downloads. `400`
    `refusal.leads.exportFormatInvalid` for another format.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        format_ (LeadsPurchaseExportFormat | Unset):  Default: LeadsPurchaseExportFormat.CSV.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        org_id=org_id,
        format_=format_,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    format_: LeadsPurchaseExportFormat | Unset = LeadsPurchaseExportFormat.CSV,
) -> Error | str | None:
    """Download a purchase's leads as a CSV, Excel (xlsx) or JSON file.

     Gated on `email_marketing.view`. Columns `email`, `company`, `domain`, `country`, `niches` (space
    separated), `is_role` (`yes`/`no`), `source`, `acquired_at`. In CSV a cell a spreadsheet would run
    as a formula starts with `'`; xlsx cells are plain text (never formulas); JSON is `{purchase_id,
    columns, data}` with one object per lead. Streamed, so any order size downloads. `400`
    `refusal.leads.exportFormatInvalid` for another format.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        format_ (LeadsPurchaseExportFormat | Unset):  Default: LeadsPurchaseExportFormat.CSV.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        org_id=org_id,
        format_=format_,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    format_: LeadsPurchaseExportFormat | Unset = LeadsPurchaseExportFormat.CSV,
) -> Response[Error | str]:
    """Download a purchase's leads as a CSV, Excel (xlsx) or JSON file.

     Gated on `email_marketing.view`. Columns `email`, `company`, `domain`, `country`, `niches` (space
    separated), `is_role` (`yes`/`no`), `source`, `acquired_at`. In CSV a cell a spreadsheet would run
    as a formula starts with `'`; xlsx cells are plain text (never formulas); JSON is `{purchase_id,
    columns, data}` with one object per lead. Streamed, so any order size downloads. `400`
    `refusal.leads.exportFormatInvalid` for another format.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        format_ (LeadsPurchaseExportFormat | Unset):  Default: LeadsPurchaseExportFormat.CSV.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | str]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        org_id=org_id,
        format_=format_,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    format_: LeadsPurchaseExportFormat | Unset = LeadsPurchaseExportFormat.CSV,
) -> Error | str | None:
    """Download a purchase's leads as a CSV, Excel (xlsx) or JSON file.

     Gated on `email_marketing.view`. Columns `email`, `company`, `domain`, `country`, `niches` (space
    separated), `is_role` (`yes`/`no`), `source`, `acquired_at`. In CSV a cell a spreadsheet would run
    as a formula starts with `'`; xlsx cells are plain text (never formulas); JSON is `{purchase_id,
    columns, data}` with one object per lead. Streamed, so any order size downloads. `400`
    `refusal.leads.exportFormatInvalid` for another format.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        format_ (LeadsPurchaseExportFormat | Unset):  Default: LeadsPurchaseExportFormat.CSV.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | str
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            org_id=org_id,
            format_=format_,
        )
    ).parsed
