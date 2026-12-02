from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_canonical_host import SiteCanonicalHost
from ...models.site_canonical_host_update import SiteCanonicalHostUpdate
from ...types import Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: SiteCanonicalHostUpdate,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "patch",
        "url": "/v1/sites/{site_id}/cdn/canonical-host".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteCanonicalHost | None:
    if response.status_code == 200:
        response_200 = SiteCanonicalHost.from_dict(response.json())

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
) -> Response[Error | SiteCanonicalHost]:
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
    body: SiteCanonicalHostUpdate,
) -> Response[Error | SiteCanonicalHost]:
    """Choose www or non-www, and whether to force HTTPS.

     A **merge**: only the fields present in the body change. An absent field is left alone rather than
    reset, so a client written before one of these existed cannot switch it off on every save.

    `force_https` defaults to `true` on every new site. The insecure choice has to be made explicitly;
    it is never reached by omitting a field.

    A site whose primary domain is a **deeper subdomain** (`shop.blog.example.com`) has no `www`
    counterpart, and the request is a `422` rather than a stored preference whose plan can never be
    built. Refusing at write time is deliberate: the alternative saves cleanly and then fails later
    inside provisioning, where the customer sees a stuck deploy instead of the bad input. An empty body
    is a `422`, not a no-op success. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCanonicalHostUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCanonicalHost]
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
    body: SiteCanonicalHostUpdate,
) -> Error | SiteCanonicalHost | None:
    """Choose www or non-www, and whether to force HTTPS.

     A **merge**: only the fields present in the body change. An absent field is left alone rather than
    reset, so a client written before one of these existed cannot switch it off on every save.

    `force_https` defaults to `true` on every new site. The insecure choice has to be made explicitly;
    it is never reached by omitting a field.

    A site whose primary domain is a **deeper subdomain** (`shop.blog.example.com`) has no `www`
    counterpart, and the request is a `422` rather than a stored preference whose plan can never be
    built. Refusing at write time is deliberate: the alternative saves cleanly and then fails later
    inside provisioning, where the customer sees a stuck deploy instead of the bad input. An empty body
    is a `422`, not a no-op success. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCanonicalHostUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCanonicalHost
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
    body: SiteCanonicalHostUpdate,
) -> Response[Error | SiteCanonicalHost]:
    """Choose www or non-www, and whether to force HTTPS.

     A **merge**: only the fields present in the body change. An absent field is left alone rather than
    reset, so a client written before one of these existed cannot switch it off on every save.

    `force_https` defaults to `true` on every new site. The insecure choice has to be made explicitly;
    it is never reached by omitting a field.

    A site whose primary domain is a **deeper subdomain** (`shop.blog.example.com`) has no `www`
    counterpart, and the request is a `422` rather than a stored preference whose plan can never be
    built. Refusing at write time is deliberate: the alternative saves cleanly and then fails later
    inside provisioning, where the customer sees a stuck deploy instead of the bad input. An empty body
    is a `422`, not a no-op success. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCanonicalHostUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCanonicalHost]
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
    body: SiteCanonicalHostUpdate,
) -> Error | SiteCanonicalHost | None:
    """Choose www or non-www, and whether to force HTTPS.

     A **merge**: only the fields present in the body change. An absent field is left alone rather than
    reset, so a client written before one of these existed cannot switch it off on every save.

    `force_https` defaults to `true` on every new site. The insecure choice has to be made explicitly;
    it is never reached by omitting a field.

    A site whose primary domain is a **deeper subdomain** (`shop.blog.example.com`) has no `www`
    counterpart, and the request is a `422` rather than a stored preference whose plan can never be
    built. Refusing at write time is deliberate: the alternative saves cleanly and then fails later
    inside provisioning, where the customer sees a stuck deploy instead of the bad input. An empty body
    is a `422`, not a no-op success. Requires `hosting.cdn.manage`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (SiteCanonicalHostUpdate):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCanonicalHost
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
