from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.lead_purchase_item_page import LeadPurchaseItemPage
from ...types import UNSET, Response, Unset


def _get_kwargs(
    purchase_id: UUID,
    *,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    json_after: str | Unset = UNSET
    if not isinstance(after, Unset):
        json_after = str(after)
    params["after"] = json_after

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/leads/purchases/{purchase_id}/items".format(
            purchase_id=quote(str(purchase_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | LeadPurchaseItemPage | None:
    if response.status_code == 200:
        response_200 = LeadPurchaseItemPage.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | LeadPurchaseItemPage]:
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
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | LeadPurchaseItemPage]:
    """The leads in a purchase, each with its source.

     Gated on `email_marketing.view`. Follow `next_after` for the next page.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadPurchaseItemPage]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        org_id=org_id,
        after=after,
        limit=limit,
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
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | LeadPurchaseItemPage | None:
    """The leads in a purchase, each with its source.

     Gated on `email_marketing.view`. Follow `next_after` for the next page.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadPurchaseItemPage
    """

    return sync_detailed(
        purchase_id=purchase_id,
        client=client,
        org_id=org_id,
        after=after,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[Error | LeadPurchaseItemPage]:
    """The leads in a purchase, each with its source.

     Gated on `email_marketing.view`. Follow `next_after` for the next page.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | LeadPurchaseItemPage]
    """

    kwargs = _get_kwargs(
        purchase_id=purchase_id,
        org_id=org_id,
        after=after,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
    after: UUID | Unset = UNSET,
    limit: int | Unset = 50,
) -> Error | LeadPurchaseItemPage | None:
    """The leads in a purchase, each with its source.

     Gated on `email_marketing.view`. Follow `next_after` for the next page.

    Args:
        purchase_id (UUID):
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        after (UUID | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | LeadPurchaseItemPage
    """

    return (
        await asyncio_detailed(
            purchase_id=purchase_id,
            client=client,
            org_id=org_id,
            after=after,
            limit=limit,
        )
    ).parsed
