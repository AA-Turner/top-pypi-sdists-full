from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_list_vendor_billing_refusals_response_200 import AdminListVendorBillingRefusalsResponse200
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    resolved: bool | Unset = UNSET,
    vendor: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["resolved"] = resolved

    params["vendor"] = vendor

    params["cursor"] = cursor

    params["limit"] = limit

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/vendor-billing-refusals",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminListVendorBillingRefusalsResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminListVendorBillingRefusalsResponse200.from_dict(response.json())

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
) -> Response[AdminListVendorBillingRefusalsResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    resolved: bool | Unset = UNSET,
    vendor: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListVendorBillingRefusalsResponse200 | Error]:
    """Provisioning calls refused for a billing reason (staff).

     Every paid provisioning call the money side refused, newest first. This is the surface half of
    `VendorBillingRefusalOpen`, which wakes an operator at any hour — an alert whose only instruction is
    "go and look" has to have somewhere to send them, and before this the only trace of a refused order
    was a `ComputeServer` in `failed` with a sentence in its `message`.

    Two causes, kept apart because they need different actions. `category: vendor_refused` means the
    vendor was called and declined for payment — measured against the live upstream hosting account on
    2026-08-09, `addCloudServer` at a `0.00` reseller balance answers `400
    {"error":{"code":2104,"message":"No balance available"}}` — so an order died at the vendor and a
    customer is waiting. `category: preflight` means the engine refused **before** calling, on a balance
    it had already read: nothing was charged and no order was lost.

    ⛔ Defaults to **unresolved only**, which is the state the alert fires on. Pass `?resolved=1` for the
    history an operator needs when asking "has this happened before?". Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        resolved (bool | Unset):
        vendor (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListVendorBillingRefusalsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        resolved=resolved,
        vendor=vendor,
        cursor=cursor,
        limit=limit,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    resolved: bool | Unset = UNSET,
    vendor: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListVendorBillingRefusalsResponse200 | Error | None:
    """Provisioning calls refused for a billing reason (staff).

     Every paid provisioning call the money side refused, newest first. This is the surface half of
    `VendorBillingRefusalOpen`, which wakes an operator at any hour — an alert whose only instruction is
    "go and look" has to have somewhere to send them, and before this the only trace of a refused order
    was a `ComputeServer` in `failed` with a sentence in its `message`.

    Two causes, kept apart because they need different actions. `category: vendor_refused` means the
    vendor was called and declined for payment — measured against the live upstream hosting account on
    2026-08-09, `addCloudServer` at a `0.00` reseller balance answers `400
    {"error":{"code":2104,"message":"No balance available"}}` — so an order died at the vendor and a
    customer is waiting. `category: preflight` means the engine refused **before** calling, on a balance
    it had already read: nothing was charged and no order was lost.

    ⛔ Defaults to **unresolved only**, which is the state the alert fires on. Pass `?resolved=1` for the
    history an operator needs when asking "has this happened before?". Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        resolved (bool | Unset):
        vendor (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListVendorBillingRefusalsResponse200 | Error
    """

    return sync_detailed(
        client=client,
        resolved=resolved,
        vendor=vendor,
        cursor=cursor,
        limit=limit,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    resolved: bool | Unset = UNSET,
    vendor: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> Response[AdminListVendorBillingRefusalsResponse200 | Error]:
    """Provisioning calls refused for a billing reason (staff).

     Every paid provisioning call the money side refused, newest first. This is the surface half of
    `VendorBillingRefusalOpen`, which wakes an operator at any hour — an alert whose only instruction is
    "go and look" has to have somewhere to send them, and before this the only trace of a refused order
    was a `ComputeServer` in `failed` with a sentence in its `message`.

    Two causes, kept apart because they need different actions. `category: vendor_refused` means the
    vendor was called and declined for payment — measured against the live upstream hosting account on
    2026-08-09, `addCloudServer` at a `0.00` reseller balance answers `400
    {"error":{"code":2104,"message":"No balance available"}}` — so an order died at the vendor and a
    customer is waiting. `category: preflight` means the engine refused **before** calling, on a balance
    it had already read: nothing was charged and no order was lost.

    ⛔ Defaults to **unresolved only**, which is the state the alert fires on. Pass `?resolved=1` for the
    history an operator needs when asking "has this happened before?". Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        resolved (bool | Unset):
        vendor (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminListVendorBillingRefusalsResponse200 | Error]
    """

    kwargs = _get_kwargs(
        resolved=resolved,
        vendor=vendor,
        cursor=cursor,
        limit=limit,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    resolved: bool | Unset = UNSET,
    vendor: str | Unset = UNSET,
    cursor: str | Unset = UNSET,
    limit: int | Unset = 50,
) -> AdminListVendorBillingRefusalsResponse200 | Error | None:
    """Provisioning calls refused for a billing reason (staff).

     Every paid provisioning call the money side refused, newest first. This is the surface half of
    `VendorBillingRefusalOpen`, which wakes an operator at any hour — an alert whose only instruction is
    "go and look" has to have somewhere to send them, and before this the only trace of a refused order
    was a `ComputeServer` in `failed` with a sentence in its `message`.

    Two causes, kept apart because they need different actions. `category: vendor_refused` means the
    vendor was called and declined for payment — measured against the live upstream hosting account on
    2026-08-09, `addCloudServer` at a `0.00` reseller balance answers `400
    {"error":{"code":2104,"message":"No balance available"}}` — so an order died at the vendor and a
    customer is waiting. `category: preflight` means the engine refused **before** calling, on a balance
    it had already read: nothing was charged and no order was lost.

    ⛔ Defaults to **unresolved only**, which is the state the alert fires on. Pass `?resolved=1` for the
    history an operator needs when asking "has this happened before?". Requires staff +
    `platform.provider_accounts.manage`.

    Args:
        resolved (bool | Unset):
        vendor (str | Unset):
        cursor (str | Unset):
        limit (int | Unset):  Default: 50.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminListVendorBillingRefusalsResponse200 | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            resolved=resolved,
            vendor=vendor,
            cursor=cursor,
            limit=limit,
        )
    ).parsed
