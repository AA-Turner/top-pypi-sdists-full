from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_release_own_plugin_halt_response_200 import AdminReleaseOwnPluginHaltResponse200
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    halt_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugin-updates/halts/{halt_id}/release".format(
            halt_id=quote(str(halt_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminReleaseOwnPluginHaltResponse200 | Error | None:
    if response.status_code == 200:
        response_200 = AdminReleaseOwnPluginHaltResponse200.from_dict(response.json())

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
) -> Response[AdminReleaseOwnPluginHaltResponse200 | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    halt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminReleaseOwnPluginHaltResponse200 | Error]:
    """Let a halted plugin version be offered again (staff).

     A version rolled back on a staff/test site, or on two customer sites, is halted everywhere.
    Releasing the halt offers it again — to sites it has not already been rolled back on. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        halt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReleaseOwnPluginHaltResponse200 | Error]
    """

    kwargs = _get_kwargs(
        halt_id=halt_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    halt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminReleaseOwnPluginHaltResponse200 | Error | None:
    """Let a halted plugin version be offered again (staff).

     A version rolled back on a staff/test site, or on two customer sites, is halted everywhere.
    Releasing the halt offers it again — to sites it has not already been rolled back on. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        halt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReleaseOwnPluginHaltResponse200 | Error
    """

    return sync_detailed(
        halt_id=halt_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    halt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminReleaseOwnPluginHaltResponse200 | Error]:
    """Let a halted plugin version be offered again (staff).

     A version rolled back on a staff/test site, or on two customer sites, is halted everywhere.
    Releasing the halt offers it again — to sites it has not already been rolled back on. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        halt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminReleaseOwnPluginHaltResponse200 | Error]
    """

    kwargs = _get_kwargs(
        halt_id=halt_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    halt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminReleaseOwnPluginHaltResponse200 | Error | None:
    """Let a halted plugin version be offered again (staff).

     A version rolled back on a staff/test site, or on two customer sites, is halted everywhere.
    Releasing the halt offers it again — to sites it has not already been rolled back on. Audited.
    Requires staff `wpplugins.publish`.

    Args:
        halt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminReleaseOwnPluginHaltResponse200 | Error
    """

    return (
        await asyncio_detailed(
            halt_id=halt_id,
            client=client,
        )
    ).parsed
