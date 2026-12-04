from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.leads_search_request import LeadsSearchRequest
from ...models.leads_search_result import LeadsSearchResult
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: LeadsSearchRequest,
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
        "url": "/v1/leads/search",
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadsSearchResult | None:
    if response.status_code == 200:
        response_200 = LeadsSearchResult.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadsSearchResult]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSearchRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsSearchResult]:
    """Count the leads that match the filters, with a masked sample and the price. Free.

     Gated on `email_marketing.manage`. Sellable leads come only from licensed sources and the house lead
    store's own sources (never from a customer's sites, forms, stores or databases); suppressed
    addresses and domains and leads this organisation already bought are left out. Each sample row shows
    the company, domain, country, niches, grade and whether it is a role address, with the address
    masked. Nothing is charged. `400` `refusal.leads.filtersInvalid` for a filter outside the taxonomy's
    shape.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsSearchResult]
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
    body: LeadsSearchRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsSearchResult | None:
    """Count the leads that match the filters, with a masked sample and the price. Free.

     Gated on `email_marketing.manage`. Sellable leads come only from licensed sources and the house lead
    store's own sources (never from a customer's sites, forms, stores or databases); suppressed
    addresses and domains and leads this organisation already bought are left out. Each sample row shows
    the company, domain, country, niches, grade and whether it is a role address, with the address
    masked. Nothing is charged. `400` `refusal.leads.filtersInvalid` for a filter outside the taxonomy's
    shape.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsSearchResult
    """

    return sync_detailed(
        client=client,
        body=body,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: LeadsSearchRequest,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | LeadsSearchResult]:
    """Count the leads that match the filters, with a masked sample and the price. Free.

     Gated on `email_marketing.manage`. Sellable leads come only from licensed sources and the house lead
    store's own sources (never from a customer's sites, forms, stores or databases); suppressed
    addresses and domains and leads this organisation already bought are left out. Each sample row shows
    the company, domain, country, niches, grade and whether it is a role address, with the address
    masked. Nothing is charged. `400` `refusal.leads.filtersInvalid` for a filter outside the taxonomy's
    shape.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadsSearchResult]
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
    body: LeadsSearchRequest,
    org_id: UUID | Unset = UNSET,
) -> Error | LeadsSearchResult | None:
    """Count the leads that match the filters, with a masked sample and the price. Free.

     Gated on `email_marketing.manage`. Sellable leads come only from licensed sources and the house lead
    store's own sources (never from a customer's sites, forms, stores or databases); suppressed
    addresses and domains and leads this organisation already bought are left out. Each sample row shows
    the company, domain, country, niches, grade and whether it is a role address, with the address
    masked. Nothing is charged. `400` `refusal.leads.filtersInvalid` for a filter outside the taxonomy's
    shape.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (LeadsSearchRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadsSearchResult
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            org_id=org_id,
        )
    ).parsed
