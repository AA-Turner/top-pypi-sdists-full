from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.get_compute_server_plan_response_200 import GetComputeServerPlanResponse200
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/plan".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | GetComputeServerPlanResponse200 | None:
    if response.status_code == 200:
        response_200 = GetComputeServerPlanResponse200.from_dict(response.json())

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

    if response.status_code == 429:
        response_429 = Error.from_dict(response.json())

        return response_429

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | GetComputeServerPlanResponse200]:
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
) -> Response[Error | GetComputeServerPlanResponse200]:
    """What this machine costs, and what else it could have.

     Everything the "change what I am paying for" card renders: the paid options already on the machine,
    the ones it could still take, and whether its size can change at all.

    ⛔⛔ **Read `resizable` and `addons_removable` before rendering any control.** They are different
    answers on the two ranges and both are vendor facts, not preferences. A cloud server resizes in
    place and its extended-backup tier can be cancelled; a VPS can do neither - this platform publishes
    no operation that changes a VPS's processor or memory, and no way to remove one of its add-ons.
    `resize_reason` and `addons_removal_reason` carry the sentence to show instead of the control.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerPlanResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetComputeServerPlanResponse200 | None:
    """What this machine costs, and what else it could have.

     Everything the "change what I am paying for" card renders: the paid options already on the machine,
    the ones it could still take, and whether its size can change at all.

    ⛔⛔ **Read `resizable` and `addons_removable` before rendering any control.** They are different
    answers on the two ranges and both are vendor facts, not preferences. A cloud server resizes in
    place and its extended-backup tier can be cancelled; a VPS can do neither - this platform publishes
    no operation that changes a VPS's processor or memory, and no way to remove one of its add-ons.
    `resize_reason` and `addons_removal_reason` carry the sentence to show instead of the control.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerPlanResponse200
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | GetComputeServerPlanResponse200]:
    """What this machine costs, and what else it could have.

     Everything the "change what I am paying for" card renders: the paid options already on the machine,
    the ones it could still take, and whether its size can change at all.

    ⛔⛔ **Read `resizable` and `addons_removable` before rendering any control.** They are different
    answers on the two ranges and both are vendor facts, not preferences. A cloud server resizes in
    place and its extended-backup tier can be cancelled; a VPS can do neither - this platform publishes
    no operation that changes a VPS's processor or memory, and no way to remove one of its add-ons.
    `resize_reason` and `addons_removal_reason` carry the sentence to show instead of the control.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | GetComputeServerPlanResponse200]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | GetComputeServerPlanResponse200 | None:
    """What this machine costs, and what else it could have.

     Everything the "change what I am paying for" card renders: the paid options already on the machine,
    the ones it could still take, and whether its size can change at all.

    ⛔⛔ **Read `resizable` and `addons_removable` before rendering any control.** They are different
    answers on the two ranges and both are vendor facts, not preferences. A cloud server resizes in
    place and its extended-backup tier can be cancelled; a VPS can do neither - this platform publishes
    no operation that changes a VPS's processor or memory, and no way to remove one of its add-ons.
    `resize_reason` and `addons_removal_reason` carry the sentence to show instead of the control.
    Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | GetComputeServerPlanResponse200
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
