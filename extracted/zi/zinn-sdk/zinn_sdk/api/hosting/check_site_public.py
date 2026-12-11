from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.check_site_public_expect_status import CheckSitePublicExpectStatus
from ...models.check_site_public_kind import CheckSitePublicKind
from ...models.error import Error
from ...models.site_public_check import SitePublicCheck
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    kind: CheckSitePublicKind,
    path: str | Unset = "/",
    expect_to: str | Unset = UNSET,
    expect_status: CheckSitePublicExpectStatus | Unset = UNSET,
    since_seconds: int | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    json_kind = kind.value
    params["kind"] = json_kind

    params["path"] = path

    params["expect_to"] = expect_to

    json_expect_status: int | Unset = UNSET
    if not isinstance(expect_status, Unset):
        json_expect_status = expect_status.value

    params["expect_status"] = json_expect_status

    params["since_seconds"] = since_seconds

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/sites/{site_id}/public-check".format(
            site_id=quote(str(site_id), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SitePublicCheck | None:
    if response.status_code == 200:
        response_200 = SitePublicCheck.from_dict(response.json())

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
) -> Response[Error | SitePublicCheck]:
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
    kind: CheckSitePublicKind,
    path: str | Unset = "/",
    expect_to: str | Unset = UNSET,
    expect_status: CheckSitePublicExpectStatus | Unset = UNSET,
    since_seconds: int | Unset = UNSET,
) -> Response[Error | SitePublicCheck]:
    """Check whether a redirect, a PHP switch or a cache purge reached the public side.

     P4-026. Makes one anonymous request to the site's own public address (the host is read from the
    site, never from the query; redirects are not followed) and answers `live` (a visitor sees the
    change), `spreading` (not yet: an old copy is still served), `broken` (the site answers with a
    server error) or `unknown` (the request could not be made; never read it as live or broken).
    `kind=redirect` needs `expect_to` and compares the `Location`; `kind=cache` reads the edge cache
    state and `Age` against `since_seconds` (seconds since the purge); `kind=php` checks the site still
    answers and, when the response names a PHP version, that it is the configured one. Requires
    `sites.view`, RLS-scoped.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (CheckSitePublicKind):
        path (str | Unset):  Default: '/'.
        expect_to (str | Unset):
        expect_status (CheckSitePublicExpectStatus | Unset):
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePublicCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        kind=kind,
        path=path,
        expect_to=expect_to,
        expect_status=expect_status,
        since_seconds=since_seconds,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    kind: CheckSitePublicKind,
    path: str | Unset = "/",
    expect_to: str | Unset = UNSET,
    expect_status: CheckSitePublicExpectStatus | Unset = UNSET,
    since_seconds: int | Unset = UNSET,
) -> Error | SitePublicCheck | None:
    """Check whether a redirect, a PHP switch or a cache purge reached the public side.

     P4-026. Makes one anonymous request to the site's own public address (the host is read from the
    site, never from the query; redirects are not followed) and answers `live` (a visitor sees the
    change), `spreading` (not yet: an old copy is still served), `broken` (the site answers with a
    server error) or `unknown` (the request could not be made; never read it as live or broken).
    `kind=redirect` needs `expect_to` and compares the `Location`; `kind=cache` reads the edge cache
    state and `Age` against `since_seconds` (seconds since the purge); `kind=php` checks the site still
    answers and, when the response names a PHP version, that it is the configured one. Requires
    `sites.view`, RLS-scoped.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (CheckSitePublicKind):
        path (str | Unset):  Default: '/'.
        expect_to (str | Unset):
        expect_status (CheckSitePublicExpectStatus | Unset):
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePublicCheck
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
        kind=kind,
        path=path,
        expect_to=expect_to,
        expect_status=expect_status,
        since_seconds=since_seconds,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    kind: CheckSitePublicKind,
    path: str | Unset = "/",
    expect_to: str | Unset = UNSET,
    expect_status: CheckSitePublicExpectStatus | Unset = UNSET,
    since_seconds: int | Unset = UNSET,
) -> Response[Error | SitePublicCheck]:
    """Check whether a redirect, a PHP switch or a cache purge reached the public side.

     P4-026. Makes one anonymous request to the site's own public address (the host is read from the
    site, never from the query; redirects are not followed) and answers `live` (a visitor sees the
    change), `spreading` (not yet: an old copy is still served), `broken` (the site answers with a
    server error) or `unknown` (the request could not be made; never read it as live or broken).
    `kind=redirect` needs `expect_to` and compares the `Location`; `kind=cache` reads the edge cache
    state and `Age` against `since_seconds` (seconds since the purge); `kind=php` checks the site still
    answers and, when the response names a PHP version, that it is the configured one. Requires
    `sites.view`, RLS-scoped.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (CheckSitePublicKind):
        path (str | Unset):  Default: '/'.
        expect_to (str | Unset):
        expect_status (CheckSitePublicExpectStatus | Unset):
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SitePublicCheck]
    """

    kwargs = _get_kwargs(
        site_id=site_id,
        kind=kind,
        path=path,
        expect_to=expect_to,
        expect_status=expect_status,
        since_seconds=since_seconds,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
    kind: CheckSitePublicKind,
    path: str | Unset = "/",
    expect_to: str | Unset = UNSET,
    expect_status: CheckSitePublicExpectStatus | Unset = UNSET,
    since_seconds: int | Unset = UNSET,
) -> Error | SitePublicCheck | None:
    """Check whether a redirect, a PHP switch or a cache purge reached the public side.

     P4-026. Makes one anonymous request to the site's own public address (the host is read from the
    site, never from the query; redirects are not followed) and answers `live` (a visitor sees the
    change), `spreading` (not yet: an old copy is still served), `broken` (the site answers with a
    server error) or `unknown` (the request could not be made; never read it as live or broken).
    `kind=redirect` needs `expect_to` and compares the `Location`; `kind=cache` reads the edge cache
    state and `Age` against `since_seconds` (seconds since the purge); `kind=php` checks the site still
    answers and, when the response names a PHP version, that it is the configured one. Requires
    `sites.view`, RLS-scoped.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        kind (CheckSitePublicKind):
        path (str | Unset):  Default: '/'.
        expect_to (str | Unset):
        expect_status (CheckSitePublicExpectStatus | Unset):
        since_seconds (int | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SitePublicCheck
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            kind=kind,
            path=path,
            expect_to=expect_to,
            expect_status=expect_status,
            since_seconds=since_seconds,
        )
    ).parsed
