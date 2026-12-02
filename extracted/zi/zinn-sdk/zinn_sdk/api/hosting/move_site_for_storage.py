from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.move_site_for_storage_body import MoveSiteForStorageBody
from ...models.site_storage import SiteStorage
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: MoveSiteForStorageBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/storage/move-and-add".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteStorage | None:
    if response.status_code == 202:
        response_202 = SiteStorage.from_dict(response.json())

        return response_202

    if response.status_code == 400:
        response_400 = Error.from_dict(response.json())

        return response_400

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error | SiteStorage]:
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
    body: MoveSiteForStorageBody,
) -> Response[Error | SiteStorage]:
    """Move a site to a server with room and add extra storage there.

     For a site whose server cannot back the pack it asked for (`getSiteStorage` offer with
    `refusal_code` `box_full` and `move_available` true): moves the site to a server in its own pool and
    region that can, through the platform's site-move path, and buys the pack automatically once the
    site is live there. Nothing is charged now, and nothing is charged if the move does not complete.
    Needs a stored payment method or enough balance (`422` otherwise), and only one such move per site
    at a time. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MoveSiteForStorageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStorage]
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
    body: MoveSiteForStorageBody,
) -> Error | SiteStorage | None:
    """Move a site to a server with room and add extra storage there.

     For a site whose server cannot back the pack it asked for (`getSiteStorage` offer with
    `refusal_code` `box_full` and `move_available` true): moves the site to a server in its own pool and
    region that can, through the platform's site-move path, and buys the pack automatically once the
    site is live there. Nothing is charged now, and nothing is charged if the move does not complete.
    Needs a stored payment method or enough balance (`422` otherwise), and only one such move per site
    at a time. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MoveSiteForStorageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStorage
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
    body: MoveSiteForStorageBody,
) -> Response[Error | SiteStorage]:
    """Move a site to a server with room and add extra storage there.

     For a site whose server cannot back the pack it asked for (`getSiteStorage` offer with
    `refusal_code` `box_full` and `move_available` true): moves the site to a server in its own pool and
    region that can, through the platform's site-move path, and buys the pack automatically once the
    site is live there. Nothing is charged now, and nothing is charged if the move does not complete.
    Needs a stored payment method or enough balance (`422` otherwise), and only one such move per site
    at a time. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MoveSiteForStorageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteStorage]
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
    body: MoveSiteForStorageBody,
) -> Error | SiteStorage | None:
    """Move a site to a server with room and add extra storage there.

     For a site whose server cannot back the pack it asked for (`getSiteStorage` offer with
    `refusal_code` `box_full` and `move_available` true): moves the site to a server in its own pool and
    region that can, through the platform's site-move path, and buys the pack automatically once the
    site is live there. Nothing is charged now, and nothing is charged if the move does not complete.
    Needs a stored payment method or enough balance (`422` otherwise), and only one such move per site
    at a time. Requires `sites.view` and `billing.payment.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (MoveSiteForStorageBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteStorage
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
