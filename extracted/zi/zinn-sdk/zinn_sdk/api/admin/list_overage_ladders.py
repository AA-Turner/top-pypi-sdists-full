from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_overage_ladders_response_200 import ListOverageLaddersResponse200
from ...types import Response


def _get_kwargs() -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/overage-ladders",
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListOverageLaddersResponse200 | None:
    if response.status_code == 200:
        response_200 = ListOverageLaddersResponse200.from_dict(response.json())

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
) -> Response[Error | ListOverageLaddersResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOverageLaddersResponse200]:
    """The bandwidth-overage ladders, with the version now in force (staff).

     Every bandwidth-overage ladder and its **active** version: the thresholds a machine is charged at,
    the hard ceiling that stops it regardless, how often the meter looks, and our cost per gigabyte per
    provider. Requires staff + `billing.entitlement.manage` — the same key as the dunning ladder,
    because publishing either decides when a paying customer's service stops.

    A ladder is resolved by **currency**: every figure on it is money, so a `$20` rung is not a `£20`
    rung. There is at most one active platform ladder per currency, and a reseller may own their own.

    ⛔ `rates` is our **cost**, not a customer price, and appears only on this staff payload — never on
    `getComputeServerOverage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOverageLaddersResponse200]
    """

    kwargs = _get_kwargs()

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOverageLaddersResponse200 | None:
    """The bandwidth-overage ladders, with the version now in force (staff).

     Every bandwidth-overage ladder and its **active** version: the thresholds a machine is charged at,
    the hard ceiling that stops it regardless, how often the meter looks, and our cost per gigabyte per
    provider. Requires staff + `billing.entitlement.manage` — the same key as the dunning ladder,
    because publishing either decides when a paying customer's service stops.

    A ladder is resolved by **currency**: every figure on it is money, so a `$20` rung is not a `£20`
    rung. There is at most one active platform ladder per currency, and a reseller may own their own.

    ⛔ `rates` is our **cost**, not a customer price, and appears only on this staff payload — never on
    `getComputeServerOverage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOverageLaddersResponse200
    """

    return sync_detailed(
        client=client,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | ListOverageLaddersResponse200]:
    """The bandwidth-overage ladders, with the version now in force (staff).

     Every bandwidth-overage ladder and its **active** version: the thresholds a machine is charged at,
    the hard ceiling that stops it regardless, how often the meter looks, and our cost per gigabyte per
    provider. Requires staff + `billing.entitlement.manage` — the same key as the dunning ladder,
    because publishing either decides when a paying customer's service stops.

    A ladder is resolved by **currency**: every figure on it is money, so a `$20` rung is not a `£20`
    rung. There is at most one active platform ladder per currency, and a reseller may own their own.

    ⛔ `rates` is our **cost**, not a customer price, and appears only on this staff payload — never on
    `getComputeServerOverage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListOverageLaddersResponse200]
    """

    kwargs = _get_kwargs()

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
) -> Error | ListOverageLaddersResponse200 | None:
    """The bandwidth-overage ladders, with the version now in force (staff).

     Every bandwidth-overage ladder and its **active** version: the thresholds a machine is charged at,
    the hard ceiling that stops it regardless, how often the meter looks, and our cost per gigabyte per
    provider. Requires staff + `billing.entitlement.manage` — the same key as the dunning ladder,
    because publishing either decides when a paying customer's service stops.

    A ladder is resolved by **currency**: every figure on it is money, so a `$20` rung is not a `£20`
    rung. There is at most one active platform ladder per currency, and a reseller may own their own.

    ⛔ `rates` is our **cost**, not a customer price, and appears only on this staff payload — never on
    `getComputeServerOverage`.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListOverageLaddersResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
        )
    ).parsed
