from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.create_site_subdomain_body import CreateSiteSubdomainBody
from ...models.error import Error
from ...models.site_subdomain import SiteSubdomain
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: CreateSiteSubdomainBody,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/subdomains".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | SiteSubdomain | None:
    if response.status_code == 201:
        response_201 = SiteSubdomain.from_dict(response.json())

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

    if response.status_code == 409:
        response_409 = Error.from_dict(response.json())

        return response_409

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
) -> Response[Error | SiteSubdomain]:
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
    body: CreateSiteSubdomainBody,
) -> Response[Error | SiteSubdomain]:
    """Add a subdomain to a site.

     Adds one subdomain to the package. The effective ceiling is applied **before** the vendor is called:
    a package type that does not permit subdomains, and a customer who has used the last of their
    allowance, are both `422` with a sentence they can act on.

    ⛔ The response is the row **the platform stored**, not the name that was requested — the vendor
    normalises and namespaces it, so the client shows what came back.

    ⚖️ **On our own fleet this spends one of the plan's site slots** (owner ruling 2026-09-01), so the
    refusal at the cap is the same event as it is on site create and carries the same
    `SITE_QUOTA_EXCEEDED` code and figures. The row comes back `pending`: the DNS record, the virtual
    host and the chosen stack are built by a durable workflow, and the row reaches `active` when the
    name is serving. A build that cannot be done — a hostname whose DNS we do not control, or one this
    server's certificate cannot cover — lands in `failed` with the reason in `status_detail`.

    `404` for a site with no managed hosting package and no own-fleet placement. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteSubdomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSubdomain]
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
    body: CreateSiteSubdomainBody,
) -> Error | SiteSubdomain | None:
    """Add a subdomain to a site.

     Adds one subdomain to the package. The effective ceiling is applied **before** the vendor is called:
    a package type that does not permit subdomains, and a customer who has used the last of their
    allowance, are both `422` with a sentence they can act on.

    ⛔ The response is the row **the platform stored**, not the name that was requested — the vendor
    normalises and namespaces it, so the client shows what came back.

    ⚖️ **On our own fleet this spends one of the plan's site slots** (owner ruling 2026-09-01), so the
    refusal at the cap is the same event as it is on site create and carries the same
    `SITE_QUOTA_EXCEEDED` code and figures. The row comes back `pending`: the DNS record, the virtual
    host and the chosen stack are built by a durable workflow, and the row reaches `active` when the
    name is serving. A build that cannot be done — a hostname whose DNS we do not control, or one this
    server's certificate cannot cover — lands in `failed` with the reason in `status_detail`.

    `404` for a site with no managed hosting package and no own-fleet placement. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteSubdomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSubdomain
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
    body: CreateSiteSubdomainBody,
) -> Response[Error | SiteSubdomain]:
    """Add a subdomain to a site.

     Adds one subdomain to the package. The effective ceiling is applied **before** the vendor is called:
    a package type that does not permit subdomains, and a customer who has used the last of their
    allowance, are both `422` with a sentence they can act on.

    ⛔ The response is the row **the platform stored**, not the name that was requested — the vendor
    normalises and namespaces it, so the client shows what came back.

    ⚖️ **On our own fleet this spends one of the plan's site slots** (owner ruling 2026-09-01), so the
    refusal at the cap is the same event as it is on site create and carries the same
    `SITE_QUOTA_EXCEEDED` code and figures. The row comes back `pending`: the DNS record, the virtual
    host and the chosen stack are built by a durable workflow, and the row reaches `active` when the
    name is serving. A build that cannot be done — a hostname whose DNS we do not control, or one this
    server's certificate cannot cover — lands in `failed` with the reason in `status_detail`.

    `404` for a site with no managed hosting package and no own-fleet placement. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteSubdomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteSubdomain]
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
    body: CreateSiteSubdomainBody,
) -> Error | SiteSubdomain | None:
    """Add a subdomain to a site.

     Adds one subdomain to the package. The effective ceiling is applied **before** the vendor is called:
    a package type that does not permit subdomains, and a customer who has used the last of their
    allowance, are both `422` with a sentence they can act on.

    ⛔ The response is the row **the platform stored**, not the name that was requested — the vendor
    normalises and namespaces it, so the client shows what came back.

    ⚖️ **On our own fleet this spends one of the plan's site slots** (owner ruling 2026-09-01), so the
    refusal at the cap is the same event as it is on site create and carries the same
    `SITE_QUOTA_EXCEEDED` code and figures. The row comes back `pending`: the DNS record, the virtual
    host and the chosen stack are built by a durable workflow, and the row reaches `active` when the
    name is serving. A build that cannot be done — a hostname whose DNS we do not control, or one this
    server's certificate cannot cover — lands in `failed` with the reason in `status_detail`.

    `404` for a site with no managed hosting package and no own-fleet placement. Requires `sites.view`
    and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (CreateSiteSubdomainBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteSubdomain
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
