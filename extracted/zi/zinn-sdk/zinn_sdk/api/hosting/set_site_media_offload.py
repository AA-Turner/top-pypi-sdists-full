from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_media_offload import SiteMediaOffload
from ...models.site_media_offload_write import SiteMediaOffloadWrite
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteMediaOffloadWrite,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "put",
        "url": "/v1/sites/{site_id}/media-offload".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteMediaOffload | None:
    if response.status_code == 200:
        response_200 = SiteMediaOffload.from_dict(response.json())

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
) -> Response[Error | SiteMediaOffload]:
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
    body: SiteMediaOffloadWrite,
) -> Response[Error | SiteMediaOffload]:
    """Turn media offload on for a site, or change how it behaves.

     Creates the offload configuration if it does not exist, provisioning storage for the organisation on
    first use — "turn on media offload" is what the customer wants, and a bucket is our word for part of
    how we do it.

    Moving an offload that is already live to a **different** bucket answers `422`. The objects already
    written stay where they are, so the switch would leave the site serving half its media from a bucket
    the configuration no longer names, and nothing would report it because new uploads would keep
    succeeding. Requires `storage.manage`.

    Provisioning storage on first use needs a plan that includes object storage; without one this
    answers `422 FEATURE_NOT_INCLUDED` and creates neither a bucket nor an offload (D26223).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMediaOffloadWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMediaOffload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMediaOffloadWrite,
) -> Error | SiteMediaOffload | None:
    """Turn media offload on for a site, or change how it behaves.

     Creates the offload configuration if it does not exist, provisioning storage for the organisation on
    first use — "turn on media offload" is what the customer wants, and a bucket is our word for part of
    how we do it.

    Moving an offload that is already live to a **different** bucket answers `422`. The objects already
    written stay where they are, so the switch would leave the site serving half its media from a bucket
    the configuration no longer names, and nothing would report it because new uploads would keep
    succeeding. Requires `storage.manage`.

    Provisioning storage on first use needs a plan that includes object storage; without one this
    answers `422 FEATURE_NOT_INCLUDED` and creates neither a bucket nor an offload (D26223).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMediaOffloadWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMediaOffload
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMediaOffloadWrite,
) -> Response[Error | SiteMediaOffload]:
    """Turn media offload on for a site, or change how it behaves.

     Creates the offload configuration if it does not exist, provisioning storage for the organisation on
    first use — "turn on media offload" is what the customer wants, and a bucket is our word for part of
    how we do it.

    Moving an offload that is already live to a **different** bucket answers `422`. The objects already
    written stay where they are, so the switch would leave the site serving half its media from a bucket
    the configuration no longer names, and nothing would report it because new uploads would keep
    succeeding. Requires `storage.manage`.

    Provisioning storage on first use needs a plan that includes object storage; without one this
    answers `422 FEATURE_NOT_INCLUDED` and creates neither a bucket nor an offload (D26223).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMediaOffloadWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteMediaOffload]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: SiteMediaOffloadWrite,
) -> Error | SiteMediaOffload | None:
    """Turn media offload on for a site, or change how it behaves.

     Creates the offload configuration if it does not exist, provisioning storage for the organisation on
    first use — "turn on media offload" is what the customer wants, and a bucket is our word for part of
    how we do it.

    Moving an offload that is already live to a **different** bucket answers `422`. The objects already
    written stay where they are, so the switch would leave the site serving half its media from a bucket
    the configuration no longer names, and nothing would report it because new uploads would keep
    succeeding. Requires `storage.manage`.

    Provisioning storage on first use needs a plan that includes object storage; without one this
    answers `422 FEATURE_NOT_INCLUDED` and creates neither a bucket nor an offload (D26223).

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteMediaOffloadWrite):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteMediaOffload
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
