from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.compute_server_site import ComputeServerSite
from ...models.compute_server_site_deploy_request import ComputeServerSiteDeployRequest
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    server_id: UUID,
    *,
    body: ComputeServerSiteDeployRequest,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/compute/servers/{server_id}/sites".format(
            server_id=quote(str(server_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ComputeServerSite | Error | None:
    if response.status_code == 201:
        response_201 = ComputeServerSite.from_dict(response.json())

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

    if response.status_code == 422:
        response_422 = Error.from_dict(response.json())

        return response_422

    if client.raise_on_unexpected_status:
        raise errors.UnexpectedStatus(response.status_code, response.content)
    else:
        return None


def _build_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Response[ComputeServerSite | Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSiteDeployRequest,
) -> Response[ComputeServerSite | Error]:
    """Deploy a new site onto one of your servers.

     Creates a site pinned to this server after the same live capacity check the list answers. Refusals
    are `422` with a machine code in `details[0].code` (the list's refusal codes plus `bad_application`,
    `bad_php_version`, `bad_product_line`, `domain_refused`, `domain_taken`,
    `subdomain_needs_parent_zone` (: a subdomain of a domain no CDN account of ours holds, on a CDN tier
    that places a zone, create it on the main domain, or send `cdn_tier: off`), `bad_cdn_tier` (:
    `cdn_tier` other than `off`, or on `footprint_free`), `app_needs_runtime`, `app_needs_more_memory`,
    `app_needs_4gb_memory`, `strapi_needs_4gb_memory`, `n8n_needs_4gb_memory`, `licence_key_required`,
    `licence_key_invalid`, `licence_key_not_taken`, `licence_store_unavailable`,
    `licence_source_invalid`, `licence_from_us_and_own_key`, `licence_from_us_unavailable`,
    `licence_from_us_sold_out`, `drupal_major_not_available`) and, where one input is at fault,
    `details[0].field`. `product_line` builds the site as `mainstream` (the default) or
    `footprint_free`: a Footprint-Free site keeps its line's CDN rotation (or the account's own
    connected CDN), IP-hiding DNS and origin lock on this server. The deploy is audit-logged as
    `compute.server.site_deployed`. Requires `sites.create`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSiteDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSite | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSiteDeployRequest,
) -> ComputeServerSite | Error | None:
    """Deploy a new site onto one of your servers.

     Creates a site pinned to this server after the same live capacity check the list answers. Refusals
    are `422` with a machine code in `details[0].code` (the list's refusal codes plus `bad_application`,
    `bad_php_version`, `bad_product_line`, `domain_refused`, `domain_taken`,
    `subdomain_needs_parent_zone` (: a subdomain of a domain no CDN account of ours holds, on a CDN tier
    that places a zone, create it on the main domain, or send `cdn_tier: off`), `bad_cdn_tier` (:
    `cdn_tier` other than `off`, or on `footprint_free`), `app_needs_runtime`, `app_needs_more_memory`,
    `app_needs_4gb_memory`, `strapi_needs_4gb_memory`, `n8n_needs_4gb_memory`, `licence_key_required`,
    `licence_key_invalid`, `licence_key_not_taken`, `licence_store_unavailable`,
    `licence_source_invalid`, `licence_from_us_and_own_key`, `licence_from_us_unavailable`,
    `licence_from_us_sold_out`, `drupal_major_not_available`) and, where one input is at fault,
    `details[0].field`. `product_line` builds the site as `mainstream` (the default) or
    `footprint_free`: a Footprint-Free site keeps its line's CDN rotation (or the account's own
    connected CDN), IP-hiding DNS and origin lock on this server. The deploy is audit-logged as
    `compute.server.site_deployed`. Requires `sites.create`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSiteDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSite | Error
    """

    return sync_detailed(
        server_id=server_id,
        client=client,
        body=body,
    ).parsed


async def asyncio_detailed(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSiteDeployRequest,
) -> Response[ComputeServerSite | Error]:
    """Deploy a new site onto one of your servers.

     Creates a site pinned to this server after the same live capacity check the list answers. Refusals
    are `422` with a machine code in `details[0].code` (the list's refusal codes plus `bad_application`,
    `bad_php_version`, `bad_product_line`, `domain_refused`, `domain_taken`,
    `subdomain_needs_parent_zone` (: a subdomain of a domain no CDN account of ours holds, on a CDN tier
    that places a zone, create it on the main domain, or send `cdn_tier: off`), `bad_cdn_tier` (:
    `cdn_tier` other than `off`, or on `footprint_free`), `app_needs_runtime`, `app_needs_more_memory`,
    `app_needs_4gb_memory`, `strapi_needs_4gb_memory`, `n8n_needs_4gb_memory`, `licence_key_required`,
    `licence_key_invalid`, `licence_key_not_taken`, `licence_store_unavailable`,
    `licence_source_invalid`, `licence_from_us_and_own_key`, `licence_from_us_unavailable`,
    `licence_from_us_sold_out`, `drupal_major_not_available`) and, where one input is at fault,
    `details[0].field`. `product_line` builds the site as `mainstream` (the default) or
    `footprint_free`: a Footprint-Free site keeps its line's CDN rotation (or the account's own
    connected CDN), IP-hiding DNS and origin lock on this server. The deploy is audit-logged as
    `compute.server.site_deployed`. Requires `sites.create`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSiteDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ComputeServerSite | Error]
    """

    kwargs = _get_kwargs(
        server_id=server_id,
        body=body,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    server_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    body: ComputeServerSiteDeployRequest,
) -> ComputeServerSite | Error | None:
    """Deploy a new site onto one of your servers.

     Creates a site pinned to this server after the same live capacity check the list answers. Refusals
    are `422` with a machine code in `details[0].code` (the list's refusal codes plus `bad_application`,
    `bad_php_version`, `bad_product_line`, `domain_refused`, `domain_taken`,
    `subdomain_needs_parent_zone` (: a subdomain of a domain no CDN account of ours holds, on a CDN tier
    that places a zone, create it on the main domain, or send `cdn_tier: off`), `bad_cdn_tier` (:
    `cdn_tier` other than `off`, or on `footprint_free`), `app_needs_runtime`, `app_needs_more_memory`,
    `app_needs_4gb_memory`, `strapi_needs_4gb_memory`, `n8n_needs_4gb_memory`, `licence_key_required`,
    `licence_key_invalid`, `licence_key_not_taken`, `licence_store_unavailable`,
    `licence_source_invalid`, `licence_from_us_and_own_key`, `licence_from_us_unavailable`,
    `licence_from_us_sold_out`, `drupal_major_not_available`) and, where one input is at fault,
    `details[0].field`. `product_line` builds the site as `mainstream` (the default) or
    `footprint_free`: a Footprint-Free site keeps its line's CDN rotation (or the account's own
    connected CDN), IP-hiding DNS and origin lock on this server. The deploy is audit-logged as
    `compute.server.site_deployed`. Requires `sites.create`; `404` for a server that is not the
    caller's.

    Args:
        server_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (ComputeServerSiteDeployRequest):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ComputeServerSite | Error
    """

    return (
        await asyncio_detailed(
            server_id=server_id,
            client=client,
            body=body,
        )
    ).parsed
