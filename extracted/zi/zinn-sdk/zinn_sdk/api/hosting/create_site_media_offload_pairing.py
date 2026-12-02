from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_media_offload_pairing_response_201 import CreateSiteMediaOffloadPairingResponse201
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/media-offload/pairing".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> CreateSiteMediaOffloadPairingResponse201 | Error | None:
    if response.status_code == 201:
        response_201 = CreateSiteMediaOffloadPairingResponse201.from_dict(response.json())

        return response_201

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
) -> Response[CreateSiteMediaOffloadPairingResponse201 | Error]:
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
) -> Response[CreateSiteMediaOffloadPairingResponse201 | Error]:
    """Mint a short-lived code that pairs the WordPress plugin to this site.

     Returns a code the customer types into the Zinn® Media Offload plugin in their WordPress admin. The
    plugin exchanges it for a token scoped to this one site.

    The code is single-use and expires in thirty minutes: it is read off one screen and typed into
    another within a minute or two, and a code that lived for a day would be a credential sitting in a
    browser tab. Requires `storage.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSiteMediaOffloadPairingResponse201 | Error]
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
) -> CreateSiteMediaOffloadPairingResponse201 | Error | None:
    """Mint a short-lived code that pairs the WordPress plugin to this site.

     Returns a code the customer types into the Zinn® Media Offload plugin in their WordPress admin. The
    plugin exchanges it for a token scoped to this one site.

    The code is single-use and expires in thirty minutes: it is read off one screen and typed into
    another within a minute or two, and a code that lived for a day would be a credential sitting in a
    browser tab. Requires `storage.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSiteMediaOffloadPairingResponse201 | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[CreateSiteMediaOffloadPairingResponse201 | Error]:
    """Mint a short-lived code that pairs the WordPress plugin to this site.

     Returns a code the customer types into the Zinn® Media Offload plugin in their WordPress admin. The
    plugin exchanges it for a token scoped to this one site.

    The code is single-use and expires in thirty minutes: it is read off one screen and typed into
    another within a minute or two, and a code that lived for a day would be a credential sitting in a
    browser tab. Requires `storage.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[CreateSiteMediaOffloadPairingResponse201 | Error]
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
) -> CreateSiteMediaOffloadPairingResponse201 | Error | None:
    """Mint a short-lived code that pairs the WordPress plugin to this site.

     Returns a code the customer types into the Zinn® Media Offload plugin in their WordPress admin. The
    plugin exchanges it for a token scoped to this one site.

    The code is single-use and expires in thirty minutes: it is read off one screen and typed into
    another within a minute or two, and a code that lived for a day would be a credential sitting in a
    browser tab. Requires `storage.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        CreateSiteMediaOffloadPairingResponse201 | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
