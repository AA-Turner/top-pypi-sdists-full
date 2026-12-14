from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.order_aged_domain_body import OrderAgedDomainBody
from ...models.order_aged_domain_response_201 import OrderAgedDomainResponse201
from ...types import UNSET, Response, Unset


def _get_kwargs(
    domain_id: UUID,
    *,
    body: OrderAgedDomainBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/marketplace/aged-domains/{domain_id}/order".format(
            domain_id=quote(str(domain_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OrderAgedDomainResponse201 | None:
    if response.status_code == 201:
        response_201 = OrderAgedDomainResponse201.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | OrderAgedDomainResponse201]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderAgedDomainBody | Unset = UNSET,
) -> Response[Error | OrderAgedDomainResponse201]:
    """Ask about a personally handled aged domain — opens a support ticket in the caller's org.

     s1006 (owner D44): no payment is taken here; the ticket carries the domain, price and metrics and
    staff complete the purchase. Requires `tickets.reply` in the org (the org comes from the caller's
    scope or `X-Zinn-Org`). An unavailable domain is 404. AGEDORDER r2 (2026-12-14): only for a domain
    the checkout refuses as handled personally (`enquire_only`, or above the shop's self-serve ceiling);
    every other domain is bought in the checkout (`POST /v1/carts/{id}/lines`, kind `aged_domain`) and
    is refused here `409 refusal.agedDomains.useBuy`, so no ticket ever looks like an order that is not
    one.

    Args:
        domain_id (UUID):
        body (OrderAgedDomainBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderAgedDomainResponse201]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderAgedDomainBody | Unset = UNSET,
) -> Error | OrderAgedDomainResponse201 | None:
    """Ask about a personally handled aged domain — opens a support ticket in the caller's org.

     s1006 (owner D44): no payment is taken here; the ticket carries the domain, price and metrics and
    staff complete the purchase. Requires `tickets.reply` in the org (the org comes from the caller's
    scope or `X-Zinn-Org`). An unavailable domain is 404. AGEDORDER r2 (2026-12-14): only for a domain
    the checkout refuses as handled personally (`enquire_only`, or above the shop's self-serve ceiling);
    every other domain is bought in the checkout (`POST /v1/carts/{id}/lines`, kind `aged_domain`) and
    is refused here `409 refusal.agedDomains.useBuy`, so no ticket ever looks like an order that is not
    one.

    Args:
        domain_id (UUID):
        body (OrderAgedDomainBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderAgedDomainResponse201
    """

    return sync_detailed(
        domain_id=domain_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderAgedDomainBody | Unset = UNSET,
) -> Response[Error | OrderAgedDomainResponse201]:
    """Ask about a personally handled aged domain — opens a support ticket in the caller's org.

     s1006 (owner D44): no payment is taken here; the ticket carries the domain, price and metrics and
    staff complete the purchase. Requires `tickets.reply` in the org (the org comes from the caller's
    scope or `X-Zinn-Org`). An unavailable domain is 404. AGEDORDER r2 (2026-12-14): only for a domain
    the checkout refuses as handled personally (`enquire_only`, or above the shop's self-serve ceiling);
    every other domain is bought in the checkout (`POST /v1/carts/{id}/lines`, kind `aged_domain`) and
    is refused here `409 refusal.agedDomains.useBuy`, so no ticket ever looks like an order that is not
    one.

    Args:
        domain_id (UUID):
        body (OrderAgedDomainBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OrderAgedDomainResponse201]
    """

    kwargs = _get_kwargs(
        domain_id=domain_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    domain_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: OrderAgedDomainBody | Unset = UNSET,
) -> Error | OrderAgedDomainResponse201 | None:
    """Ask about a personally handled aged domain — opens a support ticket in the caller's org.

     s1006 (owner D44): no payment is taken here; the ticket carries the domain, price and metrics and
    staff complete the purchase. Requires `tickets.reply` in the org (the org comes from the caller's
    scope or `X-Zinn-Org`). An unavailable domain is 404. AGEDORDER r2 (2026-12-14): only for a domain
    the checkout refuses as handled personally (`enquire_only`, or above the shop's self-serve ceiling);
    every other domain is bought in the checkout (`POST /v1/carts/{id}/lines`, kind `aged_domain`) and
    is refused here `409 refusal.agedDomains.useBuy`, so no ticket ever looks like an order that is not
    one.

    Args:
        domain_id (UUID):
        body (OrderAgedDomainBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OrderAgedDomainResponse201
    """

    return (
        await asyncio_detailed(
            domain_id=domain_id,
            client=client,
            body=body,
        )
    ).parsed
