from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.entitlement_usage import EntitlementUsage
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/entitlements",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> EntitlementUsage | Error | None:
    if response.status_code == 200:
        response_200 = EntitlementUsage.from_dict(response.json())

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
) -> Response[EntitlementUsage | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EntitlementUsage | Error]:
    """What this organization's plan grants, and how much of it is used.

     The customer-facing half of entitlement enforcement (#2726). Returns every **counted allowance** the
    engine refuses on — with `used`, `limit` and `remaining` — and every **boolean feature** it gates
    on, marked included or not.

    A cap the engine refuses on and the customer cannot see is a cap nobody can plan around: the first
    they learn of it is the moment it stops them. So the numbers here are the same numbers the refusal
    quotes.

    `limit` distinguishes three states (docs/144 §1) and they are **not** interchangeable: `-1` means
    the plan sold "unlimited" and says so; a non-negative integer is a real cap; **`null` means the plan
    states no cap at all**, which is neither a promise nor a limit and is the normal case — only 8 of
    134 live plans state `team_seats`. `enforced` is the single field a client should branch on to
    decide whether to draw a usage bar.

    Resolution walks the organization tree: a reseller's client org holds no subscription of its own, so
    the answer comes from the nearest ancestor that grants one, and `entitling_org_id` names it.
    Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntitlementUsage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EntitlementUsage | Error | None:
    """What this organization's plan grants, and how much of it is used.

     The customer-facing half of entitlement enforcement (#2726). Returns every **counted allowance** the
    engine refuses on — with `used`, `limit` and `remaining` — and every **boolean feature** it gates
    on, marked included or not.

    A cap the engine refuses on and the customer cannot see is a cap nobody can plan around: the first
    they learn of it is the moment it stops them. So the numbers here are the same numbers the refusal
    quotes.

    `limit` distinguishes three states (docs/144 §1) and they are **not** interchangeable: `-1` means
    the plan sold "unlimited" and says so; a non-negative integer is a real cap; **`null` means the plan
    states no cap at all**, which is neither a promise nor a limit and is the normal case — only 8 of
    134 live plans state `team_seats`. `enforced` is the single field a client should branch on to
    decide whether to draw a usage bar.

    Resolution walks the organization tree: a reseller's client org holds no subscription of its own, so
    the answer comes from the nearest ancestor that grants one, and `entitling_org_id` names it.
    Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntitlementUsage | Error
    """

    return sync_detailed(
        client=client,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> Response[EntitlementUsage | Error]:
    """What this organization's plan grants, and how much of it is used.

     The customer-facing half of entitlement enforcement (#2726). Returns every **counted allowance** the
    engine refuses on — with `used`, `limit` and `remaining` — and every **boolean feature** it gates
    on, marked included or not.

    A cap the engine refuses on and the customer cannot see is a cap nobody can plan around: the first
    they learn of it is the moment it stops them. So the numbers here are the same numbers the refusal
    quotes.

    `limit` distinguishes three states (docs/144 §1) and they are **not** interchangeable: `-1` means
    the plan sold "unlimited" and says so; a non-negative integer is a real cap; **`null` means the plan
    states no cap at all**, which is neither a promise nor a limit and is the normal case — only 8 of
    134 live plans state `team_seats`. `enforced` is the single field a client should branch on to
    decide whether to draw a usage bar.

    Resolution walks the organization tree: a reseller's client org holds no subscription of its own, so
    the answer comes from the nearest ancestor that grants one, and `entitling_org_id` names it.
    Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[EntitlementUsage | Error]
    """

    kwargs = _get_kwargs(
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    org_id: UUID | Unset = UNSET,
) -> EntitlementUsage | Error | None:
    """What this organization's plan grants, and how much of it is used.

     The customer-facing half of entitlement enforcement (#2726). Returns every **counted allowance** the
    engine refuses on — with `used`, `limit` and `remaining` — and every **boolean feature** it gates
    on, marked included or not.

    A cap the engine refuses on and the customer cannot see is a cap nobody can plan around: the first
    they learn of it is the moment it stops them. So the numbers here are the same numbers the refusal
    quotes.

    `limit` distinguishes three states (docs/144 §1) and they are **not** interchangeable: `-1` means
    the plan sold "unlimited" and says so; a non-negative integer is a real cap; **`null` means the plan
    states no cap at all**, which is neither a promise nor a limit and is the normal case — only 8 of
    134 live plans state `team_seats`. `enforced` is the single field a client should branch on to
    decide whether to draw a usage bar.

    Resolution walks the organization tree: a reseller's client org holds no subscription of its own, so
    the answer comes from the nearest ancestor that grants one, and `entitling_org_id` names it.
    Requires `billing.view`.

    Args:
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        EntitlementUsage | Error
    """

    return (
        await asyncio_detailed(
            client=client,
            org_id=org_id,
        )
    ).parsed
