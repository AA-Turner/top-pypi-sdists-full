from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_client_extra_purchase import ResellerClientExtraPurchase
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id_path: UUID,
    purchase_id: UUID,
    *,
    org_id_query: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id_query: str | Unset = UNSET
    if not isinstance(org_id_query, Unset):
        json_org_id_query = str(org_id_query)
    params["org_id"] = json_org_id_query

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "delete",
        "url": "/v1/reseller/clients/{org_id_path}/extras/{purchase_id}".format(
            org_id_path=quote(str(org_id_path), safe=""),
            purchase_id=quote(str(purchase_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerClientExtraPurchase | None:
    if response.status_code == 200:
        response_200 = ResellerClientExtraPurchase.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ResellerClientExtraPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id_path: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientExtraPurchase]:
    """Stop an SEO or AI product you bill your client for yourself.

     Only a purchase you ordered with `billed_to: reseller`; anything else is 404. It stops now and is
    billed to you for the statement period it stopped in, never again. A repeat answers the same stop.
    Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        purchase_id=purchase_id,
        org_id_query=org_id_query,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id_path: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientExtraPurchase | None:
    """Stop an SEO or AI product you bill your client for yourself.

     Only a purchase you ordered with `billed_to: reseller`; anything else is 404. It stops now and is
    billed to you for the statement period it stopped in, never again. A repeat answers the same stop.
    Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientExtraPurchase
    """

    return sync_detailed(
        org_id_path=org_id_path,
        purchase_id=purchase_id,
        client=client,
        org_id_query=org_id_query,
    ).parsed


async def asyncio_detailed(
    org_id_path: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientExtraPurchase]:
    """Stop an SEO or AI product you bill your client for yourself.

     Only a purchase you ordered with `billed_to: reseller`; anything else is 404. It stops now and is
    billed to you for the statement period it stopped in, never again. A repeat answers the same stop.
    Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        purchase_id=purchase_id,
        org_id_query=org_id_query,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id_path: UUID,
    purchase_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientExtraPurchase | None:
    """Stop an SEO or AI product you bill your client for yourself.

     Only a purchase you ordered with `billed_to: reseller`; anything else is 404. It stops now and is
    billed to you for the statement period it stopped in, never again. A repeat answers the same stop.
    Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        purchase_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientExtraPurchase
    """

    return (
        await asyncio_detailed(
            org_id_path=org_id_path,
            purchase_id=purchase_id,
            client=client,
            org_id_query=org_id_query,
        )
    ).parsed
