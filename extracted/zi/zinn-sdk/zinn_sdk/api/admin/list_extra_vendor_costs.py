from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_extra_vendor_costs_response_200 import ListExtraVendorCostsResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/extras/vendor-costs",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListExtraVendorCostsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListExtraVendorCostsResponse200.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ListExtraVendorCostsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListExtraVendorCostsResponse200]:
    """Every recurring add-on and what a supplier bills us for it (staff).

     What each recurring add-on costs **us** per period, and therefore which dunning ladder its unpaid
    renewal climbs. Requires staff + `billing.entitlement.manage` — the same key as publishing a ladder,
    because it decides the same thing.

    Owner ruling 2026-09-15: a service a supplier bills us for stops the moment a customer's renewal
    declines, rather than after a grace ladder. Nothing on this estate could answer *"do we get a bill
    for this add-on?"* until this, so every recurring add-on climbed the grace ladder and we went on
    paying its supplier for customers who had stopped paying us.

    `vendor_cost_minor: null` means **unrecorded**, never free: an add-on with no recorded cost keeps
    today's grace ladder exactly. Recording a cost is what opts one row into the instant stop.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExtraVendorCostsResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListExtraVendorCostsResponse200 | None:
    """Every recurring add-on and what a supplier bills us for it (staff).

     What each recurring add-on costs **us** per period, and therefore which dunning ladder its unpaid
    renewal climbs. Requires staff + `billing.entitlement.manage` — the same key as publishing a ladder,
    because it decides the same thing.

    Owner ruling 2026-09-15: a service a supplier bills us for stops the moment a customer's renewal
    declines, rather than after a grace ladder. Nothing on this estate could answer *"do we get a bill
    for this add-on?"* until this, so every recurring add-on climbed the grace ladder and we went on
    paying its supplier for customers who had stopped paying us.

    `vendor_cost_minor: null` means **unrecorded**, never free: an add-on with no recorded cost keeps
    today's grace ladder exactly. Recording a cost is what opts one row into the instant stop.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExtraVendorCostsResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListExtraVendorCostsResponse200]:
    """Every recurring add-on and what a supplier bills us for it (staff).

     What each recurring add-on costs **us** per period, and therefore which dunning ladder its unpaid
    renewal climbs. Requires staff + `billing.entitlement.manage` — the same key as publishing a ladder,
    because it decides the same thing.

    Owner ruling 2026-09-15: a service a supplier bills us for stops the moment a customer's renewal
    declines, rather than after a grace ladder. Nothing on this estate could answer *"do we get a bill
    for this add-on?"* until this, so every recurring add-on climbed the grace ladder and we went on
    paying its supplier for customers who had stopped paying us.

    `vendor_cost_minor: null` means **unrecorded**, never free: an add-on with no recorded cost keeps
    today's grace ladder exactly. Recording a cost is what opts one row into the instant stop.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListExtraVendorCostsResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListExtraVendorCostsResponse200 | None:
    """Every recurring add-on and what a supplier bills us for it (staff).

     What each recurring add-on costs **us** per period, and therefore which dunning ladder its unpaid
    renewal climbs. Requires staff + `billing.entitlement.manage` — the same key as publishing a ladder,
    because it decides the same thing.

    Owner ruling 2026-09-15: a service a supplier bills us for stops the moment a customer's renewal
    declines, rather than after a grace ladder. Nothing on this estate could answer *"do we get a bill
    for this add-on?"* until this, so every recurring add-on climbed the grace ladder and we went on
    paying its supplier for customers who had stopped paying us.

    `vendor_cost_minor: null` means **unrecorded**, never free: an add-on with no recorded cost keeps
    today's grace ladder exactly. Recording a cost is what opts one row into the instant stop.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListExtraVendorCostsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
