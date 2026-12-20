from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.reseller_client_extra_order import ResellerClientExtraOrder
from ...models.reseller_client_extra_purchase import ResellerClientExtraPurchase
from ...types import UNSET, Response, Unset


def _get_kwargs(
    org_id_path: UUID,
    *,
    body: ResellerClientExtraOrder,
    org_id_query: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    params: dict[str, Any] = {}

    json_org_id_query: str | Unset = UNSET
    if not isinstance(org_id_query, Unset):
        json_org_id_query = str(org_id_query)
    params["org_id"] = json_org_id_query

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/reseller/clients/{org_id_path}/extras".format(
            org_id_path=quote(str(org_id_path), safe=""),
        ),
        "params": params,
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ResellerClientExtraPurchase | None:
    if response.status_code == 200:
        response_200 = ResellerClientExtraPurchase.from_dict(response.json())

        return response_200

    if response.status_code == 201:
        response_201 = ResellerClientExtraPurchase.from_dict(response.json())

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
) -> Response[Error | ResellerClientExtraPurchase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientExtraOrder,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientExtraPurchase]:
    """Order an SEO or AI product for one of your clients.

     Buys the product for the client organization at YOUR price for them (the same quote their catalogue
    shows), charged to the client's saved payment method, exactly as if they had bought it themselves;
    it appears on your wholesale statement at your cost. With `billed_to: reseller` (you bill the client
    yourself, e.g. from WHMCS) nothing is charged to the client: the product runs until you stop it
    (DELETE) and is billed to you at your cost on each wholesale statement while it runs; your account
    must be in good standing (403 `refusal.reseller.domainOrderNotInGoodStanding`). A repeat with the
    same `order_reference` answers 200 with the first purchase. A client you cannot reach, or an
    organization that is not your client, is a 404. A product outside the two SEO groups, or in a group
    you switched off, is 422 `refusal.reseller.extraNotResold`. A client with no usable payment method
    is 422 `PAYMENT_METHOD_REQUIRED`. Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientExtraOrder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientExtraOrder,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientExtraPurchase | None:
    """Order an SEO or AI product for one of your clients.

     Buys the product for the client organization at YOUR price for them (the same quote their catalogue
    shows), charged to the client's saved payment method, exactly as if they had bought it themselves;
    it appears on your wholesale statement at your cost. With `billed_to: reseller` (you bill the client
    yourself, e.g. from WHMCS) nothing is charged to the client: the product runs until you stop it
    (DELETE) and is billed to you at your cost on each wholesale statement while it runs; your account
    must be in good standing (403 `refusal.reseller.domainOrderNotInGoodStanding`). A repeat with the
    same `order_reference` answers 200 with the first purchase. A client you cannot reach, or an
    organization that is not your client, is a 404. A product outside the two SEO groups, or in a group
    you switched off, is 422 `refusal.reseller.extraNotResold`. A client with no usable payment method
    is 422 `PAYMENT_METHOD_REQUIRED`. Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientExtraOrder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientExtraPurchase
    """

    return sync_detailed(
        org_id_path=org_id_path,
        client=client,
        body=body,
        org_id_query=org_id_query,
    ).parsed


async def asyncio_detailed(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientExtraOrder,
    org_id_query: UUID | Unset = UNSET,
) -> Response[Error | ResellerClientExtraPurchase]:
    """Order an SEO or AI product for one of your clients.

     Buys the product for the client organization at YOUR price for them (the same quote their catalogue
    shows), charged to the client's saved payment method, exactly as if they had bought it themselves;
    it appears on your wholesale statement at your cost. With `billed_to: reseller` (you bill the client
    yourself, e.g. from WHMCS) nothing is charged to the client: the product runs until you stop it
    (DELETE) and is billed to you at your cost on each wholesale statement while it runs; your account
    must be in good standing (403 `refusal.reseller.domainOrderNotInGoodStanding`). A repeat with the
    same `order_reference` answers 200 with the first purchase. A client you cannot reach, or an
    organization that is not your client, is a 404. A product outside the two SEO groups, or in a group
    you switched off, is 422 `refusal.reseller.extraNotResold`. A client with no usable payment method
    is 422 `PAYMENT_METHOD_REQUIRED`. Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientExtraOrder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ResellerClientExtraPurchase]
    """

    kwargs = _get_kwargs(
        org_id_path=org_id_path,
        body=body,
        org_id_query=org_id_query,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id_path: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ResellerClientExtraOrder,
    org_id_query: UUID | Unset = UNSET,
) -> Error | ResellerClientExtraPurchase | None:
    """Order an SEO or AI product for one of your clients.

     Buys the product for the client organization at YOUR price for them (the same quote their catalogue
    shows), charged to the client's saved payment method, exactly as if they had bought it themselves;
    it appears on your wholesale statement at your cost. With `billed_to: reseller` (you bill the client
    yourself, e.g. from WHMCS) nothing is charged to the client: the product runs until you stop it
    (DELETE) and is billed to you at your cost on each wholesale statement while it runs; your account
    must be in good standing (403 `refusal.reseller.domainOrderNotInGoodStanding`). A repeat with the
    same `order_reference` answers 200 with the first purchase. A client you cannot reach, or an
    organization that is not your client, is a 404. A product outside the two SEO groups, or in a group
    you switched off, is 422 `refusal.reseller.extraNotResold`. A client with no usable payment method
    is 422 `PAYMENT_METHOD_REQUIRED`. Requires `reseller.provision`.

    Args:
        org_id_path (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id_query (UUID | Unset): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ResellerClientExtraOrder):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ResellerClientExtraPurchase
    """

    return (
        await asyncio_detailed(
            org_id_path=org_id_path,
            client=client,
            body=body,
            org_id_query=org_id_query,
        )
    ).parsed
