from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.list_provider_account_assignments_response_200 import ListProviderAccountAssignmentsResponse200
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    category: str | Unset = UNSET,
    account_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["category"] = category

    json_account_id: str | Unset = UNSET
    if not isinstance(account_id, Unset):
        json_account_id = str(account_id)
    params["account_id"] = json_account_id

    json_org_id: str | Unset = UNSET
    if not isinstance(org_id, Unset):
        json_org_id = str(org_id)
    params["org_id"] = json_org_id

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/provider-accounts/assignments",
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ListProviderAccountAssignmentsResponse200 | None:
    if response.status_code == 200:
        response_200 = ListProviderAccountAssignmentsResponse200.from_dict(response.json())

        return response_200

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
) -> Response[Error | ListProviderAccountAssignmentsResponse200]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    account_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListProviderAccountAssignmentsResponse200]:
    """List which subject sits on which provider account.

     The pool's placements — written only by the footprint balancer, and until now readable by nothing.
    Answers "which of my accounts is this customer's estate spread across", which is the question the
    Footprint-Free line exists to make a good answer to. Newest first, capped at 200; narrow it with the
    filters.

    Args:
        category (str | Unset):
        account_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListProviderAccountAssignmentsResponse200]
    """

    kwargs = _get_kwargs(
        category=category,
        account_id=account_id,
        org_id=org_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    account_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ListProviderAccountAssignmentsResponse200 | None:
    """List which subject sits on which provider account.

     The pool's placements — written only by the footprint balancer, and until now readable by nothing.
    Answers "which of my accounts is this customer's estate spread across", which is the question the
    Footprint-Free line exists to make a good answer to. Newest first, capped at 200; narrow it with the
    filters.

    Args:
        category (str | Unset):
        account_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListProviderAccountAssignmentsResponse200
    """

    return sync_detailed(
        client=client,
        category=category,
        account_id=account_id,
        org_id=org_id,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    account_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Response[Error | ListProviderAccountAssignmentsResponse200]:
    """List which subject sits on which provider account.

     The pool's placements — written only by the footprint balancer, and until now readable by nothing.
    Answers "which of my accounts is this customer's estate spread across", which is the question the
    Footprint-Free line exists to make a good answer to. Newest first, capped at 200; narrow it with the
    filters.

    Args:
        category (str | Unset):
        account_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ListProviderAccountAssignmentsResponse200]
    """

    kwargs = _get_kwargs(
        category=category,
        account_id=account_id,
        org_id=org_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    category: str | Unset = UNSET,
    account_id: UUID | Unset = UNSET,
    org_id: UUID | Unset = UNSET,
) -> Error | ListProviderAccountAssignmentsResponse200 | None:
    """List which subject sits on which provider account.

     The pool's placements — written only by the footprint balancer, and until now readable by nothing.
    Answers "which of my accounts is this customer's estate spread across", which is the question the
    Footprint-Free line exists to make a good answer to. Newest first, capped at 200; narrow it with the
    filters.

    Args:
        category (str | Unset):
        account_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.
        org_id (UUID | Unset): UUIDv7 identifier — sortable by creation time (docs/02 §8).
            Example: 0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ListProviderAccountAssignmentsResponse200
    """

    return (
        await asyncio_detailed(
            client=client,
            category=category,
            account_id=account_id,
            org_id=org_id,
        )
    ).parsed
