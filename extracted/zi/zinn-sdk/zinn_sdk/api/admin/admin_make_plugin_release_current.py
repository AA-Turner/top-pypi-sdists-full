from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.admin_plugin_release import AdminPluginRelease
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    release_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/admin/plugins/releases/{release_id}/make-current".format(
            release_id=quote(str(release_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> AdminPluginRelease | Error | None:
    if response.status_code == 200:
        response_200 = AdminPluginRelease.from_dict(response.json())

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
) -> Response[AdminPluginRelease | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    release_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPluginRelease | Error]:
    """Start — or undo — a rollout (staff).

     Makes one release the version every installed site is offered. Requires staff `wpplugins.publish`.

    ⭐ The same lever in both directions: pointing a plugin back at its previous release is the rollback.
    An update channel whose only operation was "publish" would have no way to undo a bad version except
    publishing another one — the slowest possible remedy on the day it is needed.

    Args:
        release_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginRelease | Error]
    """

    kwargs = _get_kwargs(
        release_id=release_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    release_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPluginRelease | Error | None:
    """Start — or undo — a rollout (staff).

     Makes one release the version every installed site is offered. Requires staff `wpplugins.publish`.

    ⭐ The same lever in both directions: pointing a plugin back at its previous release is the rollback.
    An update channel whose only operation was "publish" would have no way to undo a bad version except
    publishing another one — the slowest possible remedy on the day it is needed.

    Args:
        release_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginRelease | Error
    """

    return sync_detailed(
        release_id=release_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    release_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdminPluginRelease | Error]:
    """Start — or undo — a rollout (staff).

     Makes one release the version every installed site is offered. Requires staff `wpplugins.publish`.

    ⭐ The same lever in both directions: pointing a plugin back at its previous release is the rollback.
    An update channel whose only operation was "publish" would have no way to undo a bad version except
    publishing another one — the slowest possible remedy on the day it is needed.

    Args:
        release_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdminPluginRelease | Error]
    """

    kwargs = _get_kwargs(
        release_id=release_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    release_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdminPluginRelease | Error | None:
    """Start — or undo — a rollout (staff).

     Makes one release the version every installed site is offered. Requires staff `wpplugins.publish`.

    ⭐ The same lever in both directions: pointing a plugin back at its previous release is the rollback.
    An update channel whose only operation was "publish" would have no way to undo a bad version except
    publishing another one — the slowest possible remedy on the day it is needed.

    Args:
        release_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdminPluginRelease | Error
    """

    return (
        await asyncio_detailed(
            release_id=release_id,
            client=client,
        )
    ).parsed
