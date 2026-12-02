from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.own_plugin_update_detail import OwnPluginUpdateDetail
from ...types import Response


def _get_kwargs(
    attempt_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/admin/plugin-updates/{attempt_id}".format(
            attempt_id=quote(str(attempt_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | OwnPluginUpdateDetail | None:
    if response.status_code == 200:
        response_200 = OwnPluginUpdateDetail.from_dict(response.json())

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
) -> Response[Error | OwnPluginUpdateDetail]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    attempt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginUpdateDetail]:
    """One checked update, with what was compared (staff).

     The pages compared, every finding, the new PHP errors, the rollback result and — for a failed update
    — the before and after screenshots. Requires staff `wpplugins.publish`.

    Args:
        attempt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdateDetail]
    """

    kwargs = _get_kwargs(
        attempt_id=attempt_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    attempt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginUpdateDetail | None:
    """One checked update, with what was compared (staff).

     The pages compared, every finding, the new PHP errors, the rollback result and — for a failed update
    — the before and after screenshots. Requires staff `wpplugins.publish`.

    Args:
        attempt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdateDetail
    """

    return sync_detailed(
        attempt_id=attempt_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    attempt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | OwnPluginUpdateDetail]:
    """One checked update, with what was compared (staff).

     The pages compared, every finding, the new PHP errors, the rollback result and — for a failed update
    — the before and after screenshots. Requires staff `wpplugins.publish`.

    Args:
        attempt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | OwnPluginUpdateDetail]
    """

    kwargs = _get_kwargs(
        attempt_id=attempt_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    attempt_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | OwnPluginUpdateDetail | None:
    """One checked update, with what was compared (staff).

     The pages compared, every finding, the new PHP errors, the rollback result and — for a failed update
    — the before and after screenshots. Requires staff `wpplugins.publish`.

    Args:
        attempt_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | OwnPluginUpdateDetail
    """

    return (
        await asyncio_detailed(
            attempt_id=attempt_id,
            client=client,
        )
    ).parsed
