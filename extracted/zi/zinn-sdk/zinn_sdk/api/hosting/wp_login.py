from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.wp_login_grant import WpLoginGrant
from ...models.wp_login_request import WpLoginRequest
from ...types import UNSET, Response, Unset


def _get_kwargs(
    site_id: UUID,
    *,
    body: WpLoginRequest | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wp-login".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if not isinstance(body, Unset):
        _kwargs["json"] = body.to_dict()

    headers["Content-Type"] = "application/json"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(*, client: AuthenticatedClient | Client, response: httpx.Response) -> Error | WpLoginGrant | None:
    if response.status_code == 201:
        response_201 = WpLoginGrant.from_dict(response.json())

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
) -> Response[Error | WpLoginGrant]:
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
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """Mint a one-click WordPress admin login token.

     Returns a short-lived, signed SSO token (and the URL that carries it) for one-click sign-in to the
    site's `wp-admin` (V1 parity). The customer's browser is sent to the URL; the Zinn® plugin on the
    site verifies the token, enforces single-use, and establishes the wp-admin session. The token is
    bound to this site, expires in ~2 minutes, and its issuance is audit-logged with the real actor.
    Requires `sites.wp_login`. Only WordPress/WooCommerce sites that are **serving** are eligible (422 /
    409 otherwise); if one-click login is not configured on the platform the endpoint returns 503 and
    mints nothing.

    ⛔⛔ **A `201` from this endpoint is a claim about the SITE, not merely about the signature, and it
    did not used to be.** Minting is local, cheap and always succeeds; every reason a grant cannot work
    lives on the box. Before the preflight below existed this endpoint answered `201` with a correctly-
    signed URL for a site whose WordPress had no SSO key, no plugin to serve the route, and — measured
    on 2026-08-15 — was returning **HTTP 500 to every request**. Three such grants were issued and
    audit-logged in one day, each of which opened an error page.

    So before signing anything the endpoint now checks, and repairs what it can:

    * the hosting platform can receive an SSO key at all — this platform exposes no shell and no
      wp-cli, so its sites can never honour one and are refused `422`
      (`PLATFORM_CANNOT_SSO`) rather than handed a token;
    * the plugin that serves the route is installed and active — **installed
      automatically if it is not**, because a precondition the platform can satisfy
      itself is not one the customer should read about;
    * the site's `ZINN_SSO_KEY` is present **on the box**, asked of the file rather than
      of our own record of having written it — the two disagreed;
    * and the site actually answers HTTP without a server error, probed from the box
      against the origin so a CDN cache cannot report health the site no longer has.
      A site that fails this is `409` (`SITE_NOT_REACHABLE`).
    * WordPress is still on the site: when the box proves it is gone (the customer removed it
      or put another application there) the answer is `409` (`WORDPRESS_MISSING`) and nothing
      is installed; a WordPress that is there but cannot start is never reported this way.
    * the site's domain actually serves THIS site: while a partner move into it is not
      yet `live` (the domain still opens the original copy) the answer is `409` with
      `details[].code` `move_in_progress`, and while an import into it is unfinished,
      `import_in_progress` — never a login URL that would open someone else's server.


    The error body's `reason` carries which of those failed, so a client can say the true thing instead
    of "something went wrong".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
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
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """Mint a one-click WordPress admin login token.

     Returns a short-lived, signed SSO token (and the URL that carries it) for one-click sign-in to the
    site's `wp-admin` (V1 parity). The customer's browser is sent to the URL; the Zinn® plugin on the
    site verifies the token, enforces single-use, and establishes the wp-admin session. The token is
    bound to this site, expires in ~2 minutes, and its issuance is audit-logged with the real actor.
    Requires `sites.wp_login`. Only WordPress/WooCommerce sites that are **serving** are eligible (422 /
    409 otherwise); if one-click login is not configured on the platform the endpoint returns 503 and
    mints nothing.

    ⛔⛔ **A `201` from this endpoint is a claim about the SITE, not merely about the signature, and it
    did not used to be.** Minting is local, cheap and always succeeds; every reason a grant cannot work
    lives on the box. Before the preflight below existed this endpoint answered `201` with a correctly-
    signed URL for a site whose WordPress had no SSO key, no plugin to serve the route, and — measured
    on 2026-08-15 — was returning **HTTP 500 to every request**. Three such grants were issued and
    audit-logged in one day, each of which opened an error page.

    So before signing anything the endpoint now checks, and repairs what it can:

    * the hosting platform can receive an SSO key at all — this platform exposes no shell and no
      wp-cli, so its sites can never honour one and are refused `422`
      (`PLATFORM_CANNOT_SSO`) rather than handed a token;
    * the plugin that serves the route is installed and active — **installed
      automatically if it is not**, because a precondition the platform can satisfy
      itself is not one the customer should read about;
    * the site's `ZINN_SSO_KEY` is present **on the box**, asked of the file rather than
      of our own record of having written it — the two disagreed;
    * and the site actually answers HTTP without a server error, probed from the box
      against the origin so a CDN cache cannot report health the site no longer has.
      A site that fails this is `409` (`SITE_NOT_REACHABLE`).
    * WordPress is still on the site: when the box proves it is gone (the customer removed it
      or put another application there) the answer is `409` (`WORDPRESS_MISSING`) and nothing
      is installed; a WordPress that is there but cannot start is never reported this way.
    * the site's domain actually serves THIS site: while a partner move into it is not
      yet `live` (the domain still opens the original copy) the answer is `409` with
      `details[].code` `move_in_progress`, and while an import into it is unfinished,
      `import_in_progress` — never a login URL that would open someone else's server.


    The error body's `reason` carries which of those failed, so a client can say the true thing instead
    of "something went wrong".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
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
    body: WpLoginRequest | Unset = UNSET,
) -> Response[Error | WpLoginGrant]:
    """Mint a one-click WordPress admin login token.

     Returns a short-lived, signed SSO token (and the URL that carries it) for one-click sign-in to the
    site's `wp-admin` (V1 parity). The customer's browser is sent to the URL; the Zinn® plugin on the
    site verifies the token, enforces single-use, and establishes the wp-admin session. The token is
    bound to this site, expires in ~2 minutes, and its issuance is audit-logged with the real actor.
    Requires `sites.wp_login`. Only WordPress/WooCommerce sites that are **serving** are eligible (422 /
    409 otherwise); if one-click login is not configured on the platform the endpoint returns 503 and
    mints nothing.

    ⛔⛔ **A `201` from this endpoint is a claim about the SITE, not merely about the signature, and it
    did not used to be.** Minting is local, cheap and always succeeds; every reason a grant cannot work
    lives on the box. Before the preflight below existed this endpoint answered `201` with a correctly-
    signed URL for a site whose WordPress had no SSO key, no plugin to serve the route, and — measured
    on 2026-08-15 — was returning **HTTP 500 to every request**. Three such grants were issued and
    audit-logged in one day, each of which opened an error page.

    So before signing anything the endpoint now checks, and repairs what it can:

    * the hosting platform can receive an SSO key at all — this platform exposes no shell and no
      wp-cli, so its sites can never honour one and are refused `422`
      (`PLATFORM_CANNOT_SSO`) rather than handed a token;
    * the plugin that serves the route is installed and active — **installed
      automatically if it is not**, because a precondition the platform can satisfy
      itself is not one the customer should read about;
    * the site's `ZINN_SSO_KEY` is present **on the box**, asked of the file rather than
      of our own record of having written it — the two disagreed;
    * and the site actually answers HTTP without a server error, probed from the box
      against the origin so a CDN cache cannot report health the site no longer has.
      A site that fails this is `409` (`SITE_NOT_REACHABLE`).
    * WordPress is still on the site: when the box proves it is gone (the customer removed it
      or put another application there) the answer is `409` (`WORDPRESS_MISSING`) and nothing
      is installed; a WordPress that is there but cannot start is never reported this way.
    * the site's domain actually serves THIS site: while a partner move into it is not
      yet `live` (the domain still opens the original copy) the answer is `409` with
      `details[].code` `move_in_progress`, and while an import into it is unfinished,
      `import_in_progress` — never a login URL that would open someone else's server.


    The error body's `reason` carries which of those failed, so a client can say the true thing instead
    of "something went wrong".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | WpLoginGrant]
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
    body: WpLoginRequest | Unset = UNSET,
) -> Error | WpLoginGrant | None:
    """Mint a one-click WordPress admin login token.

     Returns a short-lived, signed SSO token (and the URL that carries it) for one-click sign-in to the
    site's `wp-admin` (V1 parity). The customer's browser is sent to the URL; the Zinn® plugin on the
    site verifies the token, enforces single-use, and establishes the wp-admin session. The token is
    bound to this site, expires in ~2 minutes, and its issuance is audit-logged with the real actor.
    Requires `sites.wp_login`. Only WordPress/WooCommerce sites that are **serving** are eligible (422 /
    409 otherwise); if one-click login is not configured on the platform the endpoint returns 503 and
    mints nothing.

    ⛔⛔ **A `201` from this endpoint is a claim about the SITE, not merely about the signature, and it
    did not used to be.** Minting is local, cheap and always succeeds; every reason a grant cannot work
    lives on the box. Before the preflight below existed this endpoint answered `201` with a correctly-
    signed URL for a site whose WordPress had no SSO key, no plugin to serve the route, and — measured
    on 2026-08-15 — was returning **HTTP 500 to every request**. Three such grants were issued and
    audit-logged in one day, each of which opened an error page.

    So before signing anything the endpoint now checks, and repairs what it can:

    * the hosting platform can receive an SSO key at all — this platform exposes no shell and no
      wp-cli, so its sites can never honour one and are refused `422`
      (`PLATFORM_CANNOT_SSO`) rather than handed a token;
    * the plugin that serves the route is installed and active — **installed
      automatically if it is not**, because a precondition the platform can satisfy
      itself is not one the customer should read about;
    * the site's `ZINN_SSO_KEY` is present **on the box**, asked of the file rather than
      of our own record of having written it — the two disagreed;
    * and the site actually answers HTTP without a server error, probed from the box
      against the origin so a CDN cache cannot report health the site no longer has.
      A site that fails this is `409` (`SITE_NOT_REACHABLE`).
    * WordPress is still on the site: when the box proves it is gone (the customer removed it
      or put another application there) the answer is `409` (`WORDPRESS_MISSING`) and nothing
      is installed; a WordPress that is there but cannot start is never reported this way.
    * the site's domain actually serves THIS site: while a partner move into it is not
      yet `live` (the domain still opens the original copy) the answer is `409` with
      `details[].code` `move_in_progress`, and while an import into it is unfinished,
      `import_in_progress` — never a login URL that would open someone else's server.


    The error body's `reason` carries which of those failed, so a client can say the true thing instead
    of "something went wrong".

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (WpLoginRequest | Unset): Optional body for the one-click WordPress login mint.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | WpLoginGrant
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
