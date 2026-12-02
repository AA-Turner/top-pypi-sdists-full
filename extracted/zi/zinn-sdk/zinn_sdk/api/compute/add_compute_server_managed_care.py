from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.add_compute_server_managed_care_body import AddComputeServerManagedCareBody
from ...models.add_compute_server_managed_care_response_201 import AddComputeServerManagedCareResponse201
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    server_id: UUID,
    *,
    body: AddComputeServerManagedCareBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/managed-care".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AddComputeServerManagedCareResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = AddComputeServerManagedCareResponse201.from_dict(response.json())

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
) -> Response[AddComputeServerManagedCareResponse201 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddComputeServerManagedCareBody | Unset = UNSET,
) -> Response[AddComputeServerManagedCareResponse201 | Error]:
    """Add managed care to this machine.

     Moves the machine's recurring price up by the live `managed` row from the next period and the rest
    of the current one is charged pro rata; audit-logged `compute.managed_care.add`. Care is its own
    lane (`slot=care`), so it coexists with a software add-on (CloudLinux, Plesk, …). Requires
    `sites.view` and `billing.payment.manage`. `422` when the machine already has care or is not on a
    range we can look after.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddComputeServerManagedCareBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddComputeServerManagedCareResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddComputeServerManagedCareBody | Unset = UNSET,
) -> AddComputeServerManagedCareResponse201 | Error | None:
    """Add managed care to this machine.

     Moves the machine's recurring price up by the live `managed` row from the next period and the rest
    of the current one is charged pro rata; audit-logged `compute.managed_care.add`. Care is its own
    lane (`slot=care`), so it coexists with a software add-on (CloudLinux, Plesk, …). Requires
    `sites.view` and `billing.payment.manage`. `422` when the machine already has care or is not on a
    range we can look after.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddComputeServerManagedCareBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddComputeServerManagedCareResponse201 | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddComputeServerManagedCareBody | Unset = UNSET,
) -> Response[AddComputeServerManagedCareResponse201 | Error]:
    """Add managed care to this machine.

     Moves the machine's recurring price up by the live `managed` row from the next period and the rest
    of the current one is charged pro rata; audit-logged `compute.managed_care.add`. Care is its own
    lane (`slot=care`), so it coexists with a software add-on (CloudLinux, Plesk, …). Requires
    `sites.view` and `billing.payment.manage`. `422` when the machine already has care or is not on a
    range we can look after.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddComputeServerManagedCareBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AddComputeServerManagedCareResponse201 | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: AddComputeServerManagedCareBody | Unset = UNSET,
) -> AddComputeServerManagedCareResponse201 | Error | None:
    """Add managed care to this machine.

     Moves the machine's recurring price up by the live `managed` row from the next period and the rest
    of the current one is charged pro rata; audit-logged `compute.managed_care.add`. Care is its own
    lane (`slot=care`), so it coexists with a software add-on (CloudLinux, Plesk, …). Requires
    `sites.view` and `billing.payment.manage`. `422` when the machine already has care or is not on a
    range we can look after.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (AddComputeServerManagedCareBody | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AddComputeServerManagedCareResponse201 | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
