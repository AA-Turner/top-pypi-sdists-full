from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...types import UNSET, Response, Unset


def _get_kwargs(
    slug: str,
    *,
    version: str | Unset = UNSET,
    site: UUID | Unset = UNSET,
    exp: int | Unset = UNSET,
    sig: str | Unset = UNSET,
) -> dict[str, Any]:

    params: dict[str, Any] = {}

    params["version"] = version

    json_site: str | Unset = UNSET
    if not isinstance(site, Unset):
        json_site = str(site)
    params["site"] = json_site

    params["exp"] = exp

    params["sig"] = sig

    params = {k: v for k, v in params.items() if v is not UNSET and v is not None}

    _kwargs: dict[str, Any] = {
        "method": "get",
        "url": "/v1/plugins/{slug}/download".format(
            slug=quote(str(slug), safe=""),
        ),
        "params": params,
    }

    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | None:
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


def _build_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Response[Error]:
    return Response(
        status_code=HTTPStatus(response.status_code),
        content=response.content,
        headers=response.headers,
        parsed=_parse_response(client=client, response=response),
    )


def sync_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    version: str | Unset = UNSET,
    site: UUID | Unset = UNSET,
    exp: int | Unset = UNSET,
    sig: str | Unset = UNSET,
) -> Response[Error]:
    """The installable plugin zip.

     The archive itself, over TLS on our own hostname, with its SHA-256 in `X-Zinn-Package-SHA256` so a
    download is checkable without a second request.

    ⛔ The bytes are served rather than redirected, and that is a constraint the CLIENT imposes: the
    self-hosted updater shipped inside these plugins accepts a package only on our own host, so a
    redirect to a release asset or an object store is refused on every site.

    An `app-only` plugin is invisible here to an anonymous caller. A site we host reaches it with the
    **package ticket** (`site`, `exp`, `sig`) that `POST /v1/wp/plugin-update/{siteId}` puts in the
    `package` URL it returns — WordPress fetches that URL with no headers, so the proof has to travel in
    the query string. The ticket is bound to one plugin at one version and expires; an invalid one is
    the same `404` as an unknown plugin.

    A plugin held for launch (`launch_pending` in `wp/plugins.json`, e.g. Zinn® SEO until release R1) is
    a `404` to every caller, signed in or not, and is absent from `listPlugins` and `getPlugin`; only a
    hosted site's package ticket opens it, so a site already running it keeps its updates.

    `version` downloads one of the older releases `listPluginVersions` offers, under the same
    entitlement as the current one. A version that exists but is not offered — a superseded patch, a
    line older than the two previous majors, or a newer release that has not been made current — is a
    `404`, exactly like a version that never existed. Every credential stays bound to the version it
    names: a ticket for `1.2.3` does not open `1.1.2`.

    Args:
        slug (str):
        version (str | Unset):
        site (UUID | Unset):
        exp (int | Unset):
        sig (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        version=version,
        site=site,
        exp=exp,
        sig=sig,
    )

    response = client.get_httpx_client().request(
        **kwargs,
    )

    return _build_response(client=client, response=response)


def sync(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    version: str | Unset = UNSET,
    site: UUID | Unset = UNSET,
    exp: int | Unset = UNSET,
    sig: str | Unset = UNSET,
) -> Error | None:
    """The installable plugin zip.

     The archive itself, over TLS on our own hostname, with its SHA-256 in `X-Zinn-Package-SHA256` so a
    download is checkable without a second request.

    ⛔ The bytes are served rather than redirected, and that is a constraint the CLIENT imposes: the
    self-hosted updater shipped inside these plugins accepts a package only on our own host, so a
    redirect to a release asset or an object store is refused on every site.

    An `app-only` plugin is invisible here to an anonymous caller. A site we host reaches it with the
    **package ticket** (`site`, `exp`, `sig`) that `POST /v1/wp/plugin-update/{siteId}` puts in the
    `package` URL it returns — WordPress fetches that URL with no headers, so the proof has to travel in
    the query string. The ticket is bound to one plugin at one version and expires; an invalid one is
    the same `404` as an unknown plugin.

    A plugin held for launch (`launch_pending` in `wp/plugins.json`, e.g. Zinn® SEO until release R1) is
    a `404` to every caller, signed in or not, and is absent from `listPlugins` and `getPlugin`; only a
    hosted site's package ticket opens it, so a site already running it keeps its updates.

    `version` downloads one of the older releases `listPluginVersions` offers, under the same
    entitlement as the current one. A version that exists but is not offered — a superseded patch, a
    line older than the two previous majors, or a newer release that has not been made current — is a
    `404`, exactly like a version that never existed. Every credential stays bound to the version it
    names: a ticket for `1.2.3` does not open `1.1.2`.

    Args:
        slug (str):
        version (str | Unset):
        site (UUID | Unset):
        exp (int | Unset):
        sig (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return sync_detailed(
        slug=slug,
        client=client,
        version=version,
        site=site,
        exp=exp,
        sig=sig,
    ).parsed


async def asyncio_detailed(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    version: str | Unset = UNSET,
    site: UUID | Unset = UNSET,
    exp: int | Unset = UNSET,
    sig: str | Unset = UNSET,
) -> Response[Error]:
    """The installable plugin zip.

     The archive itself, over TLS on our own hostname, with its SHA-256 in `X-Zinn-Package-SHA256` so a
    download is checkable without a second request.

    ⛔ The bytes are served rather than redirected, and that is a constraint the CLIENT imposes: the
    self-hosted updater shipped inside these plugins accepts a package only on our own host, so a
    redirect to a release asset or an object store is refused on every site.

    An `app-only` plugin is invisible here to an anonymous caller. A site we host reaches it with the
    **package ticket** (`site`, `exp`, `sig`) that `POST /v1/wp/plugin-update/{siteId}` puts in the
    `package` URL it returns — WordPress fetches that URL with no headers, so the proof has to travel in
    the query string. The ticket is bound to one plugin at one version and expires; an invalid one is
    the same `404` as an unknown plugin.

    A plugin held for launch (`launch_pending` in `wp/plugins.json`, e.g. Zinn® SEO until release R1) is
    a `404` to every caller, signed in or not, and is absent from `listPlugins` and `getPlugin`; only a
    hosted site's package ticket opens it, so a site already running it keeps its updates.

    `version` downloads one of the older releases `listPluginVersions` offers, under the same
    entitlement as the current one. A version that exists but is not offered — a superseded patch, a
    line older than the two previous majors, or a newer release that has not been made current — is a
    `404`, exactly like a version that never existed. Every credential stays bound to the version it
    names: a ticket for `1.2.3` does not open `1.1.2`.

    Args:
        slug (str):
        version (str | Unset):
        site (UUID | Unset):
        exp (int | Unset):
        sig (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error]
    """

    kwargs = _get_kwargs(
        slug=slug,
        version=version,
        site=site,
        exp=exp,
        sig=sig,
    )

    response = await client.get_async_httpx_client().request(**kwargs)

    return _build_response(client=client, response=response)


async def asyncio(
    slug: str,
    *,
    client: AuthenticatedClient | Client,
    version: str | Unset = UNSET,
    site: UUID | Unset = UNSET,
    exp: int | Unset = UNSET,
    sig: str | Unset = UNSET,
) -> Error | None:
    """The installable plugin zip.

     The archive itself, over TLS on our own hostname, with its SHA-256 in `X-Zinn-Package-SHA256` so a
    download is checkable without a second request.

    ⛔ The bytes are served rather than redirected, and that is a constraint the CLIENT imposes: the
    self-hosted updater shipped inside these plugins accepts a package only on our own host, so a
    redirect to a release asset or an object store is refused on every site.

    An `app-only` plugin is invisible here to an anonymous caller. A site we host reaches it with the
    **package ticket** (`site`, `exp`, `sig`) that `POST /v1/wp/plugin-update/{siteId}` puts in the
    `package` URL it returns — WordPress fetches that URL with no headers, so the proof has to travel in
    the query string. The ticket is bound to one plugin at one version and expires; an invalid one is
    the same `404` as an unknown plugin.

    A plugin held for launch (`launch_pending` in `wp/plugins.json`, e.g. Zinn® SEO until release R1) is
    a `404` to every caller, signed in or not, and is absent from `listPlugins` and `getPlugin`; only a
    hosted site's package ticket opens it, so a site already running it keeps its updates.

    `version` downloads one of the older releases `listPluginVersions` offers, under the same
    entitlement as the current one. A version that exists but is not offered — a superseded patch, a
    line older than the two previous majors, or a newer release that has not been made current — is a
    `404`, exactly like a version that never existed. Every credential stays bound to the version it
    names: a ticket for `1.2.3` does not open `1.1.2`.

    Args:
        slug (str):
        version (str | Unset):
        site (UUID | Unset):
        exp (int | Unset):
        sig (str | Unset):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error
    """

    return (
        await asyncio_detailed(
            slug=slug,
            client=client,
            version=version,
            site=site,
            exp=exp,
            sig=sig,
        )
    ).parsed
