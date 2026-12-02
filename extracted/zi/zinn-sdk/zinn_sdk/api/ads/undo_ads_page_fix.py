from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.undo_ads_page_fix_response_202 import UndoAdsPageFixResponse202
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    fix_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/page-fixes/{fix_id}/undo".format(
            connection_id=quote(str(connection_id), safe=""),
            fix_id=quote(str(fix_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | UndoAdsPageFixResponse202 | None:
    if response.status_code == 202:
        response_202 = UndoAdsPageFixResponse202.from_dict(response.json())

        return response_202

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
) -> Response[Error | UndoAdsPageFixResponse202]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    fix_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdsPageFixResponse202]:
    """Put the snapshot back (za-210, one click, 30 days).

     Gated on `ads.manage`, audit-logged. Writes the whole original page back, byte-exact, only over the
    file exactly as the fix wrote it — a later edit is kept (`pageFixChangedSince`). 422
    `pageFixCannotUndo` after 30 days or when not applied.

    Args:
        connection_id (UUID):
        fix_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdsPageFixResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        fix_id=fix_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    fix_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdsPageFixResponse202 | None:
    """Put the snapshot back (za-210, one click, 30 days).

     Gated on `ads.manage`, audit-logged. Writes the whole original page back, byte-exact, only over the
    file exactly as the fix wrote it — a later edit is kept (`pageFixChangedSince`). 422
    `pageFixCannotUndo` after 30 days or when not applied.

    Args:
        connection_id (UUID):
        fix_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdsPageFixResponse202
    """

    return sync_detailed(
        connection_id=connection_id,
        fix_id=fix_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    fix_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | UndoAdsPageFixResponse202]:
    """Put the snapshot back (za-210, one click, 30 days).

     Gated on `ads.manage`, audit-logged. Writes the whole original page back, byte-exact, only over the
    file exactly as the fix wrote it — a later edit is kept (`pageFixChangedSince`). 422
    `pageFixCannotUndo` after 30 days or when not applied.

    Args:
        connection_id (UUID):
        fix_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | UndoAdsPageFixResponse202]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        fix_id=fix_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    fix_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | UndoAdsPageFixResponse202 | None:
    """Put the snapshot back (za-210, one click, 30 days).

     Gated on `ads.manage`, audit-logged. Writes the whole original page back, byte-exact, only over the
    file exactly as the fix wrote it — a later edit is kept (`pageFixChangedSince`). 422
    `pageFixCannotUndo` after 30 days or when not applied.

    Args:
        connection_id (UUID):
        fix_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | UndoAdsPageFixResponse202
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            fix_id=fix_id,
            client=client,
        )
    ).parsed
