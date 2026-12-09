from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.email_marketing_lead_account_import import EmailMarketingLeadAccountImport
from ...models.error import Error
from ...models.import_email_marketing_lead_account_list_response_202 import (
    ImportEmailMarketingLeadAccountListResponse202,
)
from ...types import UNSET, Response, Unset


def _get_kwargs(
    vendor: str,
    *,
    body: EmailMarketingLeadAccountImport,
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
        "url": "/v1/email-marketing/lead-accounts/{vendor}/import".format(
            vendor=quote(str(vendor), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ImportEmailMarketingLeadAccountListResponse202 | None:
    if response.status_code == 202:
        response_202 = ImportEmailMarketingLeadAccountListResponse202.from_dict(response.json())

        return response_202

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


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ImportEmailMarketingLeadAccountListResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountImport,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ImportEmailMarketingLeadAccountListResponse202]:
    """Import one list from the customer's own vendor account as cold leads.

     Gated on `email_marketing.manage`. Queued on a background worker (`202`); the result is a lead
    import the customer sees in the import list, including a failed one.

    Args:
        vendor (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountImport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImportEmailMarketingLeadAccountListResponse202]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountImport,
    org_id: UUID | Unset = UNSET,
) -> Error | ImportEmailMarketingLeadAccountListResponse202 | None:
    """Import one list from the customer's own vendor account as cold leads.

     Gated on `email_marketing.manage`. Queued on a background worker (`202`); the result is a lead
    import the customer sees in the import list, including a failed one.

    Args:
        vendor (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountImport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImportEmailMarketingLeadAccountListResponse202
    """

    return sync_detailed(
        vendor=vendor,
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountImport,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ImportEmailMarketingLeadAccountListResponse202]:
    """Import one list from the customer's own vendor account as cold leads.

     Gated on `email_marketing.manage`. Queued on a background worker (`202`); the result is a lead
    import the customer sees in the import list, including a failed one.

    Args:
        vendor (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountImport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ImportEmailMarketingLeadAccountListResponse202]
    """

    kwargs = _get_kwargs(
        vendor=vendor,
        body=body,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    vendor: str,
    *,
    client: AuthenticatedClient | Client,
    body: EmailMarketingLeadAccountImport,
    org_id: UUID | Unset = UNSET,
) -> Error | ImportEmailMarketingLeadAccountListResponse202 | None:
    """Import one list from the customer's own vendor account as cold leads.

     Gated on `email_marketing.manage`. Queued on a background worker (`202`); the result is a lead
    import the customer sees in the import list, including a failed one.

    Args:
        vendor (str):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (EmailMarketingLeadAccountImport):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ImportEmailMarketingLeadAccountListResponse202
    """

    return (
        await asyncio_detailed(
            vendor=vendor,
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
