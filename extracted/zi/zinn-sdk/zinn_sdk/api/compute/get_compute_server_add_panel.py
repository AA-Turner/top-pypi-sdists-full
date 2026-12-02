from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_add_panel_status import ComputeAddPanelStatus
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/compute/servers/{server_id}/panel".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeAddPanelStatus | Error | None:
    if response.status_code == 200:
        response_200 = ComputeAddPanelStatus.from_dict(response.json())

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

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeAddPanelStatus | Error]:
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
) -> Response[ComputeAddPanelStatus | Error]:
    """Whether the Zinn® panel can be added to this server now, and why not.

     P3-008 (cloud panel lane D). `available` is true when the panel can go on this machine now.
    Otherwise `reason` names why, one of `not_active`, `suspended`, `cluster`, `already` (the panel is
    on it or being added), `failed` (an earlier attempt failed: a support case, not offered again here),
    `standing` (the account is not in good standing), `not_offered`, `windows`, `range`, `small` (under
    2 GB of memory), `starter` (a Docker or Kubernetes starter), `other_panel` (a Plesk licence),
    `cloudlinux` or `image` (an operating system the panel is not proven on yet). `panel_state` and
    `panel_message` are the server's own (`ComputeServer`). Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeAddPanelStatus | Error]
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
) -> ComputeAddPanelStatus | Error | None:
    """Whether the Zinn® panel can be added to this server now, and why not.

     P3-008 (cloud panel lane D). `available` is true when the panel can go on this machine now.
    Otherwise `reason` names why, one of `not_active`, `suspended`, `cluster`, `already` (the panel is
    on it or being added), `failed` (an earlier attempt failed: a support case, not offered again here),
    `standing` (the account is not in good standing), `not_offered`, `windows`, `range`, `small` (under
    2 GB of memory), `starter` (a Docker or Kubernetes starter), `other_panel` (a Plesk licence),
    `cloudlinux` or `image` (an operating system the panel is not proven on yet). `panel_state` and
    `panel_message` are the server's own (`ComputeServer`). Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeAddPanelStatus | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ComputeAddPanelStatus | Error]:
    """Whether the Zinn® panel can be added to this server now, and why not.

     P3-008 (cloud panel lane D). `available` is true when the panel can go on this machine now.
    Otherwise `reason` names why, one of `not_active`, `suspended`, `cluster`, `already` (the panel is
    on it or being added), `failed` (an earlier attempt failed: a support case, not offered again here),
    `standing` (the account is not in good standing), `not_offered`, `windows`, `range`, `small` (under
    2 GB of memory), `starter` (a Docker or Kubernetes starter), `other_panel` (a Plesk licence),
    `cloudlinux` or `image` (an operating system the panel is not proven on yet). `panel_state` and
    `panel_message` are the server's own (`ComputeServer`). Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeAddPanelStatus | Error]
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
) -> ComputeAddPanelStatus | Error | None:
    """Whether the Zinn® panel can be added to this server now, and why not.

     P3-008 (cloud panel lane D). `available` is true when the panel can go on this machine now.
    Otherwise `reason` names why, one of `not_active`, `suspended`, `cluster`, `already` (the panel is
    on it or being added), `failed` (an earlier attempt failed: a support case, not offered again here),
    `standing` (the account is not in good standing), `not_offered`, `windows`, `range`, `small` (under
    2 GB of memory), `starter` (a Docker or Kubernetes starter), `other_panel` (a Plesk licence),
    `cloudlinux` or `image` (an operating system the panel is not proven on yet). `panel_state` and
    `panel_message` are the server's own (`ComputeServer`). Requires `sites.view`.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeAddPanelStatus | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
        )
    ).parsed
