from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.application_sign_in import ApplicationSignIn
from ...models.error import Error
from ...types import Response


def _get_kwargs(
    site_id: UUID,
) -> dict[str, Any]:

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/application-access/sign-in".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> ApplicationSignIn | Error | None:
    if response.status_code == 200:
        response_200 = ApplicationSignIn.from_dict(response.json())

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
) -> Response[ApplicationSignIn | Error]:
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
) -> Response[ApplicationSignIn | Error]:
    """One-click sign-in to the application installed on a site.

     Mints a single-use, ~2-minute sign-in link for the site's application administrator (AbanteCart,
    Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Matomo, Mautic, MediaWiki, MODX, Moodle, Nextcloud,
    OpenCart, osTicket, ownCloud, Payload, phpBB, Piwigo, PrestaShop, Silverstripe, Strapi, SuiteCRM,
    TYPO3 and Zenphoto, `can_sign_in` on `getSiteApplicationAccess` says which, and our policy says why
    the others have none). The token is signed with a key derived for this site alone and is checked,
    spent and exchanged for the application's own session by `zinn-login.php` on the site (§"One-click
    sign-in"). For a Node application (Strapi, Payload) the URL is `https://<domain>/zinn-
    login#t=<token>`: the token is in the fragment, which the browser never sends to a server, and the
    page at `/zinn-login` posts it. A Node site deployed before that page existed has its managed
    startup file brought up to date and its application restarted by this call (only when the file
    changed; never by the hourly converge), so the first click on such a site can take a little longer.
    Before minting, the platform makes sure that file and the site's key are on the server (idempotent).
    Requires `sites.view` and `sites.panel_access` in the site's organisation, like the password reveal.
    Each link is audit-logged as `site.application_sign_in` with the real actor, before it is returned.
    Refusals carry a `code` in `details[].code` (field `site`): `APP_SSO_UNSUPPORTED` (409, no sign-in
    for this application), `SITE_NOT_SERVING` (409; `error.refusal` says why: `refusal.site.trialEnded`,
    `refusal.site.suspendedUnpaid` or `refusal.site.notServing`), `PLATFORM_CANNOT_SSO` (422, the
    hosting platform has no shell), `REPAIR_FAILED` (503, the sign-in could not be prepared on the
    server); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationSignIn | Error]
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
) -> ApplicationSignIn | Error | None:
    """One-click sign-in to the application installed on a site.

     Mints a single-use, ~2-minute sign-in link for the site's application administrator (AbanteCart,
    Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Matomo, Mautic, MediaWiki, MODX, Moodle, Nextcloud,
    OpenCart, osTicket, ownCloud, Payload, phpBB, Piwigo, PrestaShop, Silverstripe, Strapi, SuiteCRM,
    TYPO3 and Zenphoto, `can_sign_in` on `getSiteApplicationAccess` says which, and our policy says why
    the others have none). The token is signed with a key derived for this site alone and is checked,
    spent and exchanged for the application's own session by `zinn-login.php` on the site (§"One-click
    sign-in"). For a Node application (Strapi, Payload) the URL is `https://<domain>/zinn-
    login#t=<token>`: the token is in the fragment, which the browser never sends to a server, and the
    page at `/zinn-login` posts it. A Node site deployed before that page existed has its managed
    startup file brought up to date and its application restarted by this call (only when the file
    changed; never by the hourly converge), so the first click on such a site can take a little longer.
    Before minting, the platform makes sure that file and the site's key are on the server (idempotent).
    Requires `sites.view` and `sites.panel_access` in the site's organisation, like the password reveal.
    Each link is audit-logged as `site.application_sign_in` with the real actor, before it is returned.
    Refusals carry a `code` in `details[].code` (field `site`): `APP_SSO_UNSUPPORTED` (409, no sign-in
    for this application), `SITE_NOT_SERVING` (409; `error.refusal` says why: `refusal.site.trialEnded`,
    `refusal.site.suspendedUnpaid` or `refusal.site.notServing`), `PLATFORM_CANNOT_SSO` (422, the
    hosting platform has no shell), `REPAIR_FAILED` (503, the sign-in could not be prepared on the
    server); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationSignIn | Error
    """

    return sync_detailed(
        site_id=site_id,
        client=client,
    ).parsed


async def asyncio_detailed(
    site_id: UUID,
    *,
    client: AuthenticatedClient | Client,
) -> Response[ApplicationSignIn | Error]:
    """One-click sign-in to the application installed on a site.

     Mints a single-use, ~2-minute sign-in link for the site's application administrator (AbanteCart,
    Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Matomo, Mautic, MediaWiki, MODX, Moodle, Nextcloud,
    OpenCart, osTicket, ownCloud, Payload, phpBB, Piwigo, PrestaShop, Silverstripe, Strapi, SuiteCRM,
    TYPO3 and Zenphoto, `can_sign_in` on `getSiteApplicationAccess` says which, and our policy says why
    the others have none). The token is signed with a key derived for this site alone and is checked,
    spent and exchanged for the application's own session by `zinn-login.php` on the site (§"One-click
    sign-in"). For a Node application (Strapi, Payload) the URL is `https://<domain>/zinn-
    login#t=<token>`: the token is in the fragment, which the browser never sends to a server, and the
    page at `/zinn-login` posts it. A Node site deployed before that page existed has its managed
    startup file brought up to date and its application restarted by this call (only when the file
    changed; never by the hourly converge), so the first click on such a site can take a little longer.
    Before minting, the platform makes sure that file and the site's key are on the server (idempotent).
    Requires `sites.view` and `sites.panel_access` in the site's organisation, like the password reveal.
    Each link is audit-logged as `site.application_sign_in` with the real actor, before it is returned.
    Refusals carry a `code` in `details[].code` (field `site`): `APP_SSO_UNSUPPORTED` (409, no sign-in
    for this application), `SITE_NOT_SERVING` (409; `error.refusal` says why: `refusal.site.trialEnded`,
    `refusal.site.suspendedUnpaid` or `refusal.site.notServing`), `PLATFORM_CANNOT_SSO` (422, the
    hosting platform has no shell), `REPAIR_FAILED` (503, the sign-in could not be prepared on the
    server); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[ApplicationSignIn | Error]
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
) -> ApplicationSignIn | Error | None:
    """One-click sign-in to the application installed on a site.

     Mints a single-use, ~2-minute sign-in link for the site's application administrator (AbanteCart,
    Concrete CMS, Craft, Dolibarr, Drupal, Joomla, Matomo, Mautic, MediaWiki, MODX, Moodle, Nextcloud,
    OpenCart, osTicket, ownCloud, Payload, phpBB, Piwigo, PrestaShop, Silverstripe, Strapi, SuiteCRM,
    TYPO3 and Zenphoto, `can_sign_in` on `getSiteApplicationAccess` says which, and our policy says why
    the others have none). The token is signed with a key derived for this site alone and is checked,
    spent and exchanged for the application's own session by `zinn-login.php` on the site (§"One-click
    sign-in"). For a Node application (Strapi, Payload) the URL is `https://<domain>/zinn-
    login#t=<token>`: the token is in the fragment, which the browser never sends to a server, and the
    page at `/zinn-login` posts it. A Node site deployed before that page existed has its managed
    startup file brought up to date and its application restarted by this call (only when the file
    changed; never by the hourly converge), so the first click on such a site can take a little longer.
    Before minting, the platform makes sure that file and the site's key are on the server (idempotent).
    Requires `sites.view` and `sites.panel_access` in the site's organisation, like the password reveal.
    Each link is audit-logged as `site.application_sign_in` with the real actor, before it is returned.
    Refusals carry a `code` in `details[].code` (field `site`): `APP_SSO_UNSUPPORTED` (409, no sign-in
    for this application), `SITE_NOT_SERVING` (409; `error.refusal` says why: `refusal.site.trialEnded`,
    `refusal.site.suspendedUnpaid` or `refusal.site.notServing`), `PLATFORM_CANNOT_SSO` (422, the
    hosting platform has no shell), `REPAIR_FAILED` (503, the sign-in could not be prepared on the
    server); none of them writes an audit row.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time. Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        ApplicationSignIn | Error
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
        )
    ).parsed
