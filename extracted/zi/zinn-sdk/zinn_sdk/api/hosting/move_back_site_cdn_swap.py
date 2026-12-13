from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.cdn_swap_move_back import CdnSwapMoveBack
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/cdn/swap/move-back".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CdnSwapMoveBack | Error | None:
    if response.status_code == 200:
        response_200 = CdnSwapMoveBack.from_dict(response.json())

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
) -> Response[CdnSwapMoveBack | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CdnSwapMoveBack | Error]:
    """Move the site back to its old CDN while the old zone still exists.

     P6e-031. After a move's nameservers have changed, a cancel is refused, but for the two-day drain the
    old zone still exists on the old account, so the site can go back to it: the pending removal of the
    old zone is cancelled, the site points at the old account and zone again, and the domain's
    nameservers are switched back where the registrar is ours (`registrar_switched: true`); otherwise
    `nameservers` is the exact pair to set at the registrar. The new zone is kept two more days
    (resolvers that saw the new nameservers still reach it) and then removed. Offered when the move's
    `move_back_available` is true; refused with `422` otherwise (the old zone is gone, or the move can
    still simply be cancelled). Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwapMoveBack | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CdnSwapMoveBack | Error | None:
    """Move the site back to its old CDN while the old zone still exists.

     P6e-031. After a move's nameservers have changed, a cancel is refused, but for the two-day drain the
    old zone still exists on the old account, so the site can go back to it: the pending removal of the
    old zone is cancelled, the site points at the old account and zone again, and the domain's
    nameservers are switched back where the registrar is ours (`registrar_switched: true`); otherwise
    `nameservers` is the exact pair to set at the registrar. The new zone is kept two more days
    (resolvers that saw the new nameservers still reach it) and then removed. Offered when the move's
    `move_back_available` is true; refused with `422` otherwise (the old zone is gone, or the move can
    still simply be cancelled). Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwapMoveBack | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CdnSwapMoveBack | Error]:
    """Move the site back to its old CDN while the old zone still exists.

     P6e-031. After a move's nameservers have changed, a cancel is refused, but for the two-day drain the
    old zone still exists on the old account, so the site can go back to it: the pending removal of the
    old zone is cancelled, the site points at the old account and zone again, and the domain's
    nameservers are switched back where the registrar is ours (`registrar_switched: true`); otherwise
    `nameservers` is the exact pair to set at the registrar. The new zone is kept two more days
    (resolvers that saw the new nameservers still reach it) and then removed. Offered when the move's
    `move_back_available` is true; refused with `422` otherwise (the old zone is gone, or the move can
    still simply be cancelled). Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CdnSwapMoveBack | Error]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> CdnSwapMoveBack | Error | None:
    """Move the site back to its old CDN while the old zone still exists.

     P6e-031. After a move's nameservers have changed, a cancel is refused, but for the two-day drain the
    old zone still exists on the old account, so the site can go back to it: the pending removal of the
    old zone is cancelled, the site points at the old account and zone again, and the domain's
    nameservers are switched back where the registrar is ours (`registrar_switched: true`); otherwise
    `nameservers` is the exact pair to set at the registrar. The new zone is kept two more days
    (resolvers that saw the new nameservers still reach it) and then removed. Offered when the move's
    `move_back_available` is true; refused with `422` otherwise (the old zone is gone, or the move can
    still simply be cancelled). Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CdnSwapMoveBack | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
