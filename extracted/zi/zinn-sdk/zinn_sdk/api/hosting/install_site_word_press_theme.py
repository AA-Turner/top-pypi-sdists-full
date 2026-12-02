from http import HTTPStatus
from typing import Any
from urllib.parse import quote
from uuid import UUID

import httpx

from ... import errors
from ...client import AuthenticatedClient, Client
from ...models.error import Error
from ...models.install_site_word_press_theme_files_body import InstallSiteWordPressThemeFilesBody
from ...models.install_site_word_press_theme_json_body import InstallSiteWordPressThemeJsonBody
from ...models.site_word_press_theme_list import SiteWordPressThemeList
from ...types import UNSET, Response


def _get_kwargs(
    site_id: UUID,
    *,
    body: InstallSiteWordPressThemeJsonBody | InstallSiteWordPressThemeFilesBody | Unset = UNSET,
) -> dict[str, Any]:
    headers: dict[str, Any] = {}

    _kwargs: dict[str, Any] = {
        "method": "post",
        "url": "/v1/sites/{site_id}/wordpress/themes".format(
            site_id=quote(str(site_id), safe=""),
        ),
    }

    if isinstance(body, InstallSiteWordPressThemeJsonBody):
        _kwargs["json"] = body.to_dict()

        headers["Content-Type"] = "application/json"
    if isinstance(body, InstallSiteWordPressThemeFilesBody):
        _kwargs["files"] = body.to_multipart()

        headers["Content-Type"] = "multipart/form-data; boundary=+++"

    _kwargs["headers"] = headers
    return _kwargs


