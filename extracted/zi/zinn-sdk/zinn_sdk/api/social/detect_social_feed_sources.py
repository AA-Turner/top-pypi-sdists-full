from http import HTTPStatus
from typing import Any

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.social_feed_detect_request import SocialFeedDetectRequest
from ...models.social_feed_detected import SocialFeedDetected
from ...types import Response


def _get_kwargs(
    *,
    body: SocialFeedDetectRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/social/feeds/detect",
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SocialFeedDetected | None:
    if response.status_code == 200:
        response_200 = SocialFeedDetected.from_dict(response.json())

        return response_200

    if response.status_code == 401:
        response_401 = Error.from_dict(response.json())

        return response_401

    if response.status_code == 403:
        response_403 = Error.from_dict(response.json())

        return response_403

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[Error | SocialFeedDetected]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedDetectRequest,
) -> Response[Error | SocialFeedDetected]:
    """Find what one of the organisation's hosted sites, or any shop address, can auto-post from (products,
    posts, feeds, sitemap pages) with its categories.

     Works for any site we host: WordPress / WooCommerce (REST + Store API), Shopify-style
    `/products.json` stores, Joomla / Drupal / Ghost / Magento and other sites that advertise
    RSS, Atom or JSON feeds, and static or Node sites through their XML sitemap. Instead of
    a hosted site, `url` names ANY public shop (a Shopify or WooCommerce store hosted
    elsewhere, row 30). Only public addresses are read; nothing is stored. Add a returned source
    with `createSocialFeed` (`url`, `site_id`, `source_kind`, chosen `categories`).

    Args:
        body (SocialFeedDetectRequest): Give ONE of site_id (a site hosted with us) or url (any
            public shop or site, e.g. a Shopify or WooCommerce store hosted elsewhere); neither is a
            422 site_or_url.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialFeedDetected]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedDetectRequest,
) -> Error | SocialFeedDetected | None:
    """Find what one of the organisation's hosted sites, or any shop address, can auto-post from (products,
    posts, feeds, sitemap pages) with its categories.

     Works for any site we host: WordPress / WooCommerce (REST + Store API), Shopify-style
    `/products.json` stores, Joomla / Drupal / Ghost / Magento and other sites that advertise
    RSS, Atom or JSON feeds, and static or Node sites through their XML sitemap. Instead of
    a hosted site, `url` names ANY public shop (a Shopify or WooCommerce store hosted
    elsewhere, row 30). Only public addresses are read; nothing is stored. Add a returned source
    with `createSocialFeed` (`url`, `site_id`, `source_kind`, chosen `categories`).

    Args:
        body (SocialFeedDetectRequest): Give ONE of site_id (a site hosted with us) or url (any
            public shop or site, e.g. a Shopify or WooCommerce store hosted elsewhere); neither is a
            422 site_or_url.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialFeedDetected
    """

    return sync_detailed(
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedDetectRequest,
) -> Response[Error | SocialFeedDetected]:
    """Find what one of the organisation's hosted sites, or any shop address, can auto-post from (products,
    posts, feeds, sitemap pages) with its categories.

     Works for any site we host: WordPress / WooCommerce (REST + Store API), Shopify-style
    `/products.json` stores, Joomla / Drupal / Ghost / Magento and other sites that advertise
    RSS, Atom or JSON feeds, and static or Node sites through their XML sitemap. Instead of
    a hosted site, `url` names ANY public shop (a Shopify or WooCommerce store hosted
    elsewhere, row 30). Only public addresses are read; nothing is stored. Add a returned source
    with `createSocialFeed` (`url`, `site_id`, `source_kind`, chosen `categories`).

    Args:
        body (SocialFeedDetectRequest): Give ONE of site_id (a site hosted with us) or url (any
            public shop or site, e.g. a Shopify or WooCommerce store hosted elsewhere); neither is a
            422 site_or_url.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SocialFeedDetected]
    """

    kwargs = _get_kwargs(
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    *,
    client: AuthenticatedClient | Client,
    body: SocialFeedDetectRequest,
) -> Error | SocialFeedDetected | None:
    """Find what one of the organisation's hosted sites, or any shop address, can auto-post from (products,
    posts, feeds, sitemap pages) with its categories.

     Works for any site we host: WordPress / WooCommerce (REST + Store API), Shopify-style
    `/products.json` stores, Joomla / Drupal / Ghost / Magento and other sites that advertise
    RSS, Atom or JSON feeds, and static or Node sites through their XML sitemap. Instead of
    a hosted site, `url` names ANY public shop (a Shopify or WooCommerce store hosted
    elsewhere, row 30). Only public addresses are read; nothing is stored. Add a returned source
    with `createSocialFeed` (`url`, `site_id`, `source_kind`, chosen `categories`).

    Args:
        body (SocialFeedDetectRequest): Give ONE of site_id (a site hosted with us) or url (any
            public shop or site, e.g. a Shopify or WooCommerce store hosted elsewhere); neither is a
            422 site_or_url.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SocialFeedDetected
    """

    return (
        await asyncio_detailed(
            client=client,
            body=body,
        )
    ).parsed
