from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_transfer_state import SiteTransferState
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/transfer".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteTransferState | None:
    if response.status_code == 200:
        response_200 = SiteTransferState.from_dict(response.json())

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
) -> Response[Error | SiteTransferState]:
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
) -> Response[Error | SiteTransferState]:
    """Get this site's most recent transfer offer.

     The latest offer for this site, in any state, so the site page can show either a pending handover or
    the outcome of the last one. A site that has never been offered answers `200` with `offer: null` —
    an empty state, not an error.

    `404` only when the caller cannot see the site: another tenant's id and an id that does not exist
    give the same body, so this is never an existence oracle. A caller who can see the site already
    knows it exists, so telling them it has no offer discloses nothing. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferState]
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
) -> Error | SiteTransferState | None:
    """Get this site's most recent transfer offer.

     The latest offer for this site, in any state, so the site page can show either a pending handover or
    the outcome of the last one. A site that has never been offered answers `200` with `offer: null` —
    an empty state, not an error.

    `404` only when the caller cannot see the site: another tenant's id and an id that does not exist
    give the same body, so this is never an existence oracle. A caller who can see the site already
    knows it exists, so telling them it has no offer discloses nothing. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferState
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteTransferState]:
    """Get this site's most recent transfer offer.

     The latest offer for this site, in any state, so the site page can show either a pending handover or
    the outcome of the last one. A site that has never been offered answers `200` with `offer: null` —
    an empty state, not an error.

    `404` only when the caller cannot see the site: another tenant's id and an id that does not exist
    give the same body, so this is never an existence oracle. A caller who can see the site already
    knows it exists, so telling them it has no offer discloses nothing. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteTransferState]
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
) -> Error | SiteTransferState | None:
    """Get this site's most recent transfer offer.

     The latest offer for this site, in any state, so the site page can show either a pending handover or
    the outcome of the last one. A site that has never been offered answers `200` with `offer: null` —
    an empty state, not an error.

    `404` only when the caller cannot see the site: another tenant's id and an id that does not exist
    give the same body, so this is never an existence oracle. A caller who can see the site already
    knows it exists, so telling them it has no offer discloses nothing. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteTransferState
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