def _parse_response(
    *, client: AuthenticatedClient | Client, response: httpx.Response
) -> Error | SiteWordPressThemeList | None:
    if response.status_code == 201:
        response_201 = SiteWordPressThemeList.from_dict(response.json())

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

    if response.status_code == 413:
        response_413 = Error.from_dict(response.json())

        return response_413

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
) -> Response[Error | SiteWordPressThemeList]:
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
    body: InstallSiteWordPressThemeJsonBody | InstallSiteWordPressThemeFilesBody | Unset = UNSET,
) -> Response[Error | SiteWordPressThemeList]:
    """Install a theme on a site's WordPress.

     Installs a theme, from the **wordpress.org directory** by `slug` (what
    `searchWordPressThemeDirectory` returns) or from a **zip the customer uploads**.

    ⛔⛔ **This did not exist until W22-D, and its absence is the whole of the owner's complaint on
    2026-08-16**: *"no way in this or the main site manager bit to add new theme or uplaod one"*. The
    platform could list, activate and delete a theme and had no way to put one on a site, so a customer
    could only ever choose among the three themes WordPress ships with — and could delete two of them.

    ⛔ Exactly one of `slug` and `zip` — never both, refused rather than resolved by precedence.

    ⛔ **`activate` defaults to `false` here and to `true` on the plugin path**, and the asymmetry is
    deliberate. Activating a plugin adds behaviour; activating a theme **replaces what every visitor
    sees**, immediately, on a live site. A customer uploading a theme to look at it must not have their
    shop re-skinned as a side effect of the upload.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** (see the plugin install for how the limit is enforced and why a
    file must be sent as `multipart/form-data`) and rejected unless it is a valid archive containing a
    single top-level directory whose `style.css` carries a `Theme Name:` header, which is what WordPress
    itself requires. Note that a theme is **not** validated the way a plugin is: a block theme can
    legitimately contain no PHP at all, so a PHP-file check would refuse valid modern themes.

    ⛔ **Fleet only.** this platform exposes no theme-install endpoint at any path, and its own control
    panel offers no install control on its Themes page either — both measured 2026-08-16. So this is
    refused on the managed hosting line, where `wp_theme_install` is `false`; the capability map on
    `getSiteWordPress` says so up front rather than letting the customer discover it by pressing the
    button.

    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressThemeJsonBody):
        body (InstallSiteWordPressThemeFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressThemeList]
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
    body: InstallSiteWordPressThemeJsonBody | InstallSiteWordPressThemeFilesBody | Unset = UNSET,
) -> Error | SiteWordPressThemeList | None:
    """Install a theme on a site's WordPress.

     Installs a theme, from the **wordpress.org directory** by `slug` (what
    `searchWordPressThemeDirectory` returns) or from a **zip the customer uploads**.

    ⛔⛔ **This did not exist until W22-D, and its absence is the whole of the owner's complaint on
    2026-08-16**: *"no way in this or the main site manager bit to add new theme or uplaod one"*. The
    platform could list, activate and delete a theme and had no way to put one on a site, so a customer
    could only ever choose among the three themes WordPress ships with — and could delete two of them.

    ⛔ Exactly one of `slug` and `zip` — never both, refused rather than resolved by precedence.

    ⛔ **`activate` defaults to `false` here and to `true` on the plugin path**, and the asymmetry is
    deliberate. Activating a plugin adds behaviour; activating a theme **replaces what every visitor
    sees**, immediately, on a live site. A customer uploading a theme to look at it must not have their
    shop re-skinned as a side effect of the upload.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** (see the plugin install for how the limit is enforced and why a
    file must be sent as `multipart/form-data`) and rejected unless it is a valid archive containing a
    single top-level directory whose `style.css` carries a `Theme Name:` header, which is what WordPress
    itself requires. Note that a theme is **not** validated the way a plugin is: a block theme can
    legitimately contain no PHP at all, so a PHP-file check would refuse valid modern themes.

    ⛔ **Fleet only.** this platform exposes no theme-install endpoint at any path, and its own control
    panel offers no install control on its Themes page either — both measured 2026-08-16. So this is
    refused on the managed hosting line, where `wp_theme_install` is `false`; the capability map on
    `getSiteWordPress` says so up front rather than letting the customer discover it by pressing the
    button.

    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressThemeJsonBody):
        body (InstallSiteWordPressThemeFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressThemeList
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
    body: InstallSiteWordPressThemeJsonBody | InstallSiteWordPressThemeFilesBody | Unset = UNSET,
) -> Response[Error | SiteWordPressThemeList]:
    """Install a theme on a site's WordPress.

     Installs a theme, from the **wordpress.org directory** by `slug` (what
    `searchWordPressThemeDirectory` returns) or from a **zip the customer uploads**.

    ⛔⛔ **This did not exist until W22-D, and its absence is the whole of the owner's complaint on
    2026-08-16**: *"no way in this or the main site manager bit to add new theme or uplaod one"*. The
    platform could list, activate and delete a theme and had no way to put one on a site, so a customer
    could only ever choose among the three themes WordPress ships with — and could delete two of them.

    ⛔ Exactly one of `slug` and `zip` — never both, refused rather than resolved by precedence.

    ⛔ **`activate` defaults to `false` here and to `true` on the plugin path**, and the asymmetry is
    deliberate. Activating a plugin adds behaviour; activating a theme **replaces what every visitor
    sees**, immediately, on a live site. A customer uploading a theme to look at it must not have their
    shop re-skinned as a side effect of the upload.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** (see the plugin install for how the limit is enforced and why a
    file must be sent as `multipart/form-data`) and rejected unless it is a valid archive containing a
    single top-level directory whose `style.css` carries a `Theme Name:` header, which is what WordPress
    itself requires. Note that a theme is **not** validated the way a plugin is: a block theme can
    legitimately contain no PHP at all, so a PHP-file check would refuse valid modern themes.

    ⛔ **Fleet only.** this platform exposes no theme-install endpoint at any path, and its own control
    panel offers no install control on its Themes page either — both measured 2026-08-16. So this is
    refused on the managed hosting line, where `wp_theme_install` is `false`; the capability map on
    `getSiteWordPress` says so up front rather than letting the customer discover it by pressing the
    button.

    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressThemeJsonBody):
        body (InstallSiteWordPressThemeFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Response[Error | SiteWordPressThemeList]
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
    body: InstallSiteWordPressThemeJsonBody | InstallSiteWordPressThemeFilesBody | Unset = UNSET,
) -> Error | SiteWordPressThemeList | None:
    """Install a theme on a site's WordPress.

     Installs a theme, from the **wordpress.org directory** by `slug` (what
    `searchWordPressThemeDirectory` returns) or from a **zip the customer uploads**.

    ⛔⛔ **This did not exist until W22-D, and its absence is the whole of the owner's complaint on
    2026-08-16**: *"no way in this or the main site manager bit to add new theme or uplaod one"*. The
    platform could list, activate and delete a theme and had no way to put one on a site, so a customer
    could only ever choose among the three themes WordPress ships with — and could delete two of them.

    ⛔ Exactly one of `slug` and `zip` — never both, refused rather than resolved by precedence.

    ⛔ **`activate` defaults to `false` here and to `true` on the plugin path**, and the asymmetry is
    deliberate. Activating a plugin adds behaviour; activating a theme **replaces what every visitor
    sees**, immediately, on a live site. A customer uploading a theme to look at it must not have their
    shop re-skinned as a side effect of the upload.

    ⚠️ An uploaded zip is **the customer's own code running on their own site**, and we do not review
    it. It is size-capped at **256 MB** (see the plugin install for how the limit is enforced and why a
    file must be sent as `multipart/form-data`) and rejected unless it is a valid archive containing a
    single top-level directory whose `style.css` carries a `Theme Name:` header, which is what WordPress
    itself requires. Note that a theme is **not** validated the way a plugin is: a block theme can
    legitimately contain no PHP at all, so a PHP-file check would refuse valid modern themes.

    ⛔ **Fleet only.** this platform exposes no theme-install endpoint at any path, and its own control
    panel offers no install control on its Themes page either — both measured 2026-08-16. So this is
    refused on the managed hosting line, where `wp_theme_install` is `false`; the capability map on
    `getSiteWordPress` says so up front rather than letting the customer discover it by pressing the
    button.

    Requires `sites.view` and `sites.panel_access`.

    Args:
        site_id (UUID): UUIDv7 identifier — sortable by creation time (docs/02 §8). Example:
            0190f1a2-3b4c-7d8e-9f01-234567890abc.
        body (InstallSiteWordPressThemeJsonBody):
        body (InstallSiteWordPressThemeFilesBody):

    Raises:
        errors.UnexpectedStatus: If the server returns an undocumented status code and Client.raise_on_unexpected_status is True.
        httpx.TimeoutException: If the request takes longer than Client.timeout.

    Returns:
        Error | SiteWordPressThemeList
    """

    return (
        await asyncio_detailed(
            site_id=site_id,
            client=client,
            body=body,
        )
    ).parsed
