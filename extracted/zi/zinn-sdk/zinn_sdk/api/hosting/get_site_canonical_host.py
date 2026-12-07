from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.site_canonical_host import SiteCanonicalHost
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/cdn/canonical-host".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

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
) -> Response[Error | SiteCanonicalHost]:
    """Which hostname serves, which redirects, and whether HTTPS is forced.

     Returns the whole serving plan rather than the two stored flags: the host that serves, the host that
    `301`s to it, and **every hostname the edge certificate must cover**. A client given only
    `canonical_host` would have to work out the alias itself, and two implementations of "what is the
    other hostname" is exactly the drift the engine-owns-policy rule exists to prevent.

    `certificate_hosts` always contains **both** names, and that is the half that is invisible when
    testing in a browser. TLS is negotiated on the name being redirected *from*, so a certificate
    covering only the canonical host puts a full-page security interstitial in front of the alias and
    the visitor never reaches the redirect at all. Requires `sites.view`.

    A site on a deeper subdomain answers `200` with `www_choice_applies: false` rather than `422`:
    reading the plan is not choosing www.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCanonicalHost]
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
) -> Error | SiteCanonicalHost | None:
    """Which hostname serves, which redirects, and whether HTTPS is forced.

     Returns the whole serving plan rather than the two stored flags: the host that serves, the host that
    `301`s to it, and **every hostname the edge certificate must cover**. A client given only
    `canonical_host` would have to work out the alias itself, and two implementations of "what is the
    other hostname" is exactly the drift the engine-owns-policy rule exists to prevent.

    `certificate_hosts` always contains **both** names, and that is the half that is invisible when
    testing in a browser. TLS is negotiated on the name being redirected *from*, so a certificate
    covering only the canonical host puts a full-page security interstitial in front of the alias and
    the visitor never reaches the redirect at all. Requires `sites.view`.

    A site on a deeper subdomain answers `200` with `www_choice_applies: false` rather than `422`:
    reading the plan is not choosing www.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteCanonicalHost
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[Error | SiteCanonicalHost]:
    """Which hostname serves, which redirects, and whether HTTPS is forced.

     Returns the whole serving plan rather than the two stored flags: the host that serves, the host that
    `301`s to it, and **every hostname the edge certificate must cover**. A client given only
    `canonical_host` would have to work out the alias itself, and two implementations of "what is the
    other hostname" is exactly the drift the engine-owns-policy rule exists to prevent.

    `certificate_hosts` always contains **both** names, and that is the half that is invisible when
    testing in a browser. TLS is negotiated on the name being redirected *from*, so a certificate
    covering only the canonical host puts a full-page security interstitial in front of the alias and
    the visitor never reaches the redirect at all. Requires `sites.view`.

    A site on a deeper subdomain answers `200` with `www_choice_applies: false` rather than `422`:
    reading the plan is not choosing www.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteCanonicalHost]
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
) -> Error | SiteCanonicalHost | None:
    """Which hostname serves, which redirects, and whether HTTPS is forced.

     Returns the whole serving plan rather than the two stored flags: the host that serves, the host that
    `301`s to it, and **every hostname the edge certificate must cover**. A client given only
    `canonical_host` would have to work out the alias itself, and two implementations of "what is the
    other hostname" is exactly the drift the engine-owns-policy rule exists to prevent.

    `certificate_hosts` always contains **both** names, and that is the half that is invisible when
    testing in a browser. TLS is negotiated on the name being redirected *from*, so a certificate
    covering only the canonical host puts a full-page security interstitial in front of the alias and
    the visitor never reaches the redirect at all. Requires `sites.view`.

    A site on a deeper subdomain answers `200` with `www_choice_applies: false` rather than `422`:
    reading the plan is not choosing www.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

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
        )
    ).parsed
