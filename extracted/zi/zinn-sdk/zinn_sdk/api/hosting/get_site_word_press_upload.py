from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_word_press_upload import SiteWordPressUpload
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    upload_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/wordpress/uploads/{upload_id}".format(
            site_id=quote(str(site_id), safe=""),
            upload_id=quote(str(upload_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressUpload | None:
    if response.status_code == 200:
        response_200 = SiteWordPressUpload.from_dict(response.json())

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
) -> Response[Error | SiteWordPressUpload]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressUpload]:
    """Read a resumable upload — its progress and which parts have arrived.

     While the upload is `open`, `received_parts` lists every part already stored with the right length,
    read from storage itself; a resuming client sends the rest. After `complete` the status moves to
    `assembling` and then `installed` or `failed` (with a `message` for the customer). An upload is
    bound to the site it was started on: any other site, or another organisation, gets `404`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressUpload | None:
    """Read a resumable upload — its progress and which parts have arrived.

     While the upload is `open`, `received_parts` lists every part already stored with the right length,
    read from storage itself; a resuming client sends the rest. After `complete` the status moves to
    `assembling` and then `installed` or `failed` (with a `message` for the customer). An upload is
    bound to the site it was started on: any other site, or another organisation, gets `404`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return sync_detailed(
        site_id=site_id,
        upload_id=upload_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteWordPressUpload]:
    """Read a resumable upload — its progress and which parts have arrived.

     While the upload is `open`, `received_parts` lists every part already stored with the right length,
    read from storage itself; a resuming client sends the rest. After `complete` the status moves to
    `assembling` and then `installed` or `failed` (with a `message` for the customer). An upload is
    bound to the site it was started on: any other site, or another organisation, gets `404`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressUpload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        upload_id=upload_id,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    upload_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Error | SiteWordPressUpload | None:
    """Read a resumable upload — its progress and which parts have arrived.

     While the upload is `open`, `received_parts` lists every part already stored with the right length,
    read from storage itself; a resuming client sends the rest. After `complete` the status moves to
    `assembling` and then `installed` or `failed` (with a `message` for the customer). An upload is
    bound to the site it was started on: any other site, or another organisation, gets `404`. Requires
    `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        upload_id (UUID):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressUpload
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            upload_id=upload_id,
            client=client,
        )
    ).parsed
