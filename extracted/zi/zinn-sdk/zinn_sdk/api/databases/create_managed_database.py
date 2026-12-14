from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.managed_database import ManagedDatabase
from ...models.managed_database_create import ManagedDatabaseCreate
from ...types import Response


def _get_kwargs(
    *,
    body: ManagedDatabaseCreate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/databases",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ManagedDatabase | None:
    if response.status_code == 201:
        response_201 = ManagedDatabase.from_dict(response.json())

        return response_201

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | ManagedDatabase]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseCreate,
) -> Response[Error | ManagedDatabase]:
    """Validate a managed database, and say where to buy it.

     ⛔ **This endpoint creates a database ONLY for an org on a live Managed Database trial** (TRIALGAPS,
    `database_7day`): ONE database of a size the trial names (the smallest single-instance size of each
    engine), answered `201` with the database, building. Every other create answers `422`: a database is
    bought through the basket, and buying the trial's size adopts it. Until 2026-09-05 it created a real
    cluster for nothing: no order, no invoice, no subscription and no charge, so a customer could run a
    highly-available database that never appeared on any bill.

    A managed database is **bought**: `POST /v1/carts/{cartId}/lines` with `kind=managed_database` and a
    `database` block, then checkout. Fulfilment creates the instance in `provisioning` and starts the
    Temporal workflow that builds it.

    The request is still **validated first**, so a caller learns *why* it would be refused before it
    goes to the basket and pays: the account is not in good standing, the label is blank or already used
    in this organisation, the size is not on sale, the engine or version is not one we run, the size
    belongs to a different engine, or the organisation already holds the self-service maximum. Only when
    all of that passes does it answer with the `PURCHASE_REQUIRED` code that names the basket.

    Gated on `databases.manage` in addition to `databases.view`.

    Args:
        body (ManagedDatabaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseCreate,
) -> Error | ManagedDatabase | None:
    """Validate a managed database, and say where to buy it.

     ⛔ **This endpoint creates a database ONLY for an org on a live Managed Database trial** (TRIALGAPS,
    `database_7day`): ONE database of a size the trial names (the smallest single-instance size of each
    engine), answered `201` with the database, building. Every other create answers `422`: a database is
    bought through the basket, and buying the trial's size adopts it. Until 2026-09-05 it created a real
    cluster for nothing: no order, no invoice, no subscription and no charge, so a customer could run a
    highly-available database that never appeared on any bill.

    A managed database is **bought**: `POST /v1/carts/{cartId}/lines` with `kind=managed_database` and a
    `database` block, then checkout. Fulfilment creates the instance in `provisioning` and starts the
    Temporal workflow that builds it.

    The request is still **validated first**, so a caller learns *why* it would be refused before it
    goes to the basket and pays: the account is not in good standing, the label is blank or already used
    in this organisation, the size is not on sale, the engine or version is not one we run, the size
    belongs to a different engine, or the organisation already holds the self-service maximum. Only when
    all of that passes does it answer with the `PURCHASE_REQUIRED` code that names the basket.

    Gated on `databases.manage` in addition to `databases.view`.

    Args:
        body (ManagedDatabaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabase
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseCreate,
) -> Response[Error | ManagedDatabase]:
    """Validate a managed database, and say where to buy it.

     ⛔ **This endpoint creates a database ONLY for an org on a live Managed Database trial** (TRIALGAPS,
    `database_7day`): ONE database of a size the trial names (the smallest single-instance size of each
    engine), answered `201` with the database, building. Every other create answers `422`: a database is
    bought through the basket, and buying the trial's size adopts it. Until 2026-09-05 it created a real
    cluster for nothing: no order, no invoice, no subscription and no charge, so a customer could run a
    highly-available database that never appeared on any bill.

    A managed database is **bought**: `POST /v1/carts/{cartId}/lines` with `kind=managed_database` and a
    `database` block, then checkout. Fulfilment creates the instance in `provisioning` and starts the
    Temporal workflow that builds it.

    The request is still **validated first**, so a caller learns *why* it would be refused before it
    goes to the basket and pays: the account is not in good standing, the label is blank or already used
    in this organisation, the size is not on sale, the engine or version is not one we run, the size
    belongs to a different engine, or the organisation already holds the self-service maximum. Only when
    all of that passes does it answer with the `PURCHASE_REQUIRED` code that names the basket.

    Gated on `databases.manage` in addition to `databases.view`.

    Args:
        body (ManagedDatabaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ManagedDatabase]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: ManagedDatabaseCreate,
) -> Error | ManagedDatabase | None:
    """Validate a managed database, and say where to buy it.

     ⛔ **This endpoint creates a database ONLY for an org on a live Managed Database trial** (TRIALGAPS,
    `database_7day`): ONE database of a size the trial names (the smallest single-instance size of each
    engine), answered `201` with the database, building. Every other create answers `422`: a database is
    bought through the basket, and buying the trial's size adopts it. Until 2026-09-05 it created a real
    cluster for nothing: no order, no invoice, no subscription and no charge, so a customer could run a
    highly-available database that never appeared on any bill.

    A managed database is **bought**: `POST /v1/carts/{cartId}/lines` with `kind=managed_database` and a
    `database` block, then checkout. Fulfilment creates the instance in `provisioning` and starts the
    Temporal workflow that builds it.

    The request is still **validated first**, so a caller learns *why* it would be refused before it
    goes to the basket and pays: the account is not in good standing, the label is blank or already used
    in this organisation, the size is not on sale, the engine or version is not one we run, the size
    belongs to a different engine, or the organisation already holds the self-service maximum. Only when
    all of that passes does it answer with the `PURCHASE_REQUIRED` code that names the basket.

    Gated on `databases.manage` in addition to `databases.view`.

    Args:
        body (ManagedDatabaseCreate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ManagedDatabase
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
