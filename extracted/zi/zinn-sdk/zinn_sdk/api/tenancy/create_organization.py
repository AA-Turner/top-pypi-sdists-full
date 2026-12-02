from http import HTTPStatus
from typing import Any
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.organization import Organization
from ...models.organization_create import OrganizationCreate
from ...types import UNSET, Response, Unset


def _get_kwargs(
    *,
    body: OrganizationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}
    if not isinstance(idempotency_key, Unset):
        headers["Idempotency-Key"] = str(idempotency_key)

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/orgs",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | Organization | None:
    if response.status_code == 201:
        response_201 = Organization.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | Organization]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrganizationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Organization]:
    """Create an organization.

     Creates a child organization under the caller's org (reseller creating a client, etc.). Send an
    `Idempotency-Key` so retries never create duplicates (docs/09 §2). A client org needs the parent's
    plan to sell client accounts: a `client_orgs` cap with room, a reseller plan or trial, the
    `client_management` grant (agency and reseller plans) or an active reseller programme; otherwise 422
    `FEATURE_NOT_INCLUDED` (P4-099, docs/319 §6a). A full cap answers 422 `ALLOWANCE_EXCEEDED`.

    Args:
        idempotency_key (UUID | Unset):
        body (OrganizationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Organization]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: OrganizationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Organization | None:
    """Create an organization.

     Creates a child organization under the caller's org (reseller creating a client, etc.). Send an
    `Idempotency-Key` so retries never create duplicates (docs/09 §2). A client org needs the parent's
    plan to sell client accounts: a `client_orgs` cap with room, a reseller plan or trial, the
    `client_management` grant (agency and reseller plans) or an active reseller programme; otherwise 422
    `FEATURE_NOT_INCLUDED` (P4-099, docs/319 §6a). A full cap answers 422 `ALLOWANCE_EXCEEDED`.

    Args:
        idempotency_key (UUID | Unset):
        body (OrganizationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Organization
    """

    return sync_detailed(
        client=client,
        body=body,
        idempotency_key=idempotency_key,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: OrganizationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Response[Error | Organization]:
    """Create an organization.

     Creates a child organization under the caller's org (reseller creating a client, etc.). Send an
    `Idempotency-Key` so retries never create duplicates (docs/09 §2). A client org needs the parent's
    plan to sell client accounts: a `client_orgs` cap with room, a reseller plan or trial, the
    `client_management` grant (agency and reseller plans) or an active reseller programme; otherwise 422
    `FEATURE_NOT_INCLUDED` (P4-099, docs/319 §6a). A full cap answers 422 `ALLOWANCE_EXCEEDED`.

    Args:
        idempotency_key (UUID | Unset):
        body (OrganizationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | Organization]
    """

    kwargs = _get_kwargs(
        body=body,
        idempotency_key=idempotency_key,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: OrganizationCreate,
    idempotency_key: UUID | Unset = UNSET,
) -> Error | Organization | None:
    """Create an organization.

     Creates a child organization under the caller's org (reseller creating a client, etc.). Send an
    `Idempotency-Key` so retries never create duplicates (docs/09 §2). A client org needs the parent's
    plan to sell client accounts: a `client_orgs` cap with room, a reseller plan or trial, the
    `client_management` grant (agency and reseller plans) or an active reseller programme; otherwise 422
    `FEATURE_NOT_INCLUDED` (P4-099, docs/319 §6a). A full cap answers 422 `ALLOWANCE_EXCEEDED`.

    Args:
        idempotency_key (UUID | Unset):
        body (OrganizationCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | Organization
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
            idempotency_key=idempotency_key,
        )
    ).parsed
