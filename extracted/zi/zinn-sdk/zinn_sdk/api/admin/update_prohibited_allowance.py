from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.prohibited_allowance import ProhibitedAllowance
from ...models.prohibited_allowance_update import ProhibitedAllowanceUpdate
from ...types import Response


def _get_kwargs(
    allowance_id: UUID,
    *,
    body: ProhibitedAllowanceUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/admin/marketplace/prohibited-allowances/{allowance_id}".format(
            allowance_id=quote(str(allowance_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | ProhibitedAllowance | None:
    if response.status_code == 200:
        response_200 = ProhibitedAllowance.from_dict(response.json())

        return response_200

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
) -> Response[Error | ProhibitedAllowance]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    allowance_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceUpdate,
) -> Response[Error | ProhibitedAllowance]:
    """Edit an allowance (staff).

     Any subset. Audit-logged with the before and after, like every policy edit.

    Args:
        allowance_id (UUID):
        body (ProhibitedAllowanceUpdate): Any subset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedAllowance]
    """

    kwargs = _get_kwargs(
        allowance_id=allowance_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    allowance_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceUpdate,
) -> Error | ProhibitedAllowance | None:
    """Edit an allowance (staff).

     Any subset. Audit-logged with the before and after, like every policy edit.

    Args:
        allowance_id (UUID):
        body (ProhibitedAllowanceUpdate): Any subset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedAllowance
    """

    return sync_detailed(
        allowance_id=allowance_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    allowance_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceUpdate,
) -> Response[Error | ProhibitedAllowance]:
    """Edit an allowance (staff).

     Any subset. Audit-logged with the before and after, like every policy edit.

    Args:
        allowance_id (UUID):
        body (ProhibitedAllowanceUpdate): Any subset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | ProhibitedAllowance]
    """

    kwargs = _get_kwargs(
        allowance_id=allowance_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    allowance_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ProhibitedAllowanceUpdate,
) -> Error | ProhibitedAllowance | None:
    """Edit an allowance (staff).

     Any subset. Audit-logged with the before and after, like every policy edit.

    Args:
        allowance_id (UUID):
        body (ProhibitedAllowanceUpdate): Any subset.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | ProhibitedAllowance
    """

    return (
        await asyncio_detailed(
            allowance_id=allowance_id,
            client=client,
            body=body,
        )
    ).parsed
