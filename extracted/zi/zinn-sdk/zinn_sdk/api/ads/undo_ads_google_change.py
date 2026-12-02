from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.ads_change import AdsChange
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    connection_id: UUID,
    change_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/ads/connections/{connection_id}/google-changes/{change_id}/undo".format(
            connection_id=quote(str(connection_id), safe=""),
            change_id=quote(str(change_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> AdsChange | Error | None:
    if response.status_code == 202:
        response_202 = AdsChange.from_dict(response.json())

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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[AdsChange | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    connection_id: UUID,
    change_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Put back a change Google made by itself (za-194).

     Gated on `ads.manage`. Builds the inverse of the Google change (the old values of the changed
    fields; a removal of what Google created) as an approve-first change approved by the caller and sent
    by the queue's own apply workflow — kill switches, ceilings and our own Undo still apply. Twice is
    once: a second call returns the same change. Refusals `googleNoUndo` (a removal, or no such change
    on this connection) and the kill-switch codes. Audited (`ads.google_change_undo`).

    Args:
        connection_id (UUID):
        change_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        change_id=change_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    connection_id: UUID,
    change_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Put back a change Google made by itself (za-194).

     Gated on `ads.manage`. Builds the inverse of the Google change (the old values of the changed
    fields; a removal of what Google created) as an approve-first change approved by the caller and sent
    by the queue's own apply workflow — kill switches, ceilings and our own Undo still apply. Twice is
    once: a second call returns the same change. Refusals `googleNoUndo` (a removal, or no such change
    on this connection) and the kill-switch codes. Audited (`ads.google_change_undo`).

    Args:
        connection_id (UUID):
        change_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return sync_detailed(
        connection_id=connection_id,
        change_id=change_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    connection_id: UUID,
    change_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[AdsChange | Error]:
    """Put back a change Google made by itself (za-194).

     Gated on `ads.manage`. Builds the inverse of the Google change (the old values of the changed
    fields; a removal of what Google created) as an approve-first change approved by the caller and sent
    by the queue's own apply workflow — kill switches, ceilings and our own Undo still apply. Twice is
    once: a second call returns the same change. Refusals `googleNoUndo` (a removal, or no such change
    on this connection) and the kill-switch codes. Audited (`ads.google_change_undo`).

    Args:
        connection_id (UUID):
        change_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[AdsChange | Error]
    """

    kwargs = _get_kwargs(
        connection_id=connection_id,
        change_id=change_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    connection_id: UUID,
    change_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> AdsChange | Error | None:
    """Put back a change Google made by itself (za-194).

     Gated on `ads.manage`. Builds the inverse of the Google change (the old values of the changed
    fields; a removal of what Google created) as an approve-first change approved by the caller and sent
    by the queue's own apply workflow — kill switches, ceilings and our own Undo still apply. Twice is
    once: a second call returns the same change. Refusals `googleNoUndo` (a removal, or no such change
    on this connection) and the kill-switch codes. Audited (`ads.google_change_undo`).

    Args:
        connection_id (UUID):
        change_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        AdsChange | Error
    """

    return (
        await asyncio_detailed(
            connection_id=connection_id,
            change_id=change_id,
            client=client,
        )
    ).parsed
