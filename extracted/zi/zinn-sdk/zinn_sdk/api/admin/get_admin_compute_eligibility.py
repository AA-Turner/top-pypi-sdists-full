from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_compute_eligibility_detail_envelope import AdminComputeEligibilityDetailEnvelope
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    org_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/compute/eligibility/{org_id}".format(
            org_id=quote(str(org_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminComputeEligibilityDetailEnvelope | Error | None:
    if response.status_code == 200:
        response_200 = AdminComputeEligibilityDetailEnvelope.from_dict(response.json())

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
) -> Response[AdminComputeEligibilityDetailEnvelope | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminComputeEligibilityDetailEnvelope | Error]:
    """One account's standing on our cloud, as the order gate sees it.

     The verification file plus what the gate measures now: whether an owner's email and a card are
    verified, the account's standing, its limits and what it runs against them. ⛔ Reading never records
    a signal — looking at an account must not change it. Requires the staff key `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityDetailEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminComputeEligibilityDetailEnvelope | Error | None:
    """One account's standing on our cloud, as the order gate sees it.

     The verification file plus what the gate measures now: whether an owner's email and a card are
    verified, the account's standing, its limits and what it runs against them. ⛔ Reading never records
    a signal — looking at an account must not change it. Requires the staff key `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityDetailEnvelope | Error
    """

    return sync_detailed(
        org_id=org_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminComputeEligibilityDetailEnvelope | Error]:
    """One account's standing on our cloud, as the order gate sees it.

     The verification file plus what the gate measures now: whether an owner's email and a card are
    verified, the account's standing, its limits and what it runs against them. ⛔ Reading never records
    a signal — looking at an account must not change it. Requires the staff key `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminComputeEligibilityDetailEnvelope | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    org_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminComputeEligibilityDetailEnvelope | Error | None:
    """One account's standing on our cloud, as the order gate sees it.

     The verification file plus what the gate measures now: whether an owner's email and a card are
    verified, the account's standing, its limits and what it runs against them. ⛔ Reading never records
    a signal — looking at an account must not change it. Requires the staff key `customer.view`.

    Args:
        org_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminComputeEligibilityDetailEnvelope | Error
    """

    return (
        await asyncio_detailed(
            org_id=org_id,
            client=client,
        )
    ).parsed
