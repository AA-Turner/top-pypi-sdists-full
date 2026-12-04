from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_application_switches import SiteApplicationSwitches
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/application-switches".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteApplicationSwitches | None:
    if response.status_code == 200:
        response_200 = SiteApplicationSwitches.from_dict(response.json())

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

    if response.status_code == 503:
        response_503 = Error.from_dict(response.json())

        return response_503

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SiteApplicationSwitches]:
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
) -> Response[Error | SiteApplicationSwitches]:
    """The application's own debug and maintenance switches, read from the site.

     For every application on our own servers that has a switch of its own (Joomla!, Drupal, Laravel,
    PrestaShop, MediaWiki, Moodle, Magento, Nextcloud, ownCloud): its debug setting, and for Magento,
    Nextcloud and ownCloud its own maintenance mode. WordPress uses `/wordpress/switches`. Site-wide
    maintenance with a page of your choice for every kind of site is a separate feature.

    ⛔ Read from **the site**, never our record of what we last set: a developer can edit the
    application's config file. `available: false` means this site's application has no switch we can
    change, and the site is not contacted. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationSwitches]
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
) -> Error | SiteApplicationSwitches | None:
    """The application's own debug and maintenance switches, read from the site.

     For every application on our own servers that has a switch of its own (Joomla!, Drupal, Laravel,
    PrestaShop, MediaWiki, Moodle, Magento, Nextcloud, ownCloud): its debug setting, and for Magento,
    Nextcloud and ownCloud its own maintenance mode. WordPress uses `/wordpress/switches`. Site-wide
    maintenance with a page of your choice for every kind of site is a separate feature.

    ⛔ Read from **the site**, never our record of what we last set: a developer can edit the
    application's config file. `available: false` means this site's application has no switch we can
    change, and the site is not contacted. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationSwitches
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteApplicationSwitches]:
    """The application's own debug and maintenance switches, read from the site.

     For every application on our own servers that has a switch of its own (Joomla!, Drupal, Laravel,
    PrestaShop, MediaWiki, Moodle, Magento, Nextcloud, ownCloud): its debug setting, and for Magento,
    Nextcloud and ownCloud its own maintenance mode. WordPress uses `/wordpress/switches`. Site-wide
    maintenance with a page of your choice for every kind of site is a separate feature.

    ⛔ Read from **the site**, never our record of what we last set: a developer can edit the
    application's config file. `available: false` means this site's application has no switch we can
    change, and the site is not contacted. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteApplicationSwitches]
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
) -> Error | SiteApplicationSwitches | None:
    """The application's own debug and maintenance switches, read from the site.

     For every application on our own servers that has a switch of its own (Joomla!, Drupal, Laravel,
    PrestaShop, MediaWiki, Moodle, Magento, Nextcloud, ownCloud): its debug setting, and for Magento,
    Nextcloud and ownCloud its own maintenance mode. WordPress uses `/wordpress/switches`. Site-wide
    maintenance with a page of your choice for every kind of site is a separate feature.

    ⛔ Read from **the site**, never our record of what we last set: a developer can edit the
    application's config file. `available: false` means this site's application has no switch we can
    change, and the site is not contacted. Requires `sites.view`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteApplicationSwitches
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
